"""Fetch, cache, schedule, and API payload assembly for official calendars."""
from __future__ import annotations

import asyncio
import json
import os
import time
from datetime import datetime, timedelta
from pathlib import Path

import requests

from core.config import DATA_DIR, NY_TZ

from .parsers import (NQ_HEAVYWEIGHTS, parse_bls_ics, parse_dividends, parse_earnings,
                      parse_fed_rss, parse_ipos, parse_sec_submissions, parse_treasury)

CACHE_FILE = DATA_DIR / 'market_calendar.json'
CONTACT = (os.getenv('NOVA_CRAWLER_CONTACT') or '').strip()
FINNHUB_KEY = (os.getenv('FINNHUB_API_KEY') or '').strip()
SOURCE_NAMES = ('Fed', 'BLS', 'Treasury', 'SEC', 'Earnings', 'IPOs', 'Dividends')
CIKS = {
    'AAPL': '0000320193', 'MSFT': '0000789019', 'NVDA': '0001045810', 'AMZN': '0001018724',
    'GOOGL': '0001652044', 'META': '0001326801', 'AVGO': '0001730168', 'TSLA': '0001318605',
    'COST': '0000909832', 'NFLX': '0001065280', 'AMD': '0000002488', 'PLTR': '0001321655',
}
FED_FEEDS = (
    'https://www.federalreserve.gov/feeds/press_monetary.xml',
    'https://www.federalreserve.gov/feeds/speeches.xml',
)
TREASURY_URL = 'https://api.fiscaldata.treasury.gov/services/api/fiscal_service/v1/accounting/od/upcoming_auctions_v2'
BLS_URL = 'https://www.bls.gov/schedule/news_release/bls.ics'


class CalendarStore:
    def __init__(self, path: Path = CACHE_FILE):
        self.path = path

    def _read(self) -> dict:
        if not self.path.exists():
            return {'items_by_source': {}, 'sources': {}, 'http_cache': {}}
        try:
            data = json.loads(self.path.read_text(encoding='utf-8'))
            return data if isinstance(data, dict) else {'items_by_source': {}, 'sources': {}, 'http_cache': {}}
        except (OSError, ValueError):
            return {'items_by_source': {}, 'sources': {}, 'http_cache': {}}

    def _write(self, data: dict) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix('.tmp')
        tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding='utf-8')
        os.replace(tmp, self.path)

    def record_success(self, name: str, items: list[dict], *, now: datetime, headers: dict | None = None) -> None:
        data = self._read()
        data.setdefault('items_by_source', {})[name] = items
        data.setdefault('sources', {})[name] = {'status': 'ok', 'last_ok': now.astimezone(NY_TZ).isoformat()}
        if headers:
            data.setdefault('http_cache', {})[name] = {k: v for k, v in headers.items() if k in ('ETag', 'Last-Modified') and v}
        self._write(data)

    def record_unchanged(self, name: str, *, now: datetime) -> None:
        """The source answered 304 Not Modified: the cached items are still current, so the check counts."""
        data = self._read()
        data.setdefault('sources', {})[name] = {'status': 'ok', 'last_ok': now.astimezone(NY_TZ).isoformat()}
        self._write(data)

    def record_failure(self, name: str, *, now: datetime) -> None:
        data = self._read()
        previous = data.setdefault('sources', {}).get(name, {})
        data['sources'][name] = {'status': 'unavailable', 'last_ok': previous.get('last_ok')}
        self._write(data)

    def record_not_configured(self, name: str) -> None:
        data = self._read()
        previous = data.setdefault('sources', {}).get(name, {})
        data['sources'][name] = {'status': 'not_configured', 'last_ok': previous.get('last_ok')}
        self._write(data)

    def record_via_scanner(self, name: str) -> None:
        data = self._read()
        previous = data.setdefault('sources', {}).get(name, {})
        data['sources'][name] = {'status': 'via_scanner', 'last_ok': previous.get('last_ok')}
        data.setdefault('items_by_source', {})[name] = []
        self._write(data)

    def http_headers(self, name: str) -> dict:
        cached = self._read().get('http_cache', {}).get(name, {})
        headers = {'User-Agent': f'NOVA market calendar ({CONTACT or "contact not configured"})'}
        if cached.get('ETag'):
            headers['If-None-Match'] = cached['ETag']
        if cached.get('Last-Modified'):
            headers['If-Modified-Since'] = cached['Last-Modified']
        return headers

    def payload(self, *, days: int, now: datetime) -> dict:
        data = self._read()
        start = now.astimezone(NY_TZ) - timedelta(days=1)
        recent_start = now.astimezone(NY_TZ) - timedelta(days=3)
        end = now.astimezone(NY_TZ) + timedelta(days=max(1, min(int(days), 30)))
        items = []
        for group in data.get('items_by_source', {}).values():
            for item in group if isinstance(group, list) else []:
                try:
                    when = datetime.fromisoformat(str(item.get('time_et')).replace('Z', '+00:00')).astimezone(NY_TZ)
                except (TypeError, ValueError):
                    continue
                # Fed releases/speeches and SEC filings are things that already happened:
                # keep the last 3 days of those; scheduled items keep the 1-day lookback.
                lookback = recent_start if item.get('kind') in ('fed', 'sec') else start
                if lookback <= when <= end:
                    items.append(item)
        items.sort(key=lambda x: (x.get('time_et', ''), x.get('title', '')))
        sources = []
        state = data.get('sources', {})
        for name in SOURCE_NAMES:
            source = state.get(name, {'status': 'not_configured' if name in ('BLS', 'SEC') and not CONTACT else 'unavailable', 'last_ok': None})
            sources.append({'name': name, 'status': source.get('status', 'unavailable'), 'last_ok': source.get('last_ok')})
        return {'status': 'ok' if any(x['status'] == 'ok' for x in sources) else 'none', 'items': items, 'sources': sources}


def _request(url: str, *, headers: dict, params: dict | None = None) -> requests.Response:
    last = None
    for attempt in range(2):
        try:
            response = requests.get(url, headers=headers, params=params, timeout=15)
            if response.status_code == 304:
                return response
            response.raise_for_status()
            return response
        except requests.RequestException as exc:
            last = exc
            if attempt == 0:
                time.sleep(0.25)
    raise last or RuntimeError('request failed')


def fetch_fed(store: CalendarStore, now: datetime) -> None:
    items, response_headers = [], {}
    for url in FED_FEEDS:
        response = _request(url, headers=store.http_headers('Fed'))
        if response.status_code != 304:
            items.extend(parse_fed_rss(response.content))
            response_headers.update(response.headers)
    if items:
        store.record_success('Fed', items, now=now, headers=response_headers)


def fetch_bls(store: CalendarStore, now: datetime) -> None:
    if not CONTACT:
        store.record_not_configured('BLS')
        return
    response = _request(BLS_URL, headers=store.http_headers('BLS'))
    if response.status_code != 304:
        store.record_success('BLS', parse_bls_ics(response.text), now=now, headers=response.headers)
    else:
        store.record_unchanged('BLS', now=now)


def fetch_treasury(store: CalendarStore, now: datetime) -> None:
    response = _request(TREASURY_URL, headers=store.http_headers('Treasury'), params={'page[size]': 100})
    if response.status_code != 304:
        store.record_success('Treasury', parse_treasury(response.json()), now=now, headers=response.headers)
    else:
        store.record_unchanged('Treasury', now=now)


def fetch_sec(store: CalendarStore, now: datetime) -> None:
    if not CONTACT:
        store.record_not_configured('SEC')
        return
    items = []
    headers = {'User-Agent': f'NOVA {CONTACT}', 'Accept-Encoding': 'gzip, deflate'}
    for ticker, cik in CIKS.items():
        response = _request(f'https://data.sec.gov/submissions/CIK{cik}.json', headers=headers)
        data = response.json()
        data.setdefault('cik', cik)
        items.extend(parse_sec_submissions(data, ticker=ticker, now=now))
        time.sleep(0.11)  # SEC fair access: remain below 10 requests/second.
    store.record_success('SEC', items, now=now)


def fetch_finnhub(store: CalendarStore, now: datetime) -> None:
    if not FINNHUB_KEY:
        for name in ('Earnings', 'IPOs', 'Dividends'):
            store.record_not_configured(name)
        return
    headers = {'User-Agent': 'NOVA market calendar'}
    start = now.astimezone(NY_TZ).date()
    earnings_end, ipo_end = start + timedelta(days=7), start + timedelta(days=14)
    earnings = _request('https://finnhub.io/api/v1/calendar/earnings', headers=headers,
                        params={'from': start.isoformat(), 'to': earnings_end.isoformat(), 'token': FINNHUB_KEY})
    sp500 = set()
    try:
        constituents = _request('https://finnhub.io/api/v1/index/constituents', headers=headers,
                                params={'symbol': '^GSPC', 'token': FINNHUB_KEY}).json()
        sp500 = {str(x).upper() for x in constituents.get('constituents', [])}
    except Exception:
        pass
    store.record_success('Earnings', parse_earnings(earnings.json(), sp500_symbols=sp500), now=now)
    ipos = _request('https://finnhub.io/api/v1/calendar/ipo', headers=headers,
                    params={'from': start.isoformat(), 'to': ipo_end.isoformat(), 'token': FINNHUB_KEY})
    store.record_success('IPOs', parse_ipos(ipos.json()), now=now)
    try:
        # Dividend history is plan-gated. One heavyweight probe establishes
        # availability without scraping or multiplying paid calls.
        dividends = []
        for ticker in CIKS:
            dividend = _request('https://finnhub.io/api/v1/stock/dividend2', headers=headers,
                                params={'symbol': ticker, 'from': start.isoformat(), 'to': ipo_end.isoformat(), 'token': FINNHUB_KEY})
            dividends.extend(parse_dividends(dividend.json(), ticker=ticker))
            time.sleep(1.1)  # stay well inside Finnhub's free per-minute limit
        store.record_success('Dividends', dividends, now=now)
    except requests.HTTPError as exc:
        if exc.response is not None and exc.response.status_code in (402, 403):
            store.record_via_scanner('Dividends')
        else:
            raise


def refresh_calendar(*, now: datetime | None = None, store: CalendarStore | None = None) -> dict:
    now = (now or datetime.now(NY_TZ)).astimezone(NY_TZ)
    store = store or CalendarStore()
    for name, fetcher in (('Fed', fetch_fed), ('BLS', fetch_bls), ('Treasury', fetch_treasury), ('SEC', fetch_sec)):
        try:
            fetcher(store, now)
        except Exception:
            store.record_failure(name, now=now)
    try:
        fetch_finnhub(store, now)
    except Exception:
        for name in ('Earnings', 'IPOs', 'Dividends'):
            store.record_failure(name, now=now)
    return store.payload(days=14, now=now)


def get_calendar_payload(*, days: int = 7, now: datetime | None = None) -> dict:
    return CalendarStore().payload(days=days, now=(now or datetime.now(NY_TZ)).astimezone(NY_TZ))


def assistant_context(now: datetime | None = None) -> tuple[str, list[str]]:
    """Format cached high-impact events for read-only assistant context."""
    try:
        items = []
        for item in get_calendar_payload(days=7, now=now).get('items', []):
            if item.get('importance') != 'high':
                continue
            when = datetime.fromisoformat(str(item['time_et']).replace('Z', '+00:00'))
            when = when.replace(tzinfo=NY_TZ) if when.tzinfo is None else when.astimezone(NY_TZ)
            items.append((when, str(item['title']).strip(), str(item['source']).strip()))
        if not items:
            return '', []
        items.sort(key=lambda value: (value[0], value[1]))
        selected = items[:8]
        formatted = []
        for when, title, _source in selected:
            date_text = f'{when:%b} {when.day}'
            time_text = '' if (when.hour, when.minute, when.second, when.microsecond) == (0, 0, 0, 0) else f' {when:%H:%M}'
            formatted.append(f'{date_text}{time_text} {title}')
        prefix = 'Upcoming high-impact events (ET, next 7 days): '
        line = (prefix + '; '.join(formatted))[:700].rstrip()
        return line, sorted({source for _when, _title, source in selected})
    except Exception:
        return '', []


def _refresh_seconds(now: datetime) -> int:
    minute = now.hour * 60 + now.minute
    if now.weekday() < 5 and 6 * 60 <= minute <= 20 * 60:
        return 30 * 60
    return 6 * 60 * 60


async def calendar_loop() -> None:
    while True:
        now = datetime.now(NY_TZ)
        try:
            await asyncio.to_thread(refresh_calendar, now=now)
        except Exception as exc:
            print(f'[market_calendar] refresh failed: {type(exc).__name__}')
        await asyncio.sleep(_refresh_seconds(now))


# ── the crawler feeds Macro week (Pedro, 2026-12-11) ──
# Official items join the Forex Factory events in /dashboard-data calendar.events, so Macro week,
# the News field, the morning view and NOVA's own context all see them. Only what moves NQ goes in:
# every Fed item, high-impact BLS releases, 10/20/30-year Treasury auctions and the earnings of the
# NQ heavyweights. An item Forex Factory already lists at the same date and time is skipped.
_LONG_AUCTION = ('10-Year', '20-Year', '30-Year')
_LABEL = {'fed': 'FED', 'bls': 'BLS', 'treasury': 'UST', 'earnings': 'EARN'}


def _macro_item(item: dict) -> dict | None:
    kind = str(item.get('kind') or '')
    importance = str(item.get('importance') or '').lower()
    title = ' '.join(str(item.get('title') or '').split())
    if not title or kind not in _LABEL:
        return None
    if kind == 'bls' and importance != 'high':
        return None
    if kind == 'earnings' and importance != 'high':
        return None
    if kind == 'treasury' and not any(term in title for term in _LONG_AUCTION):
        return None
    try:
        when = datetime.fromisoformat(str(item.get('time_et')).replace('Z', '+00:00')).astimezone(NY_TZ)
    except (TypeError, ValueError):
        return None
    clock = '' if (when.hour, when.minute) == (0, 0) else f'{when:%H:%M}'
    if kind == 'earnings':
        title = title.split(' EPS est.')[0]
        if 'after close' in title:
            clock = '16:05'
        elif 'before open' in title or 'before market' in title:
            clock = '08:00'
    if kind == 'treasury' and not clock:
        clock = '13:00'
    if len(title) > 90:
        title = title[:87].rstrip() + '...'
    return {
        'title': title, 'event_type': 'earnings' if kind == 'earnings' else 'macro', 'category': kind,
        'time_et': clock, 'display_time': clock or 'All day', 'importance': 'high' if importance == 'high' else 'medium',
        'actual': '', 'forecast': '', 'previous': '', 'note': str(item.get('source') or ''),
        'date': when.date().isoformat(), 'currency': _LABEL[kind], 'source': 'crawler:' + str(item.get('source') or kind),
        'url': str(item.get('url') or ''), 'speaker_alert': False, 'speaker_kind': '', 'speaker_name': '',
    }


def macro_week_events(existing: list, *, now: datetime | None = None) -> list:
    """Crawler items for Macro week, minus anything already in `existing` (Forex Factory) at the same slot."""
    try:
        payload = get_calendar_payload(days=7, now=now)
    except Exception:
        return []
    taken = {(str(e.get('date') or ''), str(e.get('time_et') or '')) for e in existing or [] if isinstance(e, dict)}
    seen_titles = set()
    out = []
    for item in payload.get('items', []):
        row = _macro_item(item) if isinstance(item, dict) else None
        if not row:
            continue
        slot = (row['date'], row['time_et'])
        if row['time_et'] and slot in taken and row['currency'] in ('BLS', 'FED'):
            continue
        key = (row['date'], row['title'].lower())
        if key in seen_titles:
            continue
        seen_titles.add(key)
        out.append(row)
    return out
