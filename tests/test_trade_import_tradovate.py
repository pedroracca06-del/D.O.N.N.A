"""Tradovate CSV import: parsing (Performance + Orders), the commit route, and the Journal modal.

Fixtures in tests/fixtures/tradovate/ follow the column layouts of Tradovate's
"Performance" report (symbol, _priceFormat, _priceFormatType, _tickSize,
buyFillId, sellFillId, qty, buyPrice, sellPrice, pnl, boughtTimestamp,
soldTimestamp, duration) and "Orders" report (orderId, Account, Order ID, B/S,
Contract, Product, ..., avgPrice, filledQty, Fill Time, Status, ..., Timestamp,
Date, Quantity, ..., Filled Qty, Avg Fill Price). Values are made up.
"""
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

import main
from services import trade_import as ti
from services.trade_import import detect_format, mark_duplicates, parse_trades_csv, trade_key

FIX = Path(__file__).parent / 'fixtures' / 'tradovate'
PERFORMANCE = (FIX / 'performance.csv').read_text(encoding='utf-8')
ORDERS = (FIX / 'orders.csv').read_text(encoding='utf-8')
PERF_HEADER = 'symbol,_priceFormat,_priceFormatType,_tickSize,buyFillId,sellFillId,qty,buyPrice,sellPrice,pnl,boughtTimestamp,soldTimestamp,duration'
ORDERS_HEADER = ORDERS.splitlines()[0]


def _orders(*fills):
    """fills: (B/S, contract, product, price, qty, time[, status])."""
    out = [ORDERS_HEADER]
    for i, f in enumerate(fills, start=1):
        side, contract, product, price, qty, when = f[:6]
        status = f[6] if len(f) > 6 else 'Filled'
        out.append(f'{i},ACC-1,{i}, {side},{contract},{product},desc,{price},{qty},{when},{i}, {status},-2,0,0.25,,{i},{when},12/03/2026,{qty},,Market,,,{qty},{price}')
    return '\n'.join(out) + '\n'


def _key(r):
    return {k: r[k] for k in ('ticker', 'direction', 'trade_date', 'entry_time', 'exit_time', 'entry_price', 'exit_price', 'size', 'realized_pnl')}


# ── format detection and small parsers ─────────────────────────────────────

def test_format_is_detected_from_headers():
    assert detect_format(PERF_HEADER.split(',')) == 'tradovate_performance'
    assert detect_format(ORDERS_HEADER.split(',')) == 'tradovate_orders'
    assert detect_format(['Id', 'ContractName', 'EnteredAt', 'ExitedAt', 'PnL', 'Type']) == 'topstepx'
    assert detect_format(['Symbol', 'Side', 'Net P&L', 'Date']) == 'generic'
    assert parse_trades_csv(PERFORMANCE)['format_label'] == 'Tradovate Performance'
    assert parse_trades_csv(ORDERS)['format_label'] == 'Tradovate Orders'


@pytest.mark.parametrize('text,value', [
    ('$(1,234.50)', -1234.5), ('($5.00)', -5.0), ('-$5', -5.0), ('$-5', -5.0),
    ('$1,234.50', 1234.5), ('25', 25.0), ('', None), ('abc', None), ("112'16", None),
])
def test_money_strings(text, value):
    assert ti._num(text) == value


@pytest.mark.parametrize('contract,root', [
    ('MNQZ6', 'MNQ'), ('NQH27', 'NQ'), ('M2KH7', 'M2K'), ('MGCG7', 'MGC'), ('CLF7', 'CL'),
    ('MYMZ6', 'MYM'), ('CON.F.US.MNQ.Z25', 'MNQ'), ('ES', 'ES'),
])
def test_root_symbol(contract, root):
    assert ti._root_symbol(contract) == root


def test_trade_key_ignores_number_formatting():
    a = {'trade_date': '2026-12-03', 'ticker': 'mnq', 'direction': 'LONG', 'entry_time': '09:31',
         'entry_price': 21450.25, 'exit_price': '21462.75', 'size': 1}
    b = dict(a, ticker='MNQ', exit_price=21462.75, size=1.0)
    assert trade_key(a) == trade_key(b)


# ── Tradovate Performance ─────────────────────────────────────────────────

def test_performance_rows_become_complete_trades():
    out = parse_trades_csv(PERFORMANCE)
    assert out['error'] is None and out['format'] == 'tradovate_performance'
    rows = out['rows']
    assert [_key(r) for r in rows] == [
        {'ticker': 'MNQ', 'direction': 'LONG', 'trade_date': '2026-12-03', 'entry_time': '09:31', 'exit_time': '09:38',
         'entry_price': 21450.25, 'exit_price': 21462.75, 'size': 1.0, 'realized_pnl': 25.0},
        # sold first -> SHORT; the two rows share sell fill 231944612190 (one entry, scaled out twice)
        {'ticker': 'MNQ', 'direction': 'SHORT', 'trade_date': '2026-12-03', 'entry_time': '10:02', 'exit_time': '10:09',
         'entry_price': 21480.0, 'exit_price': 21467.75, 'size': 2.0, 'realized_pnl': 49.0},
        {'ticker': 'MES', 'direction': 'LONG', 'trade_date': '2026-12-03', 'entry_time': '10:45', 'exit_time': '10:52',
         'entry_price': 6050.25, 'exit_price': 6040.0, 'size': 1.0, 'realized_pnl': -51.25},
        {'ticker': 'NQ', 'direction': 'LONG', 'trade_date': '2026-12-03', 'entry_time': '11:02', 'exit_time': '11:20',
         'entry_price': 21500.0, 'exit_price': 21438.25, 'size': 1.0, 'realized_pnl': -1235.0},
    ]
    assert rows[1]['lines'] == [3, 4]
    for r in rows:
        assert r['source'] == 'import:tradovate' and r['trade_date_explicit'] is True
        assert r['commission'] == 0.0 and r['notes'] == '' and 'setup_type' not in r and 'outcome' not in r
    # ZN quotes in 32nds are refused with a reason, never guessed.
    assert [r['row'] for r in out['rejected']] == [7]
    assert 'fractional' in out['rejected'][0]['reason']
    assert ti.NAIVE_TIME_NOTE in out['notes'] and any('merged' in n for n in out['notes'])


def test_performance_explicit_offsets_are_converted_to_new_york():
    text = PERF_HEADER + '\n' + '\n'.join([
        'MNQZ6,-2,0,0.25,1,2,1,21450.25,21462.75,$25.00,2026-12-03T14:31:05Z,2026-12-03T14:38:40Z,7min',
        # Unix milliseconds: 2026-12-03 23:15:00 UTC = 18:15 ET -> next CME trade date
        'MNQZ6,-2,0,0.25,3,4,1,21500.00,21490.00,$(20.00),1796339700000,1796340000000,5min',
    ]) + '\n'
    out = parse_trades_csv(text)
    a, b = out['rows']
    assert (a['entry_time'], a['exit_time'], a['trade_date']) == ('09:31', '09:38', '2026-12-03')
    assert (b['entry_time'], b['trade_date'], b['realized_pnl']) == ('18:15', '2026-12-04', -20.0)
    assert ti.NAIVE_TIME_NOTE not in out['notes']


def test_performance_unknown_root_without_pnl_is_rejected_known_root_is_computed():
    text = PERF_HEADER + '\n' + '\n'.join([
        'MBTZ6,0,0,5,1,2,1,98000,98150,,12/03/2026 11:00:02,12/03/2026 11:05:40,5min',
        'MESZ6,-2,0,0.25,3,4,2,6050.00,6052.00,,12/03/2026 11:00:02,12/03/2026 11:05:40,5min',
        'MESZ6,-2,0,0.25,5,6,1,6050.00,6052.00,$10.00,12/03/2026 11:06:00,12/03/2026 11:06:00,0sec',
    ]) + '\n'
    out = parse_trades_csv(text)
    assert [r['realized_pnl'] for r in out['rows']] == [20.0, 10.0]  # 2 pts x 2 x $5; same-second -> fill ids decide
    assert out['rows'][1]['direction'] == 'LONG'
    assert out['rejected'][0]['row'] == 2 and 'unknown contract MBT' in out['rejected'][0]['reason']


# ── Tradovate Orders ──────────────────────────────────────────────────────

def test_orders_fills_are_paired_fifo_into_round_trips():
    out = parse_trades_csv(ORDERS)
    assert out['error'] is None and out['format'] == 'tradovate_orders'
    assert [_key(r) for r in out['rows']] == [
        # 2 bought, scaled out 1 + 1: (10 + 19.5) pts x $2
        {'ticker': 'MNQ', 'direction': 'LONG', 'trade_date': '2026-12-03', 'entry_time': '09:31', 'exit_time': '09:41',
         'entry_price': 21450.5, 'exit_price': 21465.25, 'size': 2.0, 'realized_pnl': 59.0},
        # sell order for 3 only partly filled (2) then cancelled: the filled 2 count
        {'ticker': 'MNQ', 'direction': 'SHORT', 'trade_date': '2026-12-03', 'entry_time': '10:15', 'exit_time': '10:21',
         'entry_price': 21480.25, 'exit_price': 21472.75, 'size': 2.0, 'realized_pnl': 30.0},
        {'ticker': 'MES', 'direction': 'LONG', 'trade_date': '2026-12-03', 'entry_time': '10:45', 'exit_time': '10:52',
         'entry_price': 6050.25, 'exit_price': 6040.0, 'size': 1.0, 'realized_pnl': -51.25},
        # scale-in short 1 + 1, covered 2 at once: (10 + 15) pts x $20
        {'ticker': 'NQ', 'direction': 'SHORT', 'trade_date': '2026-12-03', 'entry_time': '13:30', 'exit_time': '13:40',
         'entry_price': 21502.5, 'exit_price': 21490.0, 'size': 2.0, 'realized_pnl': 500.0},
    ]
    assert all(r['account'] == 'APEX-41522-07' for r in out['rows'])
    reasons = {r['row']: r['reason'] for r in out['rejected']}
    assert 'unknown contract MBT' in reasons[10] and 'unknown contract MBT' in reasons[11]
    assert 'still open' in reasons[16]
    assert set(reasons) == {10, 11, 16}
    assert any('2 order(s) with nothing filled' in n for n in out['notes'])


def test_orders_reversal_closes_then_opens_the_other_way():
    text = _orders(
        ('Buy', 'MNQZ6', 'MNQ', '100.00', 1, '12/03/2026 09:30:00'),
        ('Sell', 'MNQZ6', 'MNQ', '110.00', 2, '12/03/2026 09:35:00'),
        ('Buy', 'MNQZ6', 'MNQ', '104.00', 1, '12/03/2026 09:40:00'),
    )
    rows = parse_trades_csv(text)['rows']
    assert [(r['direction'], r['entry_price'], r['exit_price'], r['realized_pnl']) for r in rows] == [
        ('LONG', 100.0, 110.0, 20.0), ('SHORT', 110.0, 104.0, 12.0)]


def test_orders_without_a_product_column_use_the_contract_root_and_point_values():
    text = ('B/S,Contract,avgPrice,filledQty,Fill Time,Status\n'
            ' Buy,MYMZ6,44000,1,12/03/2026 09:30:00, Filled\n'
            ' Sell,MYMZ6,44030,1,12/03/2026 09:31:00, Filled\n'
            ' Sell,M2KZ6,2400.0,1,12/03/2026 09:32:00, Filled\n'
            ' Buy,M2KZ6,2390.0,1,12/03/2026 09:33:00, Filled\n')
    out = parse_trades_csv(text)
    assert out['format'] == 'tradovate_orders'
    assert [(r['ticker'], r['realized_pnl']) for r in out['rows']] == [('MYM', 15.0), ('M2K', 50.0)]


def test_row_limit_is_reported_not_silent():
    body = '\n'.join(f'MESZ6,-2,0,0.25,{2*i},{2*i+1},1,6000,6001,$5.00,12/03/2026 09:30:00,12/03/2026 09:31:00,1min'
                     for i in range(1, ti.MAX_ROWS + 3))
    out = parse_trades_csv(PERF_HEADER + '\n' + body + '\n')
    assert len(out['rows']) == ti.MAX_ROWS
    assert 'stopped after' in out['rejected'][-1]['reason']


def test_reimport_marks_everything_duplicate():
    rows = parse_trades_csv(PERFORMANCE)['rows']
    assert all(r['duplicate'] for r in mark_duplicates(rows, rows))


# ── API ───────────────────────────────────────────────────────────────────

@pytest.fixture
def journal(monkeypatch):
    store = {'trades': [], 'saves': 0}

    def save(value):
        store['trades'] = list(value)
        store['saves'] += 1

    monkeypatch.setattr(main, 'load_journal', lambda: list(store['trades']))
    monkeypatch.setattr(main, 'save_journal', save)
    monkeypatch.setattr(main, 'load_risk_state', lambda: {'market_regime': 'TEST'})
    monkeypatch.setattr(main, 'build_harvey_payload', lambda: {})
    monkeypatch.setattr(main, 'compute_journal_stats', lambda value: {'total': len(value)})
    return store


def test_preview_reports_format_and_duplicates_and_never_writes(journal):
    client = TestClient(main.app)
    data = client.post('/journal/import/preview', json={'csv': PERFORMANCE}).json()
    assert data['format'] == 'tradovate_performance' and data['format_label'] == 'Tradovate Performance'
    assert data['new_count'] == 4 and data['duplicate_count'] == 0 and journal['saves'] == 0


def test_commit_adds_trades_skips_duplicates_and_reports_rejects(journal):
    client = TestClient(main.app)
    res = client.post('/journal/import/commit', json={'csv': PERFORMANCE, 'book': 'LIVE'})
    assert res.status_code == 200
    data = res.json()
    assert data['added'] == 4 and data['skipped_duplicates'] == 0 and data['format'] == 'tradovate_performance'
    assert [r['row'] for r in data['rejected']] == [7] and data['rejected'][0]['reason']
    assert data['needs_setup'] == 4 and data['import_id'].startswith('imp_')
    saved = journal['trades']
    assert len(saved) == 4 and journal['saves'] == 1
    assert [t['outcome'] for t in saved] == ['WIN', 'WIN', 'LOSS', 'LOSS']
    assert [t['realized_pnl'] for t in saved] == [25.0, 49.0, -51.25, -1235.0]
    for t in saved:
        assert t['trade_date_explicit'] is True and t['trade_mode'] == 'LIVE'
        assert t['source'] == 'import:tradovate' and t['import_id'] == data['import_id']
        assert t['setup_type'] == '' and t['notes'] == '' and t['pnl'] == t['realized_pnl']
        assert t['session'] == 'NEW_YORK_CASH'

    again = client.post('/journal/import/commit', json={'csv': PERFORMANCE, 'book': 'LIVE'}).json()
    assert again['added'] == 0 and again['skipped_duplicates'] == 4 and again['import_id'] is None
    assert len(journal['trades']) == 4 and journal['saves'] == 1


def test_commit_orders_with_account_override_and_paper_book(journal):
    data = TestClient(main.app).post('/journal/import/commit',
                                     json={'csv': ORDERS, 'book': 'paper', 'account': 'Apex 50K #3'}).json()
    assert data['added'] == 4 and data['format'] == 'tradovate_orders' and data['book'] == 'PAPER'
    assert {r['row'] for r in data['rejected']} == {10, 11, 16}
    assert {t['account'] for t in journal['trades']} == {'Apex 50K #3'}
    assert {t['trade_mode'] for t in journal['trades']} == {'PAPER'}
    assert [t['realized_pnl'] for t in journal['trades']] == [59.0, 30.0, -51.25, 500.0]


def test_imported_trade_is_the_same_record_as_journal_add(journal):
    client = TestClient(main.app)
    client.post('/journal/import/commit', json={'csv': PERFORMANCE, 'book': 'LIVE'})
    imported = journal['trades'][0]
    manual = client.post('/journal/add', json={
        'ticker': 'MNQ', 'direction': 'LONG', 'trade_mode': 'LIVE', 'trade_date': '2026-12-03',
        'trade_date_explicit': True, 'entry_time': '09:31', 'exit_time': '09:38', 'entry_price': 21450.25,
        'exit_price': 21462.75, 'size': 1, 'realized_pnl': 25.0, 'commission': 0, 'account': '',
        'session': 'NEW_YORK_CASH',
    }).json()['trade']
    strip = lambda t: {k: v for k, v in t.items() if k not in ('timestamp', 'source', 'import_id')}  # noqa: E731
    assert strip(imported) == strip(manual)
    assert set(imported) - set(manual) == {'source', 'import_id'}


def test_commit_uses_the_journal_add_validation(journal, monkeypatch):
    real = main.build_journal_trade

    def picky(body, context=None):
        if body['ticker'] == 'MES':
            raise HTTPException(status_code=400, detail='entry_price, exit_price, size must be numbers')
        return real(body, context)

    monkeypatch.setattr(main, 'build_journal_trade', picky)
    data = TestClient(main.app).post('/journal/import/commit', json={'csv': PERFORMANCE}).json()
    assert data['added'] == 3
    assert {'row': 5, 'reason': 'entry_price, exit_price, size must be numbers'} in data['rejected']
    assert 'MES' not in {t['ticker'] for t in journal['trades']}


def test_journal_add_still_validates_as_before(journal):
    client = TestClient(main.app)
    assert client.post('/journal/add', json={'ticker': 'MNQ'}).status_code == 400
    assert client.post('/journal/add', json={'ticker': 'MNQ', 'direction': 'UP', 'realized_pnl': 5}).status_code == 400
    assert client.post('/journal/add', json={'ticker': 'MNQ', 'direction': 'LONG'}).status_code == 400
    ok = client.post('/journal/add', json={'ticker': 'MNQ', 'direction': 'LONG', 'outcome': 'LOSS', 'realized_pnl': 50})
    assert ok.status_code == 200 and ok.json()['trade']['realized_pnl'] == -50.0 and ok.json()['index'] == 0


def test_commit_rejects_bad_requests(journal):
    client = TestClient(main.app)
    assert client.post('/journal/import/commit', json={'csv': 5}).status_code == 400
    assert client.post('/journal/import/commit', json={'csv': PERFORMANCE, 'book': 'DEMO'}).status_code == 400
    assert client.post('/journal/import/commit', json={'csv': 'foo,bar\n1,2\n'}).status_code == 400
    big = PERF_HEADER + '\n' + 'x' * (2 * 1024 * 1024)
    assert client.post('/journal/import/commit', json={'csv': big}).status_code == 413
    assert journal['saves'] == 0


def test_import_api_has_no_trading_or_network_imports():
    src = (Path(__file__).parent.parent / 'ui' / 'import_api.py').read_text(encoding='utf-8')
    for banned in ('requests', 'httpx', 'execution', 'broker', 'urllib'):
        assert f'import {banned}' not in src and f'from {banned}' not in src


# ── UI ────────────────────────────────────────────────────────────────────

def test_import_button_sits_next_to_log_trade():
    from ui.pages.journal import JOURNAL_HTML
    i, j = JOURNAL_HTML.index('id="jImportOpen"'), JOURNAL_HTML.index('id="jOpenModal"')
    assert 0 < j - i < 300 and JOURNAL_HTML.count('id="jImportOpen"') == 1


def test_modal_markup_css_and_js_are_in_the_dashboard():
    from ui.html import DASHBOARD_HTML
    for el in ('jImportBackdrop', 'jImportFile', 'jImportDrop', 'jImportAccount', 'jImportSummary',
               'jImportPreview', 'jImportRejected', 'jImportCommit', 'jImportResult', 'jImportClose'):
        assert DASHBOARD_HTML.count(f'id="{el}"') == 1, el
    assert DASHBOARD_HTML.count('<nav') == 1
    assert DASHBOARD_HTML.count('setInterval(') == 7
    assert DASHBOARD_HTML.count('IMPORT TRADES (ui/trade_import_assets.py)') == 1
    assert DASHBOARD_HTML.index('id="jImportBackdrop"') < DASHBOARD_HTML.index('<script>')
    assert 'Performance' in DASHBOARD_HTML and 'Download CSV' in DASHBOARD_HTML


def test_import_js_rules():
    from ui.trade_import_assets import IMPORT_CSS, IMPORT_JS
    assert '\\' not in IMPORT_JS
    assert 'setInterval(' not in IMPORT_JS
    assert "fetch('/journal/import/preview'" in IMPORT_JS and "fetch('/journal/import/commit'" in IMPORT_JS
    assert "new CustomEvent('nova:trade-logged', {detail: {index: null, imported: added}})" in IMPORT_JS
    assert 'refreshJournal()' in IMPORT_JS and "switchJournalView('trades')" in IMPORT_JS
    assert 'Needs setup (' in IMPORT_JS and 'duplicate' in IMPORT_JS
    for route in ('/execution', '/webhook', '/close-all', 'tradovate.com'):
        assert route not in IMPORT_JS
    # Theme variables only; green/red are reserved for money.
    assert '#' not in IMPORT_CSS.replace('#jImportBackdrop', '')
    assert IMPORT_CSS.count('var(--green)') == 1 and IMPORT_CSS.count('var(--red)') == 1


@pytest.mark.skipif(shutil.which('node') is None, reason='node is not available')
def test_import_js_parses():
    from ui.trade_import_assets import IMPORT_JS
    fd, path = tempfile.mkstemp(suffix='.js')
    try:
        with os.fdopen(fd, 'w', encoding='utf-8') as fh:
            fh.write(IMPORT_JS)
        out = subprocess.run([shutil.which('node'), '--check', path], capture_output=True, text=True, timeout=30)
        assert out.returncode == 0, out.stderr
    finally:
        os.unlink(path)
