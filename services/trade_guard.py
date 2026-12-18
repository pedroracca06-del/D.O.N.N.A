"""services/trade_guard.py -- Pedro's trade rules as a guardrail (2026-12-18).

Pedro's rules: 1 trade per session, at most 2 trades a day, and no new trade within 10 minutes of the last one
closing. When the companion logs a closed trade (POST /companion/fills), NOVA checks the rules against that day's
trades in the same book and account, sends a Web Push to NOVA Pocket ("Trade closed -$57.50 · EVAL" / "NY AM 1/1
used · today 1/2 · next trade after 10:18"), and keeps the last few for GET /companion/guard (the Today banner).
A broken rule is said plainly ("Rule broken · 2nd trade in NY AM"). Notifications only: nothing here places,
changes, cancels or blocks an order.

Sessions by the New York clock (every minute of the day falls in one; an evening trade carries the next trading
date, as in the journal): Asia 18:00-02:00, London 02:00-09:30, NY AM 09:30-12:00, NY PM 12:00-18:00.
"""
from __future__ import annotations

import threading
from datetime import date, datetime, timedelta, timezone

from core.config import NY_TZ
from services import pocket_setup

GUARD_FILE = 'trade_guard.json'
KEEP = 30
GAP_MINUTES = 10
PER_SESSION = 1
PER_DAY = 2
SHOW_HOURS = 12            # the banner hides older notes

# (name, start, end) in minutes after 18:00 New York (the start of the trading day)
SESSIONS = (('Asia', 0, 480), ('London', 480, 930), ('NY AM', 930, 1080), ('NY PM', 1080, 1440))

_lock = threading.RLock()


def day_minute(hhmm) -> int | None:
    """'10:05' -> minutes after 18:00 of the trading day (so 20:00 sorts before 09:30)."""
    try:
        h, m = str(hhmm or '').strip().split(':')[:2]
        minute = int(h) * 60 + int(m)
    except ValueError:
        return None
    if not 0 <= minute < 1440:
        return None
    return (minute - 18 * 60) % 1440


def clock(k: int) -> str:
    minute = (k + 18 * 60) % 1440
    return f'{minute // 60:02d}:{minute % 60:02d}'


def session_of(k: int) -> tuple[str, int, int]:
    for name, start, end in SESSIONS:
        if start <= k < end:
            return name, start, end
    return SESSIONS[-1]


def _exit_minute(t: dict) -> int:
    k = day_minute(t.get('exit_time'))
    return day_minute(t.get('entry_time')) if k is None else k


def _money(value) -> str:
    try:
        v = float(value)
    except (TypeError, ValueError):
        return ''
    return ('+' if v >= 0 else '−') + f'${abs(v):,.2f}'


def _counts(t: dict) -> bool:
    return isinstance(t, dict) and str(t.get('outcome', '')).upper() != 'REJECTED' and day_minute(t.get('entry_time')) is not None


def _same_book(a: dict, b: dict) -> bool:
    return (str(a.get('trade_mode') or 'LIVE').upper() == str(b.get('trade_mode') or 'LIVE').upper()
            and str(a.get('account') or '') == str(b.get('account') or '')
            and str(a.get('trade_date') or '') == str(b.get('trade_date') or ''))


def _recent(trade_date, today: date) -> bool:
    try:
        d = date.fromisoformat(str(trade_date)[:10])
    except ValueError:
        return False
    return abs((d - today).days) <= 1 or (d.weekday() == 0 and 0 < (d - today).days <= 3)


def review(journal: list, added: list, today: date | None = None) -> dict | None:
    """Check the rules for the newly logged trades. Returns the note to show and push, or None (old trades only)."""
    today = today or datetime.now(NY_TZ).date()
    fresh = [t for t in added if _counts(t) and _recent(t.get('trade_date'), today)]
    if not fresh:
        return None
    pool = [t for t in journal if _counts(t)]
    for t in added:
        if _counts(t) and not any(t is p for p in pool):
            pool.append(t)
    broken: list[str] = []
    for t in fresh:
        day = sorted((p for p in pool if _same_book(p, t)), key=lambda p: day_minute(p.get('entry_time')))
        idx = next(i for i, p in enumerate(day) if p is t)
        before = day[:idx]
        k = day_minute(t.get('entry_time'))
        name = session_of(k)[0]
        at = clock(k)
        in_session = [p for p in before if session_of(day_minute(p.get('entry_time')))[0] == name]
        if len(in_session) >= PER_SESSION:
            broken.append(f'{at}: trade {len(in_session) + 1} in {name} (rule: {PER_SESSION} a session)')
        if len(before) >= PER_DAY:
            broken.append(f'{at}: trade {len(before) + 1} today (rule: {PER_DAY} a day)')
        exits = [_exit_minute(p) for p in before]
        if exits:
            gap = k - max(exits)
            if gap < GAP_MINUTES:
                broken.append(f'{at}: {max(gap, 0)} min after the last trade closed (rule: wait {GAP_MINUTES})')

    last = max(fresh, key=_exit_minute)
    day = [p for p in pool if _same_book(p, last)]
    k_in = day_minute(last.get('entry_time'))
    k_out = _exit_minute(last)
    name, _, end = session_of(k_in)
    used = sum(1 for p in day if session_of(day_minute(p.get('entry_time')))[0] == name)
    gap_until = k_out + GAP_MINUTES
    if len(day) >= PER_DAY:
        next_after, nxt = None, 'done for today'
    elif used >= PER_SESSION:
        if end >= 1440:
            next_after, nxt = None, 'done for today'
        else:
            k = max(end, gap_until)
            next_after = clock(k)
            nxt = f'next trade from {next_after} ({session_of(k)[0]})'
    else:
        next_after = clock(min(gap_until, 1439))
        nxt = f'next trade after {next_after}'
    book = str(last.get('trade_mode') or 'LIVE').upper()
    pnl = _money(last.get('realized_pnl'))
    status = f'{name} {min(used, 9)}/{PER_SESSION} used  ·  today {min(len(day), 9)}/{PER_DAY}  ·  {nxt}'
    if broken:
        title = f'Rule broken · {book}'
        body = '; '.join(broken[:3]) + '  ·  ' + status
    else:
        title = f'Trade closed {pnl} · {book}'.replace('  ', ' ')
        body = status
    return {
        'trade_date': str(last.get('trade_date') or ''), 'book': book, 'account': str(last.get('account') or ''),
        'title': title, 'body': body, 'broken': broken, 'session': name, 'session_used': used,
        'day_count': len(day), 'next_after': next_after, 'pnl': last.get('realized_pnl'),
    }


def _load() -> list:
    rows = pocket_setup._read(GUARD_FILE, [])
    return [r for r in rows if isinstance(r, dict)] if isinstance(rows, list) else []


def notes() -> list[dict]:
    """Newest first, only those from the last SHOW_HOURS."""
    now = datetime.now(timezone.utc)
    out = []
    for r in reversed(_load()):
        try:
            if now - datetime.fromisoformat(str(r.get('at'))) < timedelta(hours=SHOW_HOURS):
                out.append(r)
        except ValueError:
            continue
    return out


def on_trades_logged(journal: list, added: list, *, today: date | None = None,
                     now: datetime | None = None, background: bool | None = None) -> dict | None:
    """Called after new trades are saved. Never raises: a guard problem must not stop the journal."""
    try:
        note = review(journal, added, today)
        if note is None:
            return None
        note = {'at': (now or datetime.now(timezone.utc)).isoformat(), **note}
        with _lock:
            rows = _load()
            rows.append(note)
            pocket_setup._write(GUARD_FILE, rows[-KEEP:])
        message = {'title': note['title'], 'body': note['body'], 'tag': 'nova-guard', 'url': '/'}
        if pocket_setup.subscriptions():
            if pocket_setup.BACKGROUND if background is None else background:
                threading.Thread(target=pocket_setup.send_to_all, args=(message,), daemon=True).start()
            else:
                pocket_setup.send_to_all(message)
        return note
    except Exception:
        return None
