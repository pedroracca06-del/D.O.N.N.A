"""Pure parsers for Packet Q calendar sources.

Importance is fixed and deterministic: major BLS releases, FOMC/minutes, and
10/20/30-year Treasury auctions are high; watched-company SEC filings and
earnings are medium (heavyweights high); everything else is low.
"""
from __future__ import annotations

import hashlib
import re
import xml.etree.ElementTree as ET
from datetime import date, datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from urllib.parse import quote
from zoneinfo import ZoneInfo

NY = ZoneInfo('America/New_York')
NQ_HEAVYWEIGHTS = {'AAPL', 'MSFT', 'NVDA', 'AMZN', 'GOOGL', 'META', 'AVGO', 'TSLA', 'COST', 'NFLX', 'AMD', 'PLTR'}
# Earnings that can move NQ/ES on their own: the heavyweights plus other mega-cap and bellwether names.
EARNINGS_ALERTS = NQ_HEAVYWEIGHTS | {'GOOG', 'ORCL', 'CRM', 'ADBE', 'INTC', 'QCOM', 'MU', 'AMAT', 'LRCX', 'KLAC', 'TXN', 'CSCO', 'IBM',
    'NOW', 'INTU', 'PANW', 'CRWD', 'SNOW', 'SHOP', 'UBER', 'BKNG', 'PYPL', 'ARM', 'SMCI', 'DELL', 'JPM', 'BAC', 'GS', 'WFC', 'MS', 'V', 'MA',
    'WMT', 'HD', 'TGT', 'LLY', 'UNH', 'XOM', 'CVX', 'BA', 'DIS', 'NKE', 'KO', 'PEP', 'LULU'}
_HIGH_BLS = ('employment situation', 'consumer price index', 'producer price index', 'job openings and labor turnover')


def _id(source: str, *parts) -> str:
    raw = '|'.join(str(x) for x in parts)
    return f'{source.lower()}:{hashlib.sha256(raw.encode()).hexdigest()[:16]}'


def _item(source: str, kind: str, title: str, when: str, importance: str, url: str, ticker: str | None = None) -> dict:
    item = {'id': _id(source, kind, title, when, ticker or ''), 'source': source, 'kind': kind,
            'title': title, 'time_et': when, 'importance': importance, 'url': url}
    if ticker:
        item['ticker'] = ticker
    return item


def parse_fed_rss(text) -> list[dict]:
    # The live federalreserve.gov feeds begin with a UTF-8 byte-order mark and are
    # served without a charset, so parse the raw bytes (str input is accepted too).
    data = text if isinstance(text, (bytes, bytearray)) else text.lstrip('\ufeff').encode('utf-8')
    root = ET.fromstring(bytes(data).lstrip())
    items = []
    for node in root.findall('.//item'):
        title = (node.findtext('title') or '').strip()
        url = (node.findtext('link') or '').strip()
        raw_date = (node.findtext('pubDate') or '').strip()
        if not title or not url:
            continue
        try:
            when = parsedate_to_datetime(raw_date).astimezone(NY).isoformat()
        except (TypeError, ValueError):
            continue
        lowered = title.lower()
        high = any(term in lowered for term in ('fomc statement', 'federal open market committee', 'minutes'))
        items.append(_item('Fed', 'fed', title, when, 'high' if high else 'medium', url))
    return items


def _unfold_ics(text: str) -> list[str]:
    lines = []
    for line in text.replace('\r\n', '\n').split('\n'):
        if line.startswith((' ', '\t')) and lines:
            lines[-1] += line[1:]
        else:
            lines.append(line)
    return lines


def parse_bls_ics(text: str) -> list[dict]:
    events, current = [], None
    for line in _unfold_ics(text):
        if line == 'BEGIN:VEVENT':
            current = {}
        elif line == 'END:VEVENT' and current is not None:
            events.append(current)
            current = None
        elif current is not None and ':' in line:
            key, value = line.split(':', 1)
            current[key.split(';', 1)[0]] = value.strip()
    items = []
    for event in events:
        title, raw = event.get('SUMMARY', ''), event.get('DTSTART', '')
        if not title or not raw:
            continue
        try:
            if re.fullmatch(r'\d{8}T\d{6}Z', raw):
                when = datetime.strptime(raw, '%Y%m%dT%H%M%SZ').replace(tzinfo=timezone.utc).astimezone(NY)
            elif re.fullmatch(r'\d{8}T\d{6}', raw):
                when = datetime.strptime(raw, '%Y%m%dT%H%M%S').replace(tzinfo=NY)
            else:
                when = datetime.strptime(raw[:8], '%Y%m%d').replace(tzinfo=NY)
        except ValueError:
            continue
        importance = 'high' if any(x in title.lower() for x in _HIGH_BLS) else 'medium'
        items.append(_item('BLS', 'bls', title, when.isoformat(), importance,
                           event.get('URL') or 'https://www.bls.gov/schedule/news_release/'))
    return items


def parse_treasury(data: dict) -> list[dict]:
    items = []
    for row in data.get('data', []) if isinstance(data, dict) else []:
        term = str(row.get('security_term') or row.get('security_desc') or '').strip()
        kind = str(row.get('security_type') or 'Security').strip()
        when = str(row.get('comp_auction_close_date') or row.get('auction_date') or '').strip()
        if not term or not when:
            continue
        try:
            dt = datetime.fromisoformat(when).replace(tzinfo=NY)
        except ValueError:
            try:
                dt = datetime.strptime(when, '%m/%d/%Y').replace(tzinfo=NY)
            except ValueError:
                continue
        importance = 'high' if any(x in term for x in ('10-Year', '20-Year', '30-Year')) else 'medium'
        items.append(_item('Treasury', 'treasury', (f'{term} auction' if term.lower().endswith(kind.lower()) else f'{term} {kind} auction'), dt.isoformat(), importance,
                           'https://fiscaldata.treasury.gov/datasets/upcoming-auctions/'))
    return items


def parse_sec_submissions(data: dict, *, ticker: str, now: datetime) -> list[dict]:
    recent = ((data.get('filings') or {}).get('recent') or {}) if isinstance(data, dict) else {}
    fields = ('accessionNumber', 'filingDate', 'form', 'primaryDocument')
    values = [recent.get(field) or [] for field in fields]
    items = []
    cutoff = now.astimezone(NY).date() - timedelta(days=3)
    for accession, filed, form, primary in zip(*values):
        if form not in {'8-K', '10-Q', '10-K', 'S-1'}:
            continue
        try:
            filed_date = date.fromisoformat(filed)
        except (TypeError, ValueError):
            continue
        if not cutoff <= filed_date <= now.astimezone(NY).date():
            continue
        acc_plain = str(accession).replace('-', '')
        cik = str(data.get('cik') or '').lstrip('0')
        if not cik:
            cik = str({'NVDA': 1045810}.get(ticker, ''))
        url = f'https://www.sec.gov/Archives/edgar/data/{cik}/{acc_plain}/{quote(str(primary))}'
        importance = 'high' if form in {'10-Q', '10-K', 'S-1'} and ticker in NQ_HEAVYWEIGHTS else 'medium'
        items.append(_item('SEC', 'sec', f'{form} filing', datetime.combine(filed_date, datetime.min.time(), NY).isoformat(), importance, url, ticker))
    return items


def _estimate(value) -> str:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return 'unknown'
    if abs(number) >= 1_000_000_000:
        return f'${number / 1_000_000_000:.2f}B'
    if abs(number) >= 1_000_000:
        return f'${number / 1_000_000:.2f}M'
    return f'{number:g}'


def parse_earnings(data: dict, *, sp500_symbols: set[str] | None = None) -> list[dict]:
    sp500_symbols = sp500_symbols or set()
    items = []
    for row in data.get('earningsCalendar', []) if isinstance(data, dict) else []:
        ticker, day = str(row.get('symbol') or '').upper(), str(row.get('date') or '')
        if not ticker or not day:
            continue
        tags = []
        if ticker in NQ_HEAVYWEIGHTS:
            tags.append('[NQ]')
        if ticker in sp500_symbols:
            tags.append('[S&P 500]')
        hour = {'bmo': 'before open', 'amc': 'after close'}.get(str(row.get('hour') or '').lower(), 'time unknown')
        title = ' '.join(tags + [f'{ticker} earnings ({hour})', f'EPS est. {_estimate(row.get("epsEstimate"))}', f'Revenue est. {_estimate(row.get("revenueEstimate"))}'])
        items.append(_item('Finnhub', 'earnings', title, datetime.fromisoformat(day).replace(tzinfo=NY).isoformat(),
                           'high' if ticker in EARNINGS_ALERTS else 'medium', f'https://finnhub.io/api/calendar/earnings?symbol={ticker}', ticker))
    return items


def parse_ipos(data: dict) -> list[dict]:
    items = []
    for row in data.get('ipoCalendar', []) if isinstance(data, dict) else []:
        day, name = str(row.get('date') or ''), str(row.get('name') or '').strip()
        if not day or not name:
            continue
        ticker = str(row.get('symbol') or '').upper()
        title = f'{name} IPO' + (f' ({ticker})' if ticker else '')
        items.append(_item('Finnhub', 'ipo', title, datetime.fromisoformat(day).replace(tzinfo=NY).isoformat(),
                           'low', 'https://finnhub.io/docs/api/ipo-calendar', ticker or None))
    return items


def parse_dividends(data, *, ticker: str) -> list[dict]:
    rows = data if isinstance(data, list) else (data.get('data', []) if isinstance(data, dict) else [])
    items = []
    for row in rows:
        day = str(row.get('exDate') or row.get('date') or '')
        if not day:
            continue
        title = f'{ticker} ex-dividend'
        if row.get('amount') is not None:
            title += f' (${row["amount"]})'
        items.append(_item('Finnhub', 'dividend', title, datetime.fromisoformat(day).replace(tzinfo=NY).isoformat(),
                           'low', f'https://finnhub.io/docs/api/stock-dividends-2', ticker))
    return items
