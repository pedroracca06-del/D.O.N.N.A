"""Packet Q market-calendar parsers use saved fixtures and never the network."""
from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo


FIXTURES = Path(__file__).parent / 'fixtures' / 'market_calendar'
NY = ZoneInfo('America/New_York')


def _text(name: str) -> str:
    return (FIXTURES / name).read_text(encoding='utf-8')


def _json(name: str):
    return json.loads(_text(name))


def test_fed_parser_fixture():
    from market_calendar.parsers import parse_fed_rss
    items = parse_fed_rss(_text('fed.xml'))
    assert items[0]['source'] == 'Fed'
    assert items[0]['kind'] == 'fed'
    assert items[0]['url'].startswith('https://www.federalreserve.gov/')


def test_bls_parser_fixture():
    from market_calendar.parsers import parse_bls_ics
    items = parse_bls_ics(_text('bls.ics'))
    assert items[0]['title'] == 'Employment Situation'
    assert items[0]['importance'] == 'high'
    assert items[0]['time_et'].startswith('2026-12-04T08:30')


def test_treasury_parser_fixture():
    from market_calendar.parsers import parse_treasury
    items = parse_treasury(_json('treasury.json'))
    assert items[0]['kind'] == 'treasury'
    assert '10-Year' in items[0]['title']


def test_sec_parser_fixture_filters_forms_and_recent_window():
    from market_calendar.parsers import parse_sec_submissions
    now = datetime(2026, 12, 3, 12, tzinfo=NY)
    items = parse_sec_submissions(_json('sec.json'), ticker='NVDA', now=now)
    assert [(i['ticker'], i['title'].split()[0]) for i in items] == [('NVDA', '8-K')]


def test_finnhub_earnings_parser_fixture_marks_indexes():
    from market_calendar.parsers import parse_earnings
    items = parse_earnings(_json('earnings.json'), sp500_symbols={'NVDA'})
    assert items[0]['ticker'] == 'NVDA'
    assert '[NQ]' in items[0]['title'] and '[S&P 500]' in items[0]['title']
    assert 'EPS est.' in items[0]['title'] and 'Revenue est.' in items[0]['title']


def test_finnhub_ipo_and_dividend_parser_fixtures():
    from market_calendar.parsers import parse_dividends, parse_ipos
    assert parse_ipos(_json('ipos.json'))[0]['kind'] == 'ipo'
    assert parse_dividends(_json('dividends.json'), ticker='AAPL')[0]['kind'] == 'dividend'


def test_source_failure_preserves_last_ok_and_reports_unavailable(tmp_path):
    from market_calendar.service import CalendarStore
    path = tmp_path / 'market_calendar.json'
    store = CalendarStore(path)
    store.record_success('Fed', [{'id': 'fed:1'}], now=datetime(2026, 12, 3, 8, tzinfo=NY))
    store.record_failure('Fed', now=datetime(2026, 12, 3, 8, 30, tzinfo=NY))
    source = store.payload(days=7, now=datetime(2026, 12, 3, 9, tzinfo=NY))['sources'][0]
    assert source == {'name': 'Fed', 'status': 'unavailable', 'last_ok': '2026-12-03T08:00:00-05:00'}


def test_missing_contact_marks_bls_and_sec_not_configured(tmp_path):
    from market_calendar.service import CalendarStore
    store = CalendarStore(tmp_path / 'market_calendar.json')
    store.record_not_configured('BLS')
    store.record_not_configured('SEC')
    statuses = {x['name']: x['status'] for x in store.payload(days=7, now=datetime(2026, 12, 3, 9, tzinfo=NY))['sources']}
    assert statuses['BLS'] == 'not_configured'
    assert statuses['SEC'] == 'not_configured'


def test_fed_parser_accepts_the_live_feed_byte_order_mark():
    from market_calendar.parsers import parse_fed_rss
    raw = _text('fed.xml')
    assert parse_fed_rss('\ufeff' + raw)
    assert parse_fed_rss(b'\xef\xbb\xbf' + raw.encode('utf-8'))


def test_assistant_context_keeps_high_items_sorted_and_reports_distinct_sources(monkeypatch):
    from market_calendar import service
    payload = {'items': [
        {'time_et': '2026-12-05T10:00:00-05:00', 'title': 'FOMC minutes', 'importance': 'high', 'source': 'Fed'},
        {'time_et': '2026-12-04T07:00:00-05:00', 'title': 'Minor release', 'importance': 'medium', 'source': 'BLS'},
        {'time_et': '2026-12-04T08:30:00-05:00', 'title': 'Employment Situation', 'importance': 'high', 'source': 'BLS'},
        {'time_et': '2026-12-04T09:00:00-05:00', 'title': 'CPI', 'importance': 'HIGH', 'source': 'BLS'},
    ]}
    monkeypatch.setattr(service, 'get_calendar_payload', lambda **_: payload)

    line, sources = service.assistant_context(now=datetime(2026, 12, 3, 9, tzinfo=NY))

    assert line == ('Upcoming high-impact events (ET, next 7 days): '
                    'Dec 4 08:30 Employment Situation; Dec 5 10:00 FOMC minutes')
    assert sources == ['BLS', 'Fed']


def test_assistant_context_omits_midnight_for_date_only_items(monkeypatch):
    from market_calendar import service
    monkeypatch.setattr(service, 'get_calendar_payload', lambda **_: {'items': [
        {'time_et': '2026-12-04T00:00:00-05:00', 'title': 'NVDA earnings', 'importance': 'high', 'source': 'Finnhub'},
        {'time_et': '2026-12-04T08:30:00-05:00', 'title': 'Employment Situation', 'importance': 'high', 'source': 'BLS'},
    ]})

    line, _ = service.assistant_context()

    assert 'Dec 4 NVDA earnings' in line
    assert 'Dec 4 00:00' not in line
    assert 'Dec 4 08:30 Employment Situation' in line


def test_assistant_context_limits_items_and_line_length(monkeypatch):
    from market_calendar import service
    items = [
        {'time_et': f'2026-12-04T{i:02d}:00:00-05:00', 'title': f'Event {i:02d}',
         'importance': 'high', 'source': 'BLS'}
        for i in range(10)
    ]
    monkeypatch.setattr(service, 'get_calendar_payload', lambda **_: {'items': items})
    line, _ = service.assistant_context()
    assert 'Event 07' in line
    assert 'Event 08' not in line

    for item in items:
        item['title'] += ' ' + ('x' * 200)
    line, _ = service.assistant_context()
    assert len(line) <= 700


def test_assistant_context_returns_empty_for_no_high_items_or_errors(monkeypatch):
    from market_calendar import service
    monkeypatch.setattr(service, 'get_calendar_payload', lambda **_: {'items': [
        {'time_et': '2026-12-04T08:30:00-05:00', 'title': 'Minor release', 'importance': 'medium', 'source': 'BLS'},
    ]})
    assert service.assistant_context() == ('', [])

    def fail(**_):
        raise OSError('cache unavailable')

    monkeypatch.setattr(service, 'get_calendar_payload', fail)
    assert service.assistant_context() == ('', [])


def test_assistant_context_reads_cache_without_network(monkeypatch):
    from market_calendar import service

    monkeypatch.setattr(service.CalendarStore, '_read', lambda _self: {
        'items_by_source': {'BLS': [{
            'time_et': '2026-12-04T08:30:00-05:00', 'title': 'Employment Situation',
            'importance': 'high', 'source': 'BLS', 'kind': 'bls',
        }]},
        'sources': {'BLS': {'status': 'ok', 'last_ok': '2026-12-03T08:00:00-05:00'}},
        'http_cache': {},
    })

    def reject_network(*_args, **_kwargs):
        raise AssertionError('network must not be touched')

    monkeypatch.setattr(service.requests, 'get', reject_network)
    line, sources = service.assistant_context(now=datetime(2026, 12, 3, 9, tzinfo=NY))
    assert 'Employment Situation' in line
    assert sources == ['BLS']
