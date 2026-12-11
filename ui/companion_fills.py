"""ui/companion_fills.py -- auto-log trades taken in TradingView (Pedro, 2026-12-11).

Pedro trades MNQ from TradingView, either on TradingView's Paper Trading account or on his
Tradovate account connected inside TradingView. The companion on his PC reads the filled orders
from TradingView's order history and posts them here:

  POST /companion/fills  (header X-Nova-Companion-Token, same rules as /companion/heartbeat)
  {"broker": "paper" | "tradovate", "account": "...",
   "fills": [{"id": "...", "symbol": "CME_MINI:MNQZ2026", "side": "buy" | "sell",
              "qty": 1, "price": 26046.0, "time": "2026-12-11T08:40:12-05:00" | epoch ms}]}

The fills are paired into round trips with the same FIFO matcher as the Tradovate Orders CSV
import (scale-ins, scale-outs, reversals). Only finished trades are logged; an open position waits
for its exit. A trade already in the journal (same trade_key) is skipped, so the companion can send
the whole visible history every time. Paper fills go to the PAPER book, Tradovate fills to LIVE.
Each new trade is built by main.build_journal_trade (the /journal/add rules) with no setup and no
notes, source 'auto:tradingview-paper' / 'auto:tradingview-tradovate'. Nothing here trades.
"""
from __future__ import annotations

import re
import uuid
from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, Header, HTTPException, Request

from services.trade_import import NY, POINT_VALUES, _root_symbol, mark_duplicates, match_fills
from ui.companion_api import _check_token, _json_body
from ui.import_api import _ADD_FIELDS, _session_for

router = APIRouter()

MAX_FILLS = 500
BOOKS = {'paper': 'PAPER', 'tradovate': 'LIVE'}


def contract_of(symbol: str) -> str:
    """CME_MINI:MNQZ2026 -> MNQZ26, MNQ1! -> MNQ, MNQZ26 -> MNQZ26."""
    text = str(symbol or '').strip().upper()
    text = text.split(':')[-1]
    text = re.sub(r'\d!$', '', text)
    return re.sub(r'^([A-Z][A-Z0-9]{0,3}?)([FGHJKMNQUVXZ])(\d{4})$', lambda m: m.group(1) + m.group(2) + m.group(3)[-2:], text)


def parse_moment(value: Any) -> datetime | None:
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        seconds = value / 1000 if value > 1e11 else value
        try:
            return datetime.fromtimestamp(seconds, tz=timezone.utc)
        except (OverflowError, OSError, ValueError):
            return None
    try:
        moment = datetime.fromisoformat(str(value).strip().replace('Z', '+00:00'))
    except ValueError:
        return None
    return moment if moment.tzinfo else None   # a time without a timezone is refused, never guessed


def to_fills(raw: list, account: str) -> tuple[list[dict], list[dict]]:
    fills, rejected = [], []
    for n, item in enumerate(raw, start=1):
        if not isinstance(item, dict):
            rejected.append({'fill': n, 'reason': 'not an object'})
            continue
        side = str(item.get('side') or '').strip().lower()
        contract = contract_of(item.get('symbol'))
        root = _root_symbol(contract)
        try:
            qty = float(item.get('qty'))
            price = float(item.get('price'))
        except (TypeError, ValueError):
            rejected.append({'fill': n, 'reason': 'qty or price is not a number'})
            continue
        moment = parse_moment(item.get('time'))
        if side not in ('buy', 'sell'):
            rejected.append({'fill': n, 'reason': 'side is not buy or sell'})
        elif qty <= 0 or price <= 0:
            rejected.append({'fill': n, 'reason': 'qty and price must be above 0'})
        elif moment is None:
            rejected.append({'fill': n, 'reason': 'time is missing, unreadable or has no timezone'})
        elif root not in POINT_VALUES:
            rejected.append({'fill': n, 'reason': f'unknown contract {root}'})
        else:
            fills.append({'line': n, 'sign': 1 if side == 'buy' else -1, 'qty': qty, 'price': price,
                          'at': moment.astimezone(NY), 'root': root, 'contract': contract, 'account': account})  # NY clock times
    return fills, rejected


@router.post('/companion/fills')
async def companion_fills(request: Request, x_nova_companion_token: str | None = Header(default=None)):
    unavailable = _check_token(x_nova_companion_token)
    if unavailable is not None:
        return unavailable
    import main  # late: tests monkeypatch main.load_journal / save_journal

    body = await _json_body(request, 256_000)
    if not isinstance(body, dict) or not isinstance(body.get('fills'), list):
        raise HTTPException(status_code=400, detail='Send {"broker": "paper", "fills": [...]}')
    broker = str(body.get('broker') or '').strip().lower()
    if broker not in BOOKS:
        raise HTTPException(status_code=400, detail='broker must be paper or tradovate')
    if len(body['fills']) > MAX_FILLS:
        raise HTTPException(status_code=413, detail=f'at most {MAX_FILLS} fills per call')
    account = str(body.get('account') or ('TradingView Paper' if broker == 'paper' else 'Tradovate')).strip()[:120]
    book = BOOKS[broker]

    fills, rejected = to_fills(body['fills'], account)
    rows, still_open = match_fills(fills)
    existing = main.load_journal()
    rows = mark_duplicates(rows, existing)
    context = main.journal_trade_context()
    batch = 'auto_' + datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S') + '_' + uuid.uuid4().hex[:6]
    added, skipped = [], 0
    for row in rows:
        if row.get('duplicate'):
            skipped += 1
            continue
        payload = {key: row[key] for key in _ADD_FIELDS if key in row}
        payload['trade_mode'] = book
        payload['trade_date_explicit'] = True
        session = _session_for(row)
        if session:
            payload['session'] = session
        try:
            trade = main.build_journal_trade(payload, context)
        except HTTPException as exc:
            rejected.append({'fill': (row.get('lines') or [None])[0], 'reason': str(exc.detail)})
            continue
        trade['source'] = 'auto:tradingview-' + broker
        trade['import_id'] = batch
        added.append(trade)
    if added:
        main.save_journal(list(existing) + added)
    return {
        'status': 'ok', 'book': book, 'added': len(added), 'skipped_duplicates': skipped,
        'open_positions': [{'contract': p['contract'], 'qty': p['qty']} for p in still_open],
        'rejected': rejected,
        'trades': [{k: t.get(k) for k in ('trade_date', 'ticker', 'direction', 'entry_time', 'exit_time',
                                          'entry_price', 'exit_price', 'size', 'realized_pnl')} for t in added],
    }
