"""services/journal_stats.py -- the Journal "Stats" tab, computed honestly.

The question this answers, per setup: is Pedro's own version of the 10 AM
reversal / IFVG / OTE making money, compared with the mechanical backtest of
the same idea, and under which conditions (time, weekday, news day, his
behaviour, confluences, targets, stop protection)?

Pure functions only: no file, network or clock access except the optional
`today` used for the as-of stamp. The API layer (ui/stats_api.py) feeds it
with_journal_trading_dates(load_journal()).

Honesty rules (from TASK_PACKET_S_STATS_2026-12-10):
  * every bucket carries n; win_rate / avg are None when n == 0 (never 0%);
  * a setup verdict needs at least MIN_N trades, and is read off a bootstrap
    95% confidence range of the average $ per trade, never rounded up;
  * the confidence range is only computed from CI_MIN_N trades;
  * a trade with no setup_type is "untagged": its free text is never read to
    guess a setup;
  * unknown values (no time, no news flag, no target) get their own bucket.
"""
from __future__ import annotations

import random
from datetime import date, datetime, timezone

from core.state import journal_record_origin

MIN_N = 20            # trades needed before a setup gets a verdict
CI_MIN_N = 5          # trades needed before a confidence range is drawn
DELTA_MIN_N = 5       # trades needed on both sides of a confluence comparison
BOOTSTRAP_RESAMPLES = 2000
BOOTSTRAP_SEED = 20261210

CLOSED_OUTCOMES = ('WIN', 'LOSS', 'BREAKEVEN', 'EOD_CLOSE')
BOOKS = ('LIVE', 'EVAL', 'PAPER')   # EVAL: prop-firm evaluation accounts (Pedro, 2026-12-14)


def book_of(value) -> str:
    """A trade's book from its trade_mode: LIVE, EVAL or PAPER (anything else counts as LIVE)."""
    text = str(value or 'LIVE').strip().upper()
    return text if text in BOOKS else 'LIVE'

CORE_SETUPS = ('POWELL_10AM', 'IFVG', 'OTE')
SETUP_LABELS = {'POWELL_10AM': '10 AM reversal'}

CONFLUENCE_TAGS = (
    ('LIQUIDITY_SWEEP', 'Liquidity sweep'),
    ('FVG', 'FVG'),
    ('IFVG', 'Inverse FVG'),
    ('PD_ARRAY', 'Premium/discount'),
    ('OTE_ZONE', 'OTE zone'),
    ('HTF_FVG', 'HTF FVG'),
    ('SESSION_LEVEL', 'Session high/low'),
    ('PDH_PDL', 'PDH/PDL'),
    ('KEY_OPEN', 'Key open'),
    ('SMT', 'SMT'),
    ('DISPLACEMENT', 'Displacement'),
    ('HTF_BIAS', 'With HTF bias'),
)
CONFLUENCE_CODES = tuple(code for code, _ in CONFLUENCE_TAGS)

TARGETS = (('STOP', 'Stopped'), ('T1', 'T1'), ('T2', 'T2'), ('T3', 'T3'), ('MANUAL', 'Manual exit'))
TARGET_CODES = tuple(code for code, _ in TARGETS)

STOP_PROTECTIONS = (
    ('FVG', 'FVG'), ('SWEEP_POINT', 'Sweep point'), ('OTE_RANGE', 'OTE range'),
    ('HTF_LEVEL', 'HTF level'), ('SWING', 'Swing'), ('OTHER', 'Other'),
)
STOP_PROTECTION_CODES = tuple(code for code, _ in STOP_PROTECTIONS)

RULE_BREAK_FLAGS = ('FOMO', 'REVENGE', 'OVERSIZED', 'LATE_ENTRY', 'EARLY_EXIT', 'HESITATION')
FLAG_LABELS = {
    'FOMO': 'FOMO', 'REVENGE': 'Revenge', 'OVERSIZED': 'Oversized',
    'LATE_ENTRY': 'Late entry', 'EARLY_EXIT': 'Early exit', 'HESITATION': 'Hesitation',
}

# (key, label, start minute inclusive, end minute exclusive), New York time.
TIME_BUCKETS = (
    ('08:00-09:30', '08:00-09:30', 8 * 60, 9 * 60 + 30),
    ('09:30-10:00', '09:30-10:00', 9 * 60 + 30, 10 * 60),
    ('10:00-10:30', '10:00-10:30', 10 * 60, 10 * 60 + 30),
    ('10:30-11:30', '10:30-11:30', 10 * 60 + 30, 11 * 60 + 30),
    ('11:30-16:00', '11:30-16:00', 11 * 60 + 30, 16 * 60),
)
WEEKDAYS = ('Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun')

# Mechanical baselines: constants copied from the backtest RESULT.md files in
# NOVA-Work-Progress (per 1 MNQ, after $2.50 round-trip costs). They are the
# mechanical rule, not Pedro's trading, and are labelled that way everywhere.
#   H-011 RESULT.md: 10 AM reversal, most-sampled config n=42, win 24%, avg -9.1
#   H-009 RESULT.md: IFVG pooled n=522, win 31.0%, avg -2.69
#   H-010 RESULT.md: OTE pooled n=711, win 30.0%, avg -2.99
BASELINES = {
    'POWELL_10AM': {'source': 'H-011', 'n': 42, 'win_rate': 0.24, 'avg_1mnq': -9.1,
                    'text': 'Mechanical rule: too rare to judge, no edge found'},
    'IFVG': {'source': 'H-009', 'n': 522, 'win_rate': 0.31, 'avg_1mnq': -2.69,
             'text': 'Mechanical rule: no edge after costs'},
    'OTE': {'source': 'H-010', 'n': 711, 'win_rate': 0.30, 'avg_1mnq': -2.99,
            'text': 'Mechanical rule: no edge after costs'},
}


# ── input cleaning (shared with main.py's /journal/add and /journal/trade/update) ──

def clean_confluence_tags(value) -> list:
    """Vocabulary codes only, upper-cased, de-duplicated, in the order given."""
    if not isinstance(value, (list, tuple)):
        return []
    out = []
    for raw in value:
        code = str(raw or '').strip().upper()
        if code in CONFLUENCE_CODES and code not in out:
            out.append(code)
    return out[:len(CONFLUENCE_CODES)]


def clean_choice(value, allowed: tuple):
    """Return the upper-cased code, None for empty, or raise ValueError when unknown."""
    if value is None:
        return None
    code = str(value).strip().upper()
    if not code:
        return None
    if code not in allowed:
        raise ValueError(code)
    return code


# ── per-trade readers ──

def _num(value):
    try:
        out = float(value)
    except (TypeError, ValueError):
        return None
    return out if out == out and out not in (float('inf'), float('-inf')) else None


def trade_pnl(trade: dict) -> float:
    """realized_pnl, else pnl, else 0 (never estimated from prices)."""
    for key in ('realized_pnl', 'pnl'):
        value = _num(trade.get(key))
        if value is not None:
            return value
    return 0.0


def _result(trade: dict) -> str:
    outcome = str(trade.get('outcome', '')).upper()
    if outcome == 'EOD_CLOSE':
        pnl = trade_pnl(trade)
        return 'WIN' if pnl > 0 else ('LOSS' if pnl < 0 else 'BREAKEVEN')
    return outcome


def _book(trade: dict) -> str:
    return book_of(trade.get('trade_mode'))


def _minutes(value):
    text = str(value or '').strip()
    if len(text) < 4 or ':' not in text:
        return None
    hh, _, rest = text.partition(':')
    mm = rest[:2]
    if not (hh.isdigit() and mm.isdigit()):
        return None
    h, m = int(hh), int(mm)
    if not (0 <= h < 24 and 0 <= m < 60):
        return None
    return h * 60 + m


def _trade_minutes(trade: dict):
    minutes = _minutes(trade.get('entry_time'))
    return minutes if minutes is not None else _minutes(trade.get('exit_time'))


def time_bucket(trade: dict) -> str:
    minutes = _trade_minutes(trade)
    if minutes is None:
        return 'unknown'
    for key, _label, start, end in TIME_BUCKETS:
        if start <= minutes < end:
            return key
    return 'other'


def _weekday(trade: dict) -> str:
    try:
        return WEEKDAYS[date.fromisoformat(str(trade.get('trade_date') or '')[:10]).weekday()]
    except ValueError:
        return 'unknown'


def _flags(trade: dict) -> set:
    raw = trade.get('behavioral_flags')
    return {str(f).strip().upper() for f in raw} if isinstance(raw, list) else set()


def _tags(trade: dict) -> list:
    return clean_confluence_tags(trade.get('confluence_tags'))


# ── buckets ──

def bucket(key: str, label: str, trades: list) -> dict:
    pnls = [trade_pnl(t) for t in trades]
    results = [_result(t) for t in trades]
    n = len(trades)
    wins = results.count('WIN')
    losses = results.count('LOSS')
    net = round(sum(pnls), 2)
    return {
        'key': key, 'label': label, 'n': n, 'wins': wins, 'losses': losses,
        'be': n - wins - losses,
        'win_rate': round(wins / n, 4) if n else None,
        'avg': round(sum(pnls) / n, 2) if n else None,
        'net': net,
    }


def bootstrap_ci(pnls: list, resamples: int = BOOTSTRAP_RESAMPLES, seed: int = BOOTSTRAP_SEED):
    """95% bootstrap range of the average, or None below CI_MIN_N trades.

    A fresh random.Random(seed) per call, so the same trades always give the
    same range no matter what else was computed first.
    """
    n = len(pnls)
    if n < CI_MIN_N:
        return None
    rng = random.Random(seed)
    means = sorted(sum(rng.choice(pnls) for _ in range(n)) / n for _ in range(resamples))
    lo = means[int(0.025 * resamples)]
    hi = means[int(0.975 * resamples) - 1]
    return [round(lo, 2), round(hi, 2)]


def verdict(n: int, ci) -> tuple:
    if n < MIN_N or ci is None:
        return 'not_enough', f'Not enough trades yet ({n} of {MIN_N})'
    if ci[0] > 0:
        return 'positive', 'Making money: the whole 95% range of the average is above $0'
    if ci[1] < 0:
        return 'negative', 'Losing money: the whole 95% range of the average is below $0'
    return 'unclear', 'Unclear: the 95% range of the average includes $0'


def setup_card(code: str, label: str, trades: list) -> dict:
    card = bucket(code, label, trades)
    card['code'] = code
    card['ci'] = bootstrap_ci([trade_pnl(t) for t in trades])
    card['verdict'], card['verdict_text'] = verdict(card['n'], card['ci'])
    base = BASELINES.get(code)
    card['baseline'] = dict(base) if base else None
    return card


def _ordered_days(trades: list) -> list:
    """Closed trades grouped by trading date, each day in the order taken.

    Order: entry_time (unknown times last), then the record timestamp.
    Trades without a trading date cannot be placed in a day and are skipped.
    """
    days: dict = {}
    for t in trades:
        day = str(t.get('trade_date') or '')[:10]
        if day:
            days.setdefault(day, []).append(t)
    out = []
    for day in sorted(days):
        rows = days[day]
        rows.sort(key=lambda t: (
            _minutes(t.get('entry_time')) is None,
            _minutes(t.get('entry_time')) or 0,
            str(t.get('timestamp') or ''),
        ))
        out.append(rows)
    return out


def _behaviour(trades: list) -> dict:
    first, later, after_win, after_loss = [], [], [], []
    for rows in _ordered_days(trades):
        for i, t in enumerate(rows):
            (first if i == 0 else later).append(t)
            if i:
                prev = _result(rows[i - 1])
                if prev == 'WIN':
                    after_win.append(t)
                elif prev == 'LOSS':
                    after_loss.append(t)
    followed, broken = [], []
    by_flag: dict = {f: [] for f in RULE_BREAK_FLAGS}
    for t in trades:
        flags = _flags(t) & set(RULE_BREAK_FLAGS)
        if flags:
            broken.append(t)
            for f in flags:
                by_flag[f].append(t)
        elif isinstance(t.get('risk_checklist'), list) and t.get('risk_checklist'):
            followed.append(t)
    mistakes = [bucket(f, FLAG_LABELS[f], rows) for f, rows in by_flag.items() if rows]
    mistakes.sort(key=lambda b: -b['n'])
    return {
        'first_trade': bucket('first_trade', 'First trade of the day', first),
        'later_trades': bucket('later_trades', 'Later trades', later),
        'after_win': bucket('after_win', 'After a win', after_win),
        'after_loss': bucket('after_loss', 'After a loss', after_loss),
        'rules_followed': bucket('rules_followed', 'Rules followed', followed),
        'rules_broken': bucket('rules_broken', 'Rules broken', broken),
        'mistake_flags': mistakes,
    }


def _confluences(trades: list) -> list:
    pool = [(t, set(_tags(t))) for t in trades]
    pool = [(t, tags) for t, tags in pool if tags]
    out = []
    for code, label in CONFLUENCE_TAGS:
        with_rows = [t for t, tags in pool if code in tags]
        without_rows = [t for t, tags in pool if code not in tags]
        w = bucket('with', 'With ' + label, with_rows)
        wo = bucket('without', 'Without ' + label, without_rows)
        delta = None
        if w['n'] >= DELTA_MIN_N and wo['n'] >= DELTA_MIN_N:
            delta = round(w['avg'] - wo['avg'], 2)
        out.append({'tag': code, 'label': label, 'with': w, 'without': wo, 'delta_avg': delta})
    order = {code: i for i, code in enumerate(CONFLUENCE_CODES)}
    out.sort(key=lambda c: (-c['with']['n'], order[c['tag']]))
    return out


def _targets(trades: list) -> dict:
    groups: dict = {code: [] for code in TARGET_CODES}
    unknown = []
    for t in trades:
        code = str(t.get('target_reached') or '').strip().upper()
        (groups[code] if code in groups else unknown).append(t)
    known = len(trades) - len(unknown)
    out: dict = {'n': len(trades), 'known': known}
    for code, label in TARGETS:
        b = bucket(code, label, groups[code])
        b['share'] = round(b['n'] / known, 4) if known else None
        out[code] = b
    out['unknown'] = bucket('unknown', 'Not recorded', unknown)
    out['unknown']['share'] = None
    return out


def _protected_stop(trades: list) -> list:
    groups: dict = {code: [] for code in STOP_PROTECTION_CODES}
    unknown = []
    for t in trades:
        code = str(t.get('stop_protection') or '').strip().upper()
        (groups[code] if code in groups else unknown).append(t)
    out = [bucket(code, label, groups[code]) for code, label in STOP_PROTECTIONS]
    out.append(bucket('unknown', 'Not recorded', unknown))
    return out


# ── odds: "should I take this one?" (Pedro, 2026-12-10) ──
# A shrunk win-rate model per setup, read by the NOVA Companion indicator when a
# setup appears. Every number is pulled toward a wider average by ODDS_K pseudo
# trades, so a context seen 3 times barely moves the estimate:
#   setup rate     = (wins + K * overall) / (n + K)
#   context shift  = logit((wins_c + K * setup) / (n_c + K)) - logit(setup)
# The indicator adds the shifts for the current time slot, weekday, direction
# and sweep, then turns it back into a chance. Small samples stay labelled as rough.
ODDS_K = 10
import math as _math


def _logit(p: float) -> float:
    p = min(0.98, max(0.02, p))
    return _math.log(p / (1 - p))


def _is_win(t: dict) -> bool:
    return _result(t) == 'WIN'


def _shift(rows: list, base_p: float) -> dict:
    n = len(rows)
    w = sum(1 for t in rows if _is_win(t))
    p = (w + ODDS_K * base_p) / (n + ODDS_K)
    return {'n': n, 'wins': w, 'shift': round(_logit(p) - _logit(base_p), 4)}


def _odds(trades: list) -> dict:
    n_all = len(trades)
    if not n_all:
        return {'k': ODDS_K, 'overall': {'n': 0, 'win_rate': None}, 'setups': {}}
    p0 = sum(1 for t in trades if _is_win(t)) / n_all
    out = {'k': ODDS_K, 'overall': {'n': n_all, 'win_rate': round(p0, 4)}, 'setups': {}}
    for code in CORE_SETUPS:
        rows = [t for t in trades if str(t.get('setup_type') or '').strip().upper() == code]
        n = len(rows)
        wins = sum(1 for t in rows if _is_win(t))
        p = (wins + ODDS_K * p0) / (n + ODDS_K)
        win_pnls = [trade_pnl(t) for t in rows if _result(t) == 'WIN']
        loss_pnls = [-trade_pnl(t) for t in rows if _result(t) == 'LOSS']
        tagged = [t for t in rows if _tags(t)]
        out['setups'][code] = {
            'label': SETUP_LABELS.get(code, code), 'n': n, 'wins': wins,
            'p': round(p, 4), 'logit': round(_logit(p), 4),
            'avg': round(sum(trade_pnl(t) for t in rows) / n, 2) if n else None,
            'avg_win': round(sum(win_pnls) / len(win_pnls), 2) if win_pnls else None,
            'avg_loss': round(sum(loss_pnls) / len(loss_pnls), 2) if loss_pnls else None,
            'slot': [dict(key=key, **_shift([t for t in rows if time_bucket(t) == key], p)) for key, _l, _s, _e in TIME_BUCKETS],
            'day': [dict(key=d, **_shift([t for t in rows if _weekday(t) == d], p)) for d in WEEKDAYS[:5]],
            'dir': {d: _shift([t for t in rows if str(t.get('direction') or '').upper() == d], p) for d in ('LONG', 'SHORT')},
            'sweep': {
                'with': _shift([t for t in tagged if 'LIQUIDITY_SWEEP' in _tags(t)], p),
                'without': _shift([t for t in tagged if 'LIQUIDITY_SWEEP' not in _tags(t)], p),
            },
        }
    return out


def closed_trades(trades: list, book: str = 'LIVE') -> list:
    """Pedro's own closed trades of one book.

    Records written by the retired autonomous execution subsystem
    (journal_record_origin == 'legacy_system') are not his judgment and are
    left out, the same split GET /journal/data makes.
    """
    book = str(book or 'LIVE').upper()
    out = []
    for t in trades or []:
        if not isinstance(t, dict):
            continue
        if str(t.get('outcome', '')).upper() not in CLOSED_OUTCOMES:
            continue
        if _book(t) != book or journal_record_origin(t) != 'personal':
            continue
        out.append(t)
    return out


def compute_journal_stats(trades: list, book: str = 'LIVE', today=None) -> dict:
    book = str(book or 'LIVE').upper()
    if book not in BOOKS:
        raise ValueError('book must be LIVE, EVAL or PAPER')
    if today is None:
        as_of = datetime.now(timezone.utc).isoformat(timespec='seconds')
    elif isinstance(today, (date, datetime)):
        as_of = today.isoformat()
    else:
        as_of = str(today)
    rows = closed_trades(trades, book)

    by_setup: dict = {}
    untagged = []
    for t in rows:
        code = str(t.get('setup_type') or '').strip().upper()
        if code:
            by_setup.setdefault(code, []).append(t)
        else:
            untagged.append(t)
    setups = [setup_card(code, SETUP_LABELS.get(code, code), by_setup.get(code, [])) for code in CORE_SETUPS]
    others = sorted((c for c in by_setup if c not in CORE_SETUPS), key=lambda c: (-len(by_setup[c]), c))
    setups += [setup_card(code, SETUP_LABELS.get(code, code), by_setup[code]) for code in others]
    untagged_card = setup_card('UNTAGGED', 'No setup tagged', untagged)

    time_groups: dict = {}
    for t in rows:
        time_groups.setdefault(time_bucket(t), []).append(t)
    by_time = [bucket(key, label, time_groups.get(key, [])) for key, label, _s, _e in TIME_BUCKETS]
    by_time.append(bucket('other', 'Other hours', time_groups.get('other', [])))
    by_time.append(bucket('unknown', 'No time', time_groups.get('unknown', [])))

    day_groups: dict = {}
    for t in rows:
        day_groups.setdefault(_weekday(t), []).append(t)
    by_weekday = [bucket(d, d, day_groups.get(d, [])) for d in WEEKDAYS[:5]]
    by_weekday += [bucket(d, d, day_groups[d]) for d in WEEKDAYS[5:] if day_groups.get(d)]
    by_weekday.append(bucket('unknown', 'No date', day_groups.get('unknown', [])))

    news_rows = [t for t in rows if t.get('news_day') is True]
    quiet_rows = [t for t in rows if t.get('news_day') is False]
    unknown_news = [t for t in rows if not isinstance(t.get('news_day'), bool)]

    return {
        'status': 'ok',
        'book': book,
        'as_of': as_of,
        'n_closed': len(rows),
        'overall': bucket('all', 'All trades', rows),
        'setups': setups,
        'untagged': untagged_card,
        'by_time': by_time,
        'by_weekday': by_weekday,
        'news': {
            'news_day': bucket('news_day', 'News day', news_rows),
            'quiet_day': bucket('quiet_day', 'Quiet day', quiet_rows),
            'unknown': bucket('unknown', 'Not known', unknown_news),
        },
        'behaviour': _behaviour(rows),
        'confluences': _confluences(rows),
        'targets': _targets(rows),
        'protected_stop': _protected_stop(rows),
        'odds': _odds(rows),
        'min_n': MIN_N,
    }


# ── write-side helpers used by main.py (/journal/add, /journal/trade/update) ──

def tag_fields(body: dict) -> dict:
    """Validated Stats-tab tags present in a request body.

    confluence_tags: vocabulary codes only (unknown codes dropped, de-duplicated).
    target_reached / stop_protection: one code; '' or null clears it; an unknown
    code raises ValueError (the route turns it into a 400). Keys absent from the
    body are not returned, so an edit that does not mention them keeps them.
    """
    out: dict = {}
    if not isinstance(body, dict):
        return out
    if 'confluence_tags' in body:
        out['confluence_tags'] = clean_confluence_tags(body.get('confluence_tags'))
    for key, allowed in (('target_reached', TARGET_CODES), ('stop_protection', STOP_PROTECTION_CODES)):
        if key in body:
            try:
                out[key] = clean_choice(body.get(key), allowed)
            except ValueError:
                raise ValueError(f'{key} must be one of {", ".join(allowed)}')
    return out


QUIET_DAY_LOOKBACK_DAYS = 14


def news_day_for(trade_date, get_payload, today=None):
    """True / False / None for "was there high-impact news on this trading date?".

    get_payload is market_calendar.get_calendar_payload, which only reads the
    cached DATA_DIR/market_calendar.json (no network). Answers:
      True  -- a high-importance calendar item falls on the trade date;
      False -- no such item, the cache has a working BLS source (the release
               schedule that carries CPI / jobs / PPI) and the date is within the
               last QUIET_DAY_LOOKBACK_DAYS days, so the cache can vouch for it;
      None  -- anything else: the calendar cannot answer, so the field stays absent.
    Never raises.
    """
    try:
        from datetime import timedelta
        from core.config import NY_TZ
        day = date.fromisoformat(str(trade_date or '')[:10])
        noon = datetime(day.year, day.month, day.day, 12, 0, tzinfo=NY_TZ)
        payload = get_payload(days=1, now=noon)
        if not isinstance(payload, dict) or payload.get('status') != 'ok':
            return None
        for item in payload.get('items') or []:
            if not isinstance(item, dict) or item.get('importance') != 'high':
                continue
            try:
                when = datetime.fromisoformat(str(item.get('time_et')).replace('Z', '+00:00'))
            except ValueError:
                continue
            when = when.replace(tzinfo=NY_TZ) if when.tzinfo is None else when.astimezone(NY_TZ)
            if when.date() == day:
                return True
        sources = payload.get('sources') or []
        bls_ok = any(isinstance(s, dict) and s.get('name') == 'BLS' and s.get('status') == 'ok' for s in sources)
        if isinstance(today, datetime):
            today = today.date()
        now_day = today if isinstance(today, date) else datetime.now(NY_TZ).date()
        if bls_ok and now_day - timedelta(days=QUIET_DAY_LOOKBACK_DAYS) <= day <= now_day:
            return False
        return None
    except Exception:
        return None
