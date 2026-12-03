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
