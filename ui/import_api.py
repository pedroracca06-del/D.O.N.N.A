"""ui/import_api.py -- save trades from a broker CSV into the journal.

POST /journal/import/commit {csv, account?, book: 'LIVE'|'EVAL'|'PAPER'}
    -> {added, skipped_duplicates, rejected: [{row, reason}], format, ...}

Tradovate gives no API access to prop/evaluation accounts, so Pedro exports a
CSV (Performance or Orders report) and drops it on the Journal. This route:

  * parses it with services.trade_import (format detected from the headers),
  * skips trades already in the journal (trade_key: date, ticker, direction,
    entry time, size, entry/exit prices) and repeats inside the file,
  * builds every new trade through main.build_journal_trade(), the exact
    validation and record shape of POST /journal/add -- outcome comes from the
    P&L sign, trade_date_explicit is True, no setup and no notes -- and adds
    source ('import:tradovate', ...) and an import_id shared by the batch,
  * saves once. A row the journal would refuse lands in `rejected` with the
    journal's own reason; nothing is half-saved or guessed.

Nothing here trades, calls a broker or uses the network. The companion read-only
preview stays at POST /journal/import/preview in main.py.
"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException, Request

from core.config import NY_TZ, session_label
from services.trade_import import MAX_BYTES, mark_duplicates, parse_trades_csv

router = APIRouter()

# Fields of a parsed row that /journal/add understands. Anything else
# (duplicate flag, source line numbers) stays out of the stored record.
_ADD_FIELDS = (
    'ticker', 'direction', 'trade_date', 'trade_date_explicit', 'entry_time', 'exit_time',
    'entry_price', 'exit_price', 'size', 'realized_pnl', 'commission', 'account',
)


def _session_for(row: dict) -> str:
    """Session of the entry time (the label the form's 'Auto' would give at that moment)."""
    # Only the New York clock time matters (an evening entry carries the next
    # trading date, so the date is not used).
    try:
        when = datetime.strptime(str(row.get('entry_time') or ''), '%H:%M')
    except ValueError:
        return ''
    return session_label(when.replace(year=2000, tzinfo=NY_TZ))


def _needs_setup(trades: list, book: str) -> int:
    return sum(
        1 for t in trades
        if isinstance(t, dict)
        and str(t.get('trade_mode') or 'LIVE').upper() == book
        and str(t.get('outcome', '')).upper() != 'REJECTED'
        and not t.get('setup_type') and not t.get('protocol')
    )


@router.post('/journal/import/commit')
async def journal_import_commit(request: Request) -> dict:
    import main  # late: main includes this router; tests monkeypatch main.load_journal/save_journal

    body = await request.json()
    if not isinstance(body, dict) or not isinstance(body.get('csv'), str):
        raise HTTPException(status_code=400, detail='Send {"csv": "<file text>", "book": "LIVE"}')
    text = body['csv']
    if len(text.encode('utf-8', errors='ignore')) > MAX_BYTES:
        raise HTTPException(status_code=413, detail='The file is too large (2 MB at most).')
    book = str(body.get('book') or 'LIVE').strip().upper()
    if book not in ('LIVE', 'EVAL', 'PAPER'):
        raise HTTPException(status_code=400, detail='book must be LIVE, EVAL or PAPER')
    account = str(body.get('account') or '').strip()[:120]

    parsed = parse_trades_csv(text)
    if parsed.get('error'):
        raise HTTPException(status_code=400, detail=parsed['error'])

    existing = main.load_journal()
    rows = mark_duplicates(parsed['rows'], existing)
    context = main.journal_trade_context()
    import_id = 'imp_' + datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S') + '_' + uuid.uuid4().hex[:6]

    added: list[dict] = []
    rejected = list(parsed['rejected'])
    skipped = 0
    for row in rows:
        if row.get('duplicate'):
            skipped += 1
            continue
        payload = {key: row[key] for key in _ADD_FIELDS if key in row}
        payload['trade_mode'] = book
        if account:
            payload['account'] = account
        session = _session_for(row)
        if session:
            payload['session'] = session
        try:
            trade = main.build_journal_trade(payload, context)
        except HTTPException as exc:
            lines = row.get('lines') or []
            rejected.append({'row': lines[0] if lines else None, 'reason': str(exc.detail)})
            continue
        trade['source'] = row.get('source') or 'import:csv'
        trade['import_id'] = import_id
        added.append(trade)

    trades = existing
    if added:
        trades = list(existing) + added
        main.save_journal(trades)
    rejected.sort(key=lambda r: (r.get('row') is None, r.get('row') or 0))
    return {
        'status': 'ok',
        'added': len(added),
        'skipped_duplicates': skipped,
        'rejected': rejected,
        'format': parsed['format'],
        'format_label': parsed['format_label'],
        'notes': parsed['notes'],
        'import_id': import_id if added else None,
        'book': book,
        'needs_setup': _needs_setup(trades, book),
    }
