"""services/trade_context.py -- facts about an auto-logged trade (Pedro, 2026-12-11).

Two read-only helpers used by POST /companion/fills:

  bracket(orders, ...)   the stop and target orders Pedro attached in TradingView, so the journal
                         knows the planned risk, the planned reward-to-risk and the result in R;
  ten_am_facts(bars, ...) for trades entered 10:00-11:59 New York: what the 10 AM open did before
                         the entry (run side, liquidity sweep, 5-minute reclaim, retest or not, where
                         the stop sat against the run). Same definitions as hypothesis H-013.

Pure functions: no file, network or clock access. fetch_nq_bars() is the only network call
(yfinance NQ=F 1-minute bars, same price as MNQ) and returns None on any failure, so a missing
feed only means fewer facts, never a failed log.
"""
from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any
from zoneinfo import ZoneInfo

NY = ZoneInfo('America/New_York')
SIDE_PTS, RECLAIM_PTS = 5.0, 1.0
STOP_TYPES, LIMIT_TYPE = (3, 4), 1
PLACE_SLACK_MS = 120_000


def _f(value):
    try:
        out = float(value)
    except (TypeError, ValueError):
        return None
    return out if out == out else None


def _root(symbol: str) -> str:
    text = str(symbol or '').split(':')[-1].upper()
    return text[:3] if text.startswith(('MNQ', 'MES', 'MGC', 'MYM')) else text[:2]


# ── stop / target orders ──

def bracket(orders: list, direction: str, entry: float, entry_ms: int, exit_ms: int, root: str) -> dict:
    """Earliest protective stop and limit target placed for this position (between entry - 2 min and exit).

    Only orders on the closing side and on the right side of the entry count. TradingView keeps one
    order when a stop is dragged, so a stop moved to break-even or into profit is not a risk and is
    ignored. Returns {'stop': price | None, 'target': price | None}.
    """
    long_ = direction == 'LONG'
    close_side = -1 if long_ else 1
    stops, targets = [], []
    for o in orders if isinstance(orders, list) else []:
        if not isinstance(o, dict):
            continue
        try:
            side, kind, placed = int(o.get('side')), int(o.get('type')), int(o.get('placed') or 0)
        except (TypeError, ValueError):
            continue
        if side != close_side or not placed or not (entry_ms - PLACE_SLACK_MS <= placed <= exit_ms + 5000):
            continue
        if root and _root(o.get('symbol')) != root:
            continue
        if kind in STOP_TYPES:
            px = _f(o.get('stop_price'))
            if px is not None and ((long_ and px <= entry - 1) or (not long_ and px >= entry + 1)):
                stops.append((placed, px))
        elif kind == LIMIT_TYPE:
            px = _f(o.get('limit_price'))
            if px is not None and ((long_ and px > entry) or (not long_ and px < entry)):
                targets.append((placed, px))
    return {'stop': min(stops)[1] if stops else None, 'target': min(targets)[1] if targets else None}


# ── the 10 AM open ──

def _mins(t: datetime) -> int:
    return t.hour * 60 + t.minute


def _candles(day_bars: list, until_min: int, width: int = 5) -> list:
    """Completed 5-minute candles from 09:30 that ended by `until_min`: (start, o, h, l, c)."""
    out = []
    for start in range(570, until_min - width + 1, width):
        chunk = [b for b in day_bars if start <= b[0] < start + width]
        if not chunk or chunk[-1][0] != start + width - 1:
            continue
        out.append((start, chunk[0][1], max(b[2] for b in chunk), min(b[3] for b in chunk), chunk[-1][4]))
    return out


def _swings(candles: list, before: int, idx: int, pick) -> list:
    out = []
    for m in range(2, len(candles) - 2):
        window = candles[m - 2:m + 3]
        if candles[m + 2][0] + 5 > before or any(window[k + 1][0] - window[k][0] != 5 for k in range(4)):
            continue
        x = window[2][idx]
        if pick(x, [window[0][idx], window[1][idx], window[3][idx], window[4][idx]]):
            out.append(x)
    return out


def ten_am_facts(bars: list, direction: str, entry_at: datetime, stop: float | None = None) -> dict | None:
    """Facts about the 10 AM open for a trade entered 10:00-11:59 New York, from 1-minute bars.

    bars: [(datetime aware, open, high, low, close), ...] covering the previous session and today up
    to the entry. Only bars that ended before the entry minute are read. Returns None outside the
    window or when the 10:00 bar is missing.
    """
    entry_at = entry_at.astimezone(NY)
    em = _mins(entry_at)
    if not 600 <= em < 720:
        return None
    sign = 1 if direction == 'LONG' else -1   # work in "long space": a short is the mirror
    day = entry_at.date()

    def mirror(b):
        t, o, h, l, c = b
        return (o, h, l, c) if sign == 1 else (-o, -l, -h, -c)

    rows = []
    for b in bars or []:
        t = b[0].astimezone(NY)
        rows.append((t,) + mirror(b))
    today = [(_mins(t), o, h, l, c) for t, o, h, l, c in rows if t.date() == day and _mins(t) < em]
    ten = [r for r in today if r[0] == 600]
    if not ten:
        return None
    O = ten[0][1]
    prev_days = sorted({t.date() for t, *_ in rows if t.date() < day and 570 <= _mins(t) < 960})
    levels = []   # (price in long space, name for the run side in long space)
    if prev_days:
        pd_ = prev_days[-1]
        pd_rows = [r for r in rows if r[0].date() == pd_ and 570 <= _mins(r[0]) < 960]
        levels.append((min(r[3] for r in pd_rows), 'previous day low'))
        close_at = datetime.combine(pd_, datetime.min.time(), tzinfo=NY) + timedelta(hours=16)
        overnight = [r for r in rows if close_at <= r[0] and (r[0].date() < day or _mins(r[0]) < 570)]
        if overnight:
            levels.append((min(r[3] for r in overnight), 'overnight low'))
    pre = [r for r in today if 480 <= r[0] < 570]
    orb = [r for r in today if 570 <= r[0] < 600]
    if pre:
        levels.append((min(r[3] for r in pre), 'pre-open low'))
    if orb:
        levels.append((min(r[3] for r in orb), '9:30 range low'))
    candles = _candles(today, em)
    after = [cd for cd in candles if cd[0] >= 600]
    run, swept, reclaim = 0, None, None
    for cd in after:
        start, _o, _h, low, close = cd
        if swept is None:
            pool = levels + [(x, '5m swing low') for x in _swings(candles, start, 3, lambda x, nb: x < min(nb))]
            hit = [name for px, name in pool if px < O and low < px]
            if hit:
                swept = hit[0]
        if run == 0:
            if close <= O - SIDE_PTS:
                run = -1
            elif close >= O + SIDE_PTS:
                run = 1
            continue
        if run == -1 and reclaim is None and close >= O + RECLAIM_PTS:
            reclaim = cd
            break
    since_ten = [r for r in today if r[0] >= 600]
    run_extreme = min(r[3] for r in since_ten)
    retest = None
    if reclaim is not None:
        retest = any(r[3] <= O for r in today if r[0] >= reclaim[0] + 5)
    flip = (lambda name: name) if sign == 1 else (lambda name: name.replace('low', 'high'))
    facts: dict[str, Any] = {
        'open_10': round(O * sign, 2),
        'run': None if run == 0 else ('down' if run * sign == -1 else 'up'),
        'trade_vs_run': None if run == 0 else ('reversal' if run == -1 else 'with the run'),
        'sweep': flip(swept) if (swept and run == -1) else None,
        'reclaim_at': (f'{reclaim[0] // 60:02d}:{reclaim[0] % 60:02d}' if reclaim else None),
        'retest': retest,
        'run_extreme': round(run_extreme * sign, 2),
        'pattern': bool(run == -1 and reclaim is not None),
        'bars': 'NQ=F 1m',
    }
    s = None if stop is None else stop * sign
    if s is not None:
        if s <= run_extreme:
            facts['stop_at'] = 'beyond the run'
        elif reclaim is not None and s <= reclaim[3]:
            facts['stop_at'] = 'under the reclaim candle'
        else:
            facts['stop_at'] = 'inside the run'
    return facts


def tags_from(facts: dict | None) -> dict:
    """Journal tags implied by the facts (only adds; Pedro's own tags always win)."""
    if not facts:
        return {}
    out: dict[str, Any] = {'confluence_tags': []}
    if facts.get('pattern'):
        out['setup_type'] = 'POWELL_10AM'
        out['confluence_tags'].append('KEY_OPEN')
    if facts.get('sweep'):
        out['confluence_tags'].append('LIQUIDITY_SWEEP')
    if facts.get('stop_at') == 'beyond the run' and facts.get('sweep'):
        out['stop_protection'] = 'SWEEP_POINT'
    return out


def fetch_nq_bars() -> list | None:
    """NQ=F 1-minute bars for the last 5 days (yfinance). None on any failure."""
    try:
        import yfinance as yf
        df = yf.Ticker('NQ=F').history(period='5d', interval='1m', prepost=True)
        if df is None or df.empty:
            return None
        idx = df.index.tz_convert(NY) if df.index.tz is not None else df.index.tz_localize('UTC').tz_convert(NY)
        return [(t.to_pydatetime(), float(o), float(h), float(l), float(c))
                for t, o, h, l, c in zip(idx, df['Open'], df['High'], df['Low'], df['Close'])]
    except Exception:
        return None
