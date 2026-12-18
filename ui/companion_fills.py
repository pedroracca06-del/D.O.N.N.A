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
the whole visible history every time. Paper fills go to the PAPER book, Tradovate fills to LIVE,
unless the account was put in another book from the Journal (POST /journal/account-book: EVAL for an eval).
Each new trade is built by main.build_journal_trade (the /journal/add rules), source
'auto:tradingview-paper' / 'auto:tradingview-tradovate'. Nothing here trades.

Commission (2026-12-11): each fill may carry TradingView's fee ("commission"); the trade's
realized_pnl is then net of it (gross kept as gross_pnl, the fee in commission), like the account.

Auto tags (2026-12-11, services/trade_context.py), facts only, never read from free text:
  * "orders" (optional, the stop/limit orders from TradingView's order history) give the stop and
    TP1 of the position, so the journal has the planned risk, planned R:R and result in R;
  * a trade entered 10:00-11:59 New York gets `ten_am` facts from NQ 1-minute bars (run side,
    sweep, 5-minute reclaim of the 10:00 open, retest or not, where the stop sat). When the
    reversal pattern is there it is tagged setup 10 AM reversal (setup_source 'auto'), plus Key
    open / Liquidity sweep / Sweep point where they apply. Pedro can change any of it.
"""
from __future__ import annotations

import re
import uuid
from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, Header, HTTPException, Request

from services import trade_context
from services.trade_import import NY, POINT_VALUES, _root_symbol, mark_duplicates, match_fills
from ui.companion_api import _check_token, _json_body
from ui.import_api import _ADD_FIELDS, _session_for

router = APIRouter()

MAX_FILLS = 500
MAX_ORDERS = 1000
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


def _fee(value) -> float | None:
    """The broker's commission on one fill: a number >= 0, else None (unknown, nothing is deducted)."""
    if value is None or value == '' or isinstance(value, bool):
        return None
    try:
        fee = abs(float(value))
    except (TypeError, ValueError):
        return None
    return fee if fee == fee and fee != float('inf') else None


def round_trip_commission(row: dict, fill_of: dict) -> float | None:
    """Commission of one round trip, from the fees TradingView charged on its fills.

    A fill can be shared by two trades (a reversal), so the fee is taken per contract: the
    average fee per contract on the trade's fills x its contracts in and out. None when any of
    its fills has no fee (then nothing is deducted and the P&L stays as the prices give it).
    """
    used = [fill_of[n] for n in row.get('lines') or [] if n in fill_of]
    if not used or any(f.get('commission') is None for f in used):
        return None
    qty = sum(f['qty'] for f in used)
    try:
        size = float(row.get('size') or 0)
    except (TypeError, ValueError):
        return None
    if qty <= 0 or size <= 0:
        return None
    return round(sum(f['commission'] for f in used) / qty * size * 2, 2)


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
                          'at': moment.astimezone(NY), 'root': root, 'contract': contract, 'account': account,  # NY clock times
                          'commission': _fee(item.get('commission'))})
    return fills, rejected


def fetch_bars():
    """1-minute NQ bars for the 10 AM facts (tests replace this; None means no facts)."""
    return trade_context.fetch_nq_bars()


def auto_tags(row: dict, payload: dict, orders: list, at_of: dict, bars: dict) -> dict:
    """Add stop/TP1 and fact-based tags to `payload`; return extra fields stored after the build."""
    lines = [n for n in row.get('lines') or [] if n in at_of]
    entry_at = row.get('_sort') or (min(at_of[n] for n in lines) if lines else None)
    if not isinstance(entry_at, datetime):
        return {}
    exit_at = max([at_of[n] for n in lines] or [entry_at])
    direction = str(row.get('direction') or '').upper()
    try:
        entry, exit_ = float(row.get('entry_price')), float(row.get('exit_price'))
    except (TypeError, ValueError):
        return {}
    extra: dict = {}
    br = trade_context.bracket(orders, direction, entry, int(entry_at.timestamp() * 1000),
                               int(exit_at.timestamp() * 1000), str(row.get('ticker') or ''))
    if br['stop'] is not None:
        payload['stop'] = br['stop']
        risk = abs(entry - br['stop'])
        sign = 1 if direction == 'LONG' else -1
        extra['result_r'] = round((exit_ - entry) * sign / risk, 2)
        if br['target'] is not None:
            payload['tp1'] = br['target']
            extra['planned_rr'] = round(abs(br['target'] - entry) / risk, 2)
    elif br['target'] is not None:
        payload['tp1'] = br['target']
    ny = entry_at.astimezone(NY)
    if 600 <= ny.hour * 60 + ny.minute < 720:
        if 'nq' not in bars:
            bars['nq'] = fetch_bars()
        facts = trade_context.ten_am_facts(bars['nq'] or [], direction, entry_at, br['stop'])
        if facts:
            extra['ten_am'] = facts
            tags = trade_context.tags_from(facts)
            if tags.get('setup_type') and not payload.get('setup_type'):
                payload['setup_type'] = tags['setup_type']
                extra['setup_source'] = 'auto'
            if tags.get('confluence_tags'):
                payload['confluence_tags'] = list(dict.fromkeys(list(payload.get('confluence_tags') or []) + tags['confluence_tags']))
            if tags.get('stop_protection') and not payload.get('stop_protection'):
                payload['stop_protection'] = tags['stop_protection']
    return extra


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
    orders = body.get('orders') if isinstance(body.get('orders'), list) else []
    if len(orders) > MAX_ORDERS:
        raise HTTPException(status_code=413, detail=f'at most {MAX_ORDERS} orders per call')
    account = str(body.get('account') or ('TradingView Paper' if broker == 'paper' else 'Tradovate')).strip()[:120]
    # an account can be put in another book from the Journal (e.g. a prop-firm eval -> EVAL)
    chosen = ((main.load_journal_workspace().get('system') or {}).get('account_books') or {}).get(account)
    book = chosen if chosen in ('LIVE', 'EVAL', 'PAPER') else BOOKS[broker]

    fills, rejected = to_fills(body['fills'], account)
    rows, still_open = match_fills(fills)
    existing = main.load_journal()
    rows = mark_duplicates(rows, existing)
    context = main.journal_trade_context()
    batch = 'auto_' + datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S') + '_' + uuid.uuid4().hex[:6]
    at_of = {f['line']: f['at'] for f in fills}
    fill_of = {f['line']: f for f in fills}
    bars: dict = {}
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
        extra = auto_tags(row, payload, orders, at_of, bars)
        fee = round_trip_commission(row, fill_of)
        if fee is not None and payload.get('realized_pnl') is not None:
            # the journal's P&L is what the account made: TradingView's commission comes off
            extra['gross_pnl'] = round(float(payload['realized_pnl']), 2)
            payload['commission'] = fee
            payload['realized_pnl'] = round(float(payload['realized_pnl']) - fee, 2)
        try:
            trade = main.build_journal_trade(payload, context)
        except HTTPException as exc:
            rejected.append({'fill': (row.get('lines') or [None])[0], 'reason': str(exc.detail)})
            continue
        trade.update(extra)
        trade['source'] = 'auto:tradingview-' + broker
        trade['import_id'] = batch
        added.append(trade)
    guard = None
    if added:
        main.save_journal(list(existing) + added)
        from services import trade_guard   # Pedro's trade rules -> phone + Today banner (notifications only)
        guard = trade_guard.on_trades_logged(list(existing) + added, added)
    return {
        'guard': guard, 'status': 'ok', 'book': book, 'added': len(added), 'skipped_duplicates': skipped,
        'open_positions': [{'contract': p['contract'], 'qty': p['qty']} for p in still_open],
        'rejected': rejected,
        'trades': [{**{k: t.get(k) for k in ('trade_date', 'ticker', 'direction', 'entry_time', 'exit_time',
                                             'entry_price', 'exit_price', 'size', 'realized_pnl', 'stop', 'tp1',
                                             'setup_type', 'planned_rr', 'result_r', 'commission', 'gross_pnl')},
                    'index': len(existing) + i} for i, t in enumerate(added)],
    }
