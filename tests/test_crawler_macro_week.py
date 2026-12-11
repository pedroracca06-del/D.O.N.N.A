"""The official-calendar crawler feeds Macro week (Pedro, 2026-12-11)."""
from datetime import datetime

import market_calendar.service as svc
from core.config import NY_TZ

ITEMS = [
    {'kind': 'fed', 'source': 'Fed', 'importance': 'high', 'title': 'FOMC statement', 'time_et': '2026-12-09T14:00:00-05:00', 'url': 'u1'},
    {'kind': 'fed', 'source': 'Fed', 'importance': 'medium', 'title': 'Speech by Governor Waller', 'time_et': '2026-12-11T14:00:00-05:00', 'url': 'u2'},
    {'kind': 'bls', 'source': 'BLS', 'importance': 'high', 'title': 'Producer Price Index', 'time_et': '2026-12-15T08:30:00-05:00', 'url': 'u3'},
    {'kind': 'bls', 'source': 'BLS', 'importance': 'medium', 'title': 'Census of Fatal Occupational Injuries', 'time_et': '2026-12-16T10:00:00-05:00'},
    {'kind': 'treasury', 'source': 'Treasury', 'importance': 'medium', 'title': '13-Week Bill auction', 'time_et': '2026-12-14T00:00:00-05:00'},
    {'kind': 'treasury', 'source': 'Treasury', 'importance': 'medium', 'title': '10-Year Note auction', 'time_et': '2026-12-14T00:00:00-05:00'},
    {'kind': 'earnings', 'source': 'Finnhub', 'importance': 'high', 'title': 'ORCL earnings (after close) EPS est. 1.93 Revenue est. $21.75B', 'time_et': '2026-12-14T00:00:00-05:00'},
    {'kind': 'earnings', 'source': 'Finnhub', 'importance': 'medium', 'title': 'BEGI earnings (time unknown)', 'time_et': '2026-12-11T00:00:00-05:00'},
    {'kind': 'sec', 'source': 'SEC', 'importance': 'high', 'title': '10-Q filing', 'time_et': '2026-12-09T00:00:00-05:00'},
]


def test_only_what_moves_nq_joins_macro_week(monkeypatch):
    monkeypatch.setattr(svc, 'get_calendar_payload', lambda **k: {'items': ITEMS})
    ff = [{'date': '2026-12-15', 'time_et': '08:30', 'title': 'PPI m/m', 'currency': 'USD'}]
    rows = svc.macro_week_events(ff, now=datetime(2026, 12, 11, 11, 0, tzinfo=NY_TZ))
    titles = [r['title'] for r in rows]
    # Fed items in, PPI skipped because Forex Factory already lists it at 08:30, low-value BLS, bills,
    # small-cap earnings and SEC filings stay out
    assert titles == ['FOMC statement', 'Speech by Governor Waller', '10-Year Note auction', 'ORCL earnings (after close)']
    by = {r['title']: r for r in rows}
    assert by['FOMC statement']['currency'] == 'FED' and by['FOMC statement']['time_et'] == '14:00'
    assert by['ORCL earnings (after close)']['time_et'] == '16:05' and by['ORCL earnings (after close)']['currency'] == 'EARN'
    assert by['10-Year Note auction']['currency'] == 'UST' and by['10-Year Note auction']['date'] == '2026-12-14'


def test_a_broken_cache_never_breaks_the_calendar(monkeypatch):
    def boom(**k):
        raise RuntimeError('no cache')
    monkeypatch.setattr(svc, 'get_calendar_payload', boom)
    assert svc.macro_week_events([]) == []


def test_dashboard_calendar_includes_crawler_events(monkeypatch):
    import engines.engines as eng
    monkeypatch.setattr(eng, 'cache_get', lambda k: None)
    monkeypatch.setattr(eng, 'cache_set', lambda *a, **k: None)
    monkeypatch.setattr(eng, 'load_macro_events', lambda: {'source': 'ForexFactory', 'events': [
        {'date': '2026-12-15', 'time_et': '08:30', 'title': 'PPI m/m', 'currency': 'USD', 'importance': 'high'}]})
    monkeypatch.setattr(svc, 'get_calendar_payload', lambda **k: {'items': ITEMS})
    cal = eng.get_live_calendar()
    assert cal['source'] == 'ForexFactory + official calendar'
    assert any(e.get('currency') == 'FED' for e in cal['events']) and any(e.get('currency') == 'EARN' for e in cal['events'])


def test_not_modified_counts_as_a_fresh_check(tmp_path):
    store = svc.CalendarStore(tmp_path / 'cal.json')
    t0 = datetime(2026, 12, 3, 12, 0, tzinfo=NY_TZ)
    t1 = datetime(2026, 12, 11, 11, 0, tzinfo=NY_TZ)
    store.record_success('BLS', [{'kind': 'bls', 'title': 'CPI'}], now=t0)
    store.record_unchanged('BLS', now=t1)
    data = store._read()
    assert data['sources']['BLS']['last_ok'].startswith('2026-12-11') and data['items_by_source']['BLS'][0]['title'] == 'CPI'
