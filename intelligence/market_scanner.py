"""Scheduled display/chat market scanner with isolated storage and budget."""
from __future__ import annotations

import asyncio
import json
import os
import threading
from datetime import datetime, timedelta
from pathlib import Path

from core.config import DATA_DIR, NY_TZ
from core.state import load_macro_events, load_risk_state

from . import config, model_registry
from .gateway import request_provider_attempt
from .prompts.market_scanner import build_prompt, parse_response
from .scanner_budget import BudgetExceeded, BudgetStateUnavailable, ScannerBudgetLedger

XAI_API_KEY = (os.getenv('XAI_API_KEY') or '').strip()
SCAN_FILE = DATA_DIR / 'market_scan.json'
HISTORY_FILE = DATA_DIR / 'market_scan_history.jsonl'
BUDGET_FILE = DATA_DIR / 'market_scanner_budget.json'
SLOTS_FILE = DATA_DIR / 'market_scanner_slots.json'
SLOTS = ('08:40', '12:30', '15:15')
# NYSE full-day closures (official 2026-2027 schedule). Scheduled scans skip these.
NYSE_HOLIDAYS = frozenset({
    '2026-12-25',
    '2027-01-01', '2027-01-18', '2027-02-15', '2027-03-26', '2027-05-31',
    '2027-06-18', '2027-07-05', '2027-09-06', '2027-11-25', '2027-12-24',
})
_manual_lock = threading.Lock()
_last_manual_run: datetime | None = None


def _now_ny() -> datetime:
    return datetime.now(NY_TZ)


def _read_json(path: Path, default):
    try:
        return json.loads(path.read_text(encoding='utf-8')) if path.exists() else default
    except (OSError, ValueError, TypeError):
        return default


def _write_json(path: Path, value) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix('.tmp')
    tmp.write_text(json.dumps(value, indent=2, ensure_ascii=False), encoding='utf-8')
    os.replace(tmp, path)


def due_slot(now: datetime, completed: dict) -> str | None:
    now = now.astimezone(NY_TZ)
    if now.weekday() >= 5 or now.date().isoformat() in NYSE_HOLIDAYS:
        return None
    done = set(completed.get('slots') or []) if completed.get('date') == now.date().isoformat() else set()
    # A slot is eligible only until the next slot begins. This prevents a boot
    # at noon from replaying the morning scan and then running noon as well.
    minutes = now.hour * 60 + now.minute
    slot_minutes = [8 * 60 + 40, 12 * 60 + 30, 15 * 60 + 15]
    for index, slot in enumerate(SLOTS):
        upper = slot_minutes[index + 1] if index + 1 < len(slot_minutes) else 24 * 60
        if slot_minutes[index] <= minutes < upper and slot not in done:
            return slot
    return None


def next_run_et(now: datetime, completed: dict) -> str:
    cursor = now.astimezone(NY_TZ)
    for day_offset in range(8):
        day = (cursor + timedelta(days=day_offset)).date()
        if day.weekday() >= 5 or day.isoformat() in NYSE_HOLIDAYS:
            continue
        done = set(completed.get('slots') or []) if completed.get('date') == day.isoformat() else set()
        for slot in SLOTS:
            hour, minute = map(int, slot.split(':'))
            candidate = datetime(day.year, day.month, day.day, hour, minute, tzinfo=NY_TZ)
            if candidate > cursor and slot not in done:
                return candidate.isoformat()
    return ''


def _scheduled_slots_left(now: datetime) -> int:
    if now.weekday() >= 5 or now.date().isoformat() in NYSE_HOLIDAYS:
        return 0
    completed = _read_json(SLOTS_FILE, {'date': now.date().isoformat(), 'slots': []})
    done = set(completed.get('slots') or []) if completed.get('date') == now.date().isoformat() else set()
    minutes = now.hour * 60 + now.minute
    starts = [int(x.split(':')[0]) * 60 + int(x.split(':')[1]) for x in SLOTS]
    left = 0
    for index, slot in enumerate(SLOTS):
        window_end = starts[index + 1] if index + 1 < len(starts) else 24 * 60
        if slot not in done and minutes < window_end:
            left += 1
    return left


def manual_run_allowed(now: datetime | None = None) -> bool:
    """Manual scans only use requests the schedule does not still need today."""
    now = (now or _now_ny()).astimezone(NY_TZ)
    try:
        used = int(_ledger().snapshot(now=now)['request_count'])
    except BudgetStateUnavailable:
        return False
    return used + _scheduled_slots_left(now) < config.NOVA_SCANNER_DAILY_REQUEST_LIMIT


def claim_manual_run(now: datetime | None = None) -> bool:
    global _last_manual_run
    now = (now or _now_ny()).astimezone(NY_TZ)
    if not manual_run_allowed(now):
        return False
    with _manual_lock:
        if _last_manual_run is not None and now - _last_manual_run < timedelta(minutes=10):
            return False
        _last_manual_run = now
        return True


def _ledger() -> ScannerBudgetLedger:
    return ScannerBudgetLedger(BUDGET_FILE, config.NOVA_SCANNER_DAILY_COST_LIMIT_USD,
                               config.NOVA_SCANNER_DAILY_REQUEST_LIMIT)


def _estimated_cost(prompt: str) -> float:
    pricing = model_registry.get_model_pricing(config.NOVA_SCANNER_MODEL)
    if pricing is None:
        return config.NOVA_SCANNER_DAILY_COST_LIMIT_USD + 1.0
    tokens = (len(prompt) // 4 / 1_000_000) * pricing.input_price_per_mtok
    output = (3000 / 1_000_000) * pricing.output_price_per_mtok
    # Conservative reservation: two web calls + up to 40 X posts; prompt bars
    # profile search. Official 2026-12-03 rates: $5/1k web calls/posts.
    return tokens + output + 0.01 + 0.20


def _actual_cost(result) -> float:
    pricing = model_registry.get_model_pricing(result.model) or model_registry.get_model_pricing(config.NOVA_SCANNER_MODEL)
    token_cost = 0.0 if pricing is None else (
        result.input_tokens / 1_000_000 * pricing.input_price_per_mtok
        + result.output_tokens / 1_000_000 * pricing.output_price_per_mtok
    )
    usage = result.tool_usage or {}
    web_calls = usage.get('web_search_calls') or (1 if usage.get('server_side_tools') else 1)
    posts = usage.get('x_posts_fetched') or 20
    profiles = usage.get('x_users_fetched') or 0
    return token_cost + web_calls * 0.005 + posts * 0.005 + profiles * 0.01


def _context(now: datetime) -> dict:
    risk = load_risk_state()
    macro = load_macro_events()
    try:
        from market_calendar.service import get_calendar_payload
        calendar = get_calendar_payload(days=2, now=now)
    except Exception:
        calendar = {'status': 'unavailable', 'items': []}
    snapshot = risk.get('market_snapshot') or {}
    return {
        'now_et': now.isoformat(),
        'session': risk.get('nova_session') or risk.get('donna_session'),
        'nq': snapshot.get('NQ') or {}, 'es': snapshot.get('ES') or {},
        'levels': risk.get('key_levels') or risk.get('levels') or {},
        'macro_today': macro.get('events') or [],
        'calendar_today_tomorrow': calendar.get('items') or [],
    }


def _store_record(record: dict) -> None:
    _write_json(SCAN_FILE, record)
    history = []
    if HISTORY_FILE.exists():
        try:
            history = [json.loads(line) for line in HISTORY_FILE.read_text(encoding='utf-8').splitlines() if line.strip()]
        except (OSError, ValueError):
            history = []
    history = (history + [record])[-30:]
    HISTORY_FILE.parent.mkdir(parents=True, exist_ok=True)
    HISTORY_FILE.write_text(''.join(json.dumps(x, ensure_ascii=False) + '\n' for x in history), encoding='utf-8')


def _failure_reason(exc: BaseException) -> str:
    """Short, content-free reason: error class, HTTP status, and xAI's own message."""
    parts = [type(exc).__name__]
    code = getattr(exc, 'error_code', None)
    if code is not None:
        parts.append(str(getattr(code, 'value', code)))
    if getattr(exc, 'http_status', None):
        parts.append('HTTP ' + str(exc.http_status))
    detail = getattr(exc, 'detail', '') or (str(exc) if isinstance(exc, ValueError) else '')
    if detail:
        parts.append(' '.join(str(detail).split())[:240])
    return ' | '.join(parts)


def run_scan(*, now: datetime | None = None) -> dict:
    now = (now or _now_ny()).astimezone(NY_TZ)
    if not XAI_API_KEY:
        return {'status': 'not_configured'}
    prompt = build_prompt(_context(now))
    ledger = _ledger()
    try:
        reservation = ledger.reserve(_estimated_cost(prompt), now=now)
    except BudgetExceeded:
        record = {'status': 'budget_reached', 'as_of': now.isoformat(), 'scan': None}
        _store_record(record)
        return record
    except BudgetStateUnavailable:
        record = {'status': 'error', 'as_of': now.isoformat(), 'scan': None, 'error': 'budget state unavailable'}
        _store_record(record)
        return record
    try:
        result = request_provider_attempt(
            provider_name='xai', prompt=prompt, max_tokens=3000, timeout=90,
        )
        ledger.settle(reservation, _actual_cost(result), now=now)
        scan = parse_response(result.text)
    except Exception as exc:
        reason = _failure_reason(exc)
        print(f'[market_scanner] scan failed: {reason}')
        try:
            # A provider attempt may have consumed tokens/tools even when it
            # timed out or returned malformed output. Charge the conservative
            # reservation when exact usage is unavailable; never make a paid
            # failed attempt look free.
            ledger.settle(reservation, reservation.amount, now=now)
        except BudgetStateUnavailable:
            pass
        record = {'status': 'error', 'as_of': now.isoformat(), 'scan': None, 'error': 'scanner request failed',
                  'reason': reason}
        _store_record(record)
        return record
    record = {'status': 'ok', 'as_of': now.isoformat(), 'scan': scan}
    _store_record(record)
    return record


def get_status(*, now: datetime | None = None) -> dict:
    now = (now or _now_ny()).astimezone(NY_TZ)
    completed = _read_json(SLOTS_FILE, {'date': now.date().isoformat(), 'slots': []})
    try:
        budget = _ledger().snapshot(now=now)
    except BudgetStateUnavailable:
        budget = {'spent_usd': 0.0, 'request_count': 0}
    record = _read_json(SCAN_FILE, {})
    status = record.get('status') or 'none'
    if not XAI_API_KEY:
        status = 'not_configured'
    elif (budget['spent_usd'] >= config.NOVA_SCANNER_DAILY_COST_LIMIT_USD
          or budget['request_count'] >= config.NOVA_SCANNER_DAILY_REQUEST_LIMIT):
        status = 'budget_reached'
    return {
        'status': status,
        'scan': record.get('scan') if record.get('status') == 'ok' else None,
        'manual_run_allowed': bool(XAI_API_KEY) and status != 'budget_reached' and manual_run_allowed(now),
        'last_error': record.get('reason') if record.get('status') == 'error' else None,
        'next_run_et': next_run_et(now, completed),
        'spent_today_usd': round(float(budget['spent_usd']), 6),
        'cap_usd': config.NOVA_SCANNER_DAILY_COST_LIMIT_USD,
    }


async def scanner_loop() -> None:
    if not XAI_API_KEY:
        return
    while True:
        try:
            now = _now_ny()
            completed = _read_json(SLOTS_FILE, {'date': now.date().isoformat(), 'slots': []})
            slot = due_slot(now, completed)
            if slot:
                await asyncio.to_thread(run_scan, now=now)
                if completed.get('date') != now.date().isoformat():
                    completed = {'date': now.date().isoformat(), 'slots': []}
                if slot not in completed['slots']:
                    completed['slots'].append(slot)
                    _write_json(SLOTS_FILE, completed)
        except Exception as exc:
            print(f'[market_scanner] scheduled scan failed: {type(exc).__name__}')
        await asyncio.sleep(30)


def assistant_context(now: datetime | None = None) -> tuple[str, list[str]]:
    now = (now or _now_ny()).astimezone(NY_TZ)
    record = _read_json(SCAN_FILE, {})
    if record.get('status') != 'ok' or not isinstance(record.get('scan'), dict):
        return '', []
    try:
        as_of = datetime.fromisoformat(record['scan']['as_of'].replace('Z', '+00:00')).astimezone(NY_TZ)
    except (KeyError, TypeError, ValueError):
        return '', []
    if now - as_of > timedelta(hours=6) or as_of > now + timedelta(minutes=5):
        return '', []
    scan = record['scan']
    sources = sorted({url for group in (scan.get('movers', []) + scan.get('themes', [])) for url in group.get('sources', [])})
    return f"Market scanner as of {scan['as_of']}: {json.dumps(scan, ensure_ascii=False)}", sources
