"""Facts for auto-logged trades: stop/target orders and the 10 AM read (Pedro, 2026-12-11)."""
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from services.trade_context import bracket, tags_from, ten_am_facts

NY = ZoneInfo('America/New_York')


def ms(h, m, s=0):
    return int(datetime(2026, 12, 11, h, m, s, tzinfo=NY).timestamp() * 1000)


def test_bracket_picks_the_first_protective_stop_and_target():
    orders = [
        {'symbol': 'CME_MINI:MNQZ2026', 'side': -1, 'type': 3, 'stop_price': 26175.75, 'placed': ms(10, 30, 5)},
        {'symbol': 'CME_MINI:MNQZ2026', 'side': -1, 'type': 1, 'limit_price': 26400.25, 'placed': ms(10, 30, 5)},
        {'symbol': 'CME_MINI:MNQZ2026', 'side': -1, 'type': 3, 'stop_price': 26100.0, 'placed': ms(9, 0)},    # older trade
        {'symbol': 'CME_MINI:MNQZ2026', 'side': 1, 'type': 3, 'stop_price': 26300.0, 'placed': ms(10, 31)},   # wrong side
        {'symbol': 'CME_MINI:MESZ2026', 'side': -1, 'type': 3, 'stop_price': 26200.0, 'placed': ms(10, 30, 1)},  # other contract
    ]
    out = bracket(orders, 'LONG', 26239.5, ms(10, 30), ms(11, 10), 'MNQ')
    assert out == {'stop': 26175.75, 'target': 26400.25}
    # a stop dragged to break-even is not a risk
    be = [{'symbol': 'MNQZ26', 'side': -1, 'type': 3, 'stop_price': 26239.5, 'placed': ms(10, 30, 5)}]
    assert bracket(be, 'LONG', 26239.5, ms(10, 30), ms(11, 10), 'MNQ')['stop'] is None
    assert bracket([], 'SHORT', 1.0, 0, 1, 'MNQ') == {'stop': None, 'target': None}


def _bars(path):
    """path: list of (h, m, price) way-points; 1m bars walk linearly between them."""
    out, prev_day = [], datetime(2026, 12, 10, 9, 30, tzinfo=NY)
    for k in range(390):   # previous session: flat 26000-26100
        t = prev_day + timedelta(minutes=k)
        out.append((t, 26050.0, 26100.0, 26000.0, 26050.0))
    for k in range(60):    # overnight bars, range 26010-26090
        t = datetime(2026, 12, 11, 2, 0, tzinfo=NY) + timedelta(minutes=k)
        out.append((t, 26050.0, 26090.0, 26010.0, 26050.0))
    for (h1, m1, p1), (h2, m2, p2) in zip(path, path[1:]):
        a, b = h1 * 60 + m1, h2 * 60 + m2
        for k in range(a, b):
            x = p1 + (p2 - p1) * (k - a) / (b - a)
            y = p1 + (p2 - p1) * (k + 1 - a) / (b - a)
            t = datetime(2026, 12, 11, k // 60, k % 60, tzinfo=NY)
            out.append((t, x, max(x, y) + 0.5, min(x, y) - 0.5, y))
    return out


def test_ten_am_reversal_with_sweep_reclaim_and_no_retest():
    # 9:30 range 26040-26060, then from 10:00 (26050) down to 26020 (below the 9:30 low and the
    # overnight low 26010? no: 26020 > 26010) -> sweep of the 9:30 range low, then straight back up.
    bars = _bars([(9, 30, 26050), (9, 45, 26060), (9, 59, 26040), (10, 0, 26050), (10, 15, 26020),
                  (10, 30, 26070), (10, 45, 26090)])
    f = ten_am_facts(bars, 'LONG', datetime(2026, 12, 11, 10, 40, tzinfo=NY), stop=26018.0)
    assert f['open_10'] == 26050 and f['run'] == 'down' and f['trade_vs_run'] == 'reversal'
    assert f['sweep'] == '9:30 range low' and f['pattern'] is True
    assert f['reclaim_at'] is not None and f['retest'] is False
    assert f['stop_at'] == 'beyond the run'
    tags = tags_from(f)
    assert tags['setup_type'] == 'POWELL_10AM' and set(tags['confluence_tags']) == {'KEY_OPEN', 'LIQUIDITY_SWEEP'}
    assert tags['stop_protection'] == 'SWEEP_POINT'


def test_short_is_the_mirror_and_outside_the_window_is_none():
    bars = _bars([(9, 30, 26050), (9, 45, 26040), (9, 59, 26060), (10, 0, 26050), (10, 15, 26080),
                  (10, 30, 26030), (10, 45, 26010)])
    f = ten_am_facts(bars, 'SHORT', datetime(2026, 12, 11, 10, 40, tzinfo=NY), stop=26085.0)
    assert f['run'] == 'up' and f['trade_vs_run'] == 'reversal' and f['sweep'] == '9:30 range high'
    assert f['pattern'] is True and f['stop_at'] == 'beyond the run'
    assert ten_am_facts(bars, 'SHORT', datetime(2026, 12, 11, 9, 50, tzinfo=NY)) is None
    assert ten_am_facts(bars, 'SHORT', datetime(2026, 12, 11, 12, 5, tzinfo=NY)) is None


def test_continuation_trade_is_not_tagged_a_reversal():
    bars = _bars([(9, 30, 26050), (9, 59, 26050), (10, 0, 26050), (10, 20, 26080), (10, 40, 26100)])
    f = ten_am_facts(bars, 'LONG', datetime(2026, 12, 11, 10, 35, tzinfo=NY))
    assert f['run'] == 'up' and f['trade_vs_run'] == 'with the run' and f['pattern'] is False
    assert tags_from(f).get('setup_type') is None
    # facts only use bars that ended before the entry
    early = ten_am_facts(bars, 'LONG', datetime(2026, 12, 11, 10, 2, tzinfo=NY))
    assert early['run'] is None and early['pattern'] is False
