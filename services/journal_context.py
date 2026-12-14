"""services/journal_context.py — the user's own journal, summarised for NOVA's chat.

Read-only. It answers questions like "how many losses do I have today?" from the
same LIVE, closed trades the Today page counts. These are the user's manual trades,
kept apart from NOVA's quant research. Nothing here writes, places or changes anything.
"""
from __future__ import annotations

from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

_NY = ZoneInfo('America/New_York')
_CLOSED = {'WIN', 'LOSS', 'BREAKEVEN', 'EOD_CLOSE'}
_SETUP_NAMES = {'POWELL_10AM': '10 AM reversal'}


def _pnl(t: dict) -> float:
    for key in ('realized_pnl', 'pnl'):
        try:
            return float(t.get(key))
        except (TypeError, ValueError):
            continue
    return 0.0


def _money(v: float) -> str:
    return ('+' if v > 0 else ('-' if v < 0 else '')) + '$' + format(abs(v), ',.2f')


def _setup(t: dict) -> str:
    code = str(t.get('setup_type') or '').strip().upper()
    if code:
        return _SETUP_NAMES.get(code, code)
    return str(t.get('protocol') or '').strip()[:40] or 'untagged'


def _wl(rows: list) -> str:
    w = sum(1 for t in rows if _pnl(t) > 0)
    l = sum(1 for t in rows if _pnl(t) < 0)
    return f'{w}W {l}L {len(rows) - w - l}BE'


def _is_live_closed(t: dict) -> bool:
    return (str(t.get('trade_mode') or 'LIVE').upper() == 'LIVE'
            and str(t.get('outcome') or '').upper() in _CLOSED)


def journal_context(trades: list, system: dict | None = None, today: date | None = None) -> str:
    """One compact block. `trades` must already carry effective trading dates."""
    today = today or datetime.now(_NY).date()
    system = system or {}
    rows = [t for t in trades if isinstance(t, dict)]
    live = [t for t in rows if _is_live_closed(t)]
    paper = [t for t in rows if str(t.get('trade_mode') or 'LIVE').upper() == 'PAPER']
    ev = [t for t in rows if str(t.get('trade_mode') or 'LIVE').upper() == 'EVAL'
          and str(t.get('outcome') or '').upper() in _CLOSED]
    d = today.isoformat()
    week_start = (today - timedelta(days=today.weekday())).isoformat()
    month = d[:7]

    def on(t):
        return str(t.get('trade_date') or '')[:10]

    t_day = sorted((t for t in live if on(t) == d), key=lambda t: str(t.get('entry_time') or ''))
    t_week = [t for t in live if week_start <= on(t) <= d]
    t_month = [t for t in live if on(t)[:7] == month]

    max_losses = system.get('max_losses_per_day')
    max_trades = system.get('max_trades_per_day')
    losses_today = sum(1 for t in t_day if _pnl(t) < 0)

    lines = [
        "YOUR JOURNAL - the user's own manual trades (read-only; separate from NOVA's quant research and its locked signal).",
        f'Today {d} ({today.strftime("%A")}), live book: {len(t_day)} trade(s), {_wl(t_day)}, net {_money(sum(map(_pnl, t_day)))}.',
    ]
    if max_losses or max_trades:
        lines.append(f'Rules from the Journal system settings: max {max_losses} losses and max {max_trades} trades per day. '
                     f'Losses today: {losses_today} of {max_losses}.')
    for t in t_day[:8]:
        lines.append(f'- {str(t.get("entry_time") or "--:--")[:5]} {str(t.get("ticker") or "")} '
                     f'{str(t.get("direction") or "").upper()} {_setup(t)} {_money(_pnl(t))}')
    lines.append(f'This week: {len(t_week)} trade(s), {_wl(t_week)}, net {_money(sum(map(_pnl, t_week)))}.')
    if t_month:
        by_day: dict = {}
        for t in t_month:
            by_day[on(t)] = by_day.get(on(t), 0.0) + _pnl(t)
        best = max(by_day.items(), key=lambda kv: kv[1])
        worst = min(by_day.items(), key=lambda kv: kv[1])
        lines.append(f'This month ({month}): {len(t_month)} trade(s), {_wl(t_month)}, net {_money(sum(map(_pnl, t_month)))}; '
                     f'best day {best[0]} {_money(best[1])}, worst day {worst[0]} {_money(worst[1])}.')
        setups: dict = {}
        for t in t_month:
            s = setups.setdefault(_setup(t), [0, 0, 0.0])
            s[0] += 1
            s[1] += 1 if _pnl(t) > 0 else 0
            s[2] += _pnl(t)
        lines.append('By setup this month: ' + '; '.join(
            f'{k} {v[0]} trade(s), {v[1]} win(s), net {_money(v[2])}' for k, v in sorted(setups.items(), key=lambda kv: -kv[1][0])) + '.')
    else:
        lines.append(f'This month ({month}): no closed live trades.')
    if ev:
        ev_day = [t for t in ev if on(t) == d]
        lines.append(f'Eval book (prop-firm evaluation, kept apart from live): today {len(ev_day)} trade(s), {_wl(ev_day)}, '
                     f'net {_money(sum(map(_pnl, ev_day)))}; all time {len(ev)} closed, net {_money(sum(map(_pnl, ev)))}.')
    lines.append(f'All time: {len(live)} closed live trade(s), net {_money(sum(map(_pnl, live)))}. Paper studies: {len(paper)}.')
    return '\n'.join(lines)
