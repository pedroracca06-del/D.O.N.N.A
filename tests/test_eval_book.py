"""Eval book (Pedro, 2026-12-14): prop-firm evaluation trades live apart from Live and Paper."""
import pytest
from fastapi.testclient import TestClient

import main
from services.journal_stats import BOOKS, book_of, compute_journal_stats

TOKEN = 'test-token-123'


@pytest.fixture
def client(monkeypatch):
    store = {'trades': [], 'ws': main.default_journal_workspace() if hasattr(main, 'default_journal_workspace') else None}
    if store['ws'] is None:
        from core.state import default_journal_workspace
        store['ws'] = default_journal_workspace()
    monkeypatch.setenv('NOVA_COMPANION_TOKEN', TOKEN)
    monkeypatch.setattr(main, 'load_journal', lambda: list(store['trades']))
    monkeypatch.setattr(main, 'save_journal', lambda trades: store.__setitem__('trades', list(trades)))
    import ui.stats_api as stats_api
    monkeypatch.setattr(stats_api, 'load_journal', lambda: list(store['trades']))
    monkeypatch.setattr(main, 'load_journal_workspace', lambda: {**store['ws'], 'system': dict(store['ws']['system'])})
    monkeypatch.setattr(main, 'save_journal_workspace', lambda ws: store.__setitem__('ws', ws))
    import ui.companion_fills as cf
    monkeypatch.setattr(cf, 'fetch_bars', lambda: None)
    c = TestClient(main.app)
    c.store = store
    return c


FILLS = [
    {'id': 'e1', 'symbol': 'CME_MINI:MNQZ2026', 'side': 'sell', 'qty': 3, 'price': 26611.5, 'time': '2026-12-14T09:57:25-05:00'},
    {'id': 'e2', 'symbol': 'CME_MINI:MNQZ2026', 'side': 'buy', 'qty': 3, 'price': 26579.25, 'time': '2026-12-14T09:58:39-05:00'},
]


def _trade(mode, pnl, outcome='WIN'):
    return {'ticker': 'MNQ', 'direction': 'SHORT', 'trade_mode': mode, 'realized_pnl': pnl, 'pnl': pnl,
            'outcome': outcome, 'trade_date': '2026-12-14', 'notes': ''}


def test_three_books():
    assert BOOKS == ('LIVE', 'EVAL', 'PAPER')
    assert book_of('eval') == 'EVAL' and book_of('PAPER') == 'PAPER' and book_of(None) == 'LIVE' and book_of('demo') == 'LIVE'


def test_stats_keep_eval_apart():
    trades = [_trade('LIVE', 100.0), _trade('EVAL', 621.0), _trade('EVAL', -200.0, 'LOSS'), _trade('PAPER', 50.0)]
    assert compute_journal_stats(trades, book='EVAL')['n_closed'] == 2
    assert compute_journal_stats(trades, book='LIVE')['n_closed'] == 1
    assert compute_journal_stats(trades, book='PAPER')['n_closed'] == 1
    with pytest.raises(ValueError):
        compute_journal_stats(trades, book='DEMO')


def test_add_and_stats_route_accept_eval(client):
    r = client.post('/journal/add', json={'ticker': 'MNQ', 'direction': 'SHORT', 'trade_mode': 'EVAL',
                                          'realized_pnl': 621, 'outcome': 'WIN', 'setup_type': 'IFVG'})
    assert r.status_code == 200, r.text
    assert r.json()['trade']['trade_mode'] == 'EVAL'
    s = client.get('/journal/stats?book=eval').json()
    assert s['book'] == 'EVAL' and s['n_closed'] == 1
    assert client.get('/journal/stats?book=LIVE').json()['n_closed'] == 0
    # eval keeps the live model rules: an unapproved setup is refused there too
    bad = client.post('/journal/add', json={'ticker': 'MNQ', 'direction': 'SHORT', 'trade_mode': 'EVAL',
                                            'realized_pnl': 1, 'setup_type': 'EXPERIMENTAL'})
    assert bad.status_code == 400


def test_update_can_move_a_trade_to_eval(client):
    client.store['trades'] = [_trade('LIVE', 621.0)]
    r = client.post('/journal/trade/update', json={'index': 0, 'trade_mode': 'EVAL'})
    assert r.status_code == 200, r.text
    assert client.store['trades'][0]['trade_mode'] == 'EVAL'
    assert client.post('/journal/trade/update', json={'index': 0, 'trade_mode': 'DEMO'}).status_code == 400


def test_account_book_routes_future_fills_and_moves_history(client):
    acct = 'Tradovate D73734647'
    client.store['trades'] = [{**_trade('LIVE', 621.0), 'account': acct}, {**_trade('LIVE', 50.0), 'account': 'Other'}]
    r = client.post('/journal/account-book', json={'account': acct, 'book': 'EVAL', 'move_existing': True})
    assert r.status_code == 200, r.text
    assert r.json()['moved'] == 1 and client.store['ws']['system']['account_books'] == {acct: 'EVAL'}
    assert [t['trade_mode'] for t in client.store['trades']] == ['EVAL', 'LIVE']
    # new fills from that account land in EVAL, not LIVE
    out = client.post('/companion/fills', json={'broker': 'tradovate', 'account': acct, 'fills': FILLS},
                      headers={'X-Nova-Companion-Token': TOKEN}).json()
    assert out['book'] == 'EVAL' and out['added'] == 1
    assert client.store['trades'][-1]['trade_mode'] == 'EVAL'


def test_account_book_without_move_keeps_history(client):
    acct = 'Tradovate D1'
    client.store['trades'] = [{**_trade('EVAL', 600.0), 'account': acct}]
    r = client.post('/journal/account-book', json={'account': acct, 'book': 'LIVE'})
    assert r.status_code == 200 and r.json()['moved'] == 0
    assert client.store['trades'][0]['trade_mode'] == 'EVAL'      # the eval history stays in Eval
    assert client.post('/journal/account-book', json={'account': acct, 'book': 'DEMO'}).status_code == 400
    assert client.post('/journal/account-book', json={'book': 'EVAL'}).status_code == 400


def test_unmapped_tradovate_still_goes_live(client):
    out = client.post('/companion/fills', json={'broker': 'tradovate', 'account': 'Tradovate X', 'fills': FILLS},
                      headers={'X-Nova-Companion-Token': TOKEN}).json()
    assert out['book'] == 'LIVE'


def test_ui_offers_eval_everywhere():
    from ui.pages import journal, today
    import ui.journal_stats_assets as jsa, ui.trade_import_assets as tia
    from pathlib import Path
    src = Path(journal.__file__).read_text(encoding='utf-8')
    assert 'data-stats-book="EVAL"' in src and 'id="jModeEval"' in src and '<option>EVAL</option>' in src
    assert '<option value="EVAL">Eval</option>' in Path(today.__file__).read_text(encoding='utf-8')
    assert 'data-tibook="EVAL"' in Path(tia.__file__).read_text(encoding='utf-8')
    scripts = (Path(main.__file__).parent / 'ui' / 'scripts.py').read_text(encoding='utf-8')
    assert "data-value=\"EVAL\"" in scripts and '/journal/account-book' in scripts and 'function _jnBook' in scripts
    pocket = (Path(main.__file__).parent / 'ui' / 'static' / 'pocket').joinpath('index.html').read_text(encoding='utf-8')
    assert 'data-v="EVAL"' in pocket


def test_live_and_eval_together_for_the_chart_board(client):
    client.store['trades'] = [_trade('LIVE', 100.0), _trade('EVAL', 621.0), _trade('PAPER', 50.0)]
    s = client.get('/journal/stats?book=LIVE_EVAL').json()
    assert s['book'] == 'LIVE_EVAL' and s['n_closed'] == 2
    assert client.get('/journal/stats?book=live%2Beval').json()['n_closed'] == 2
    pine = client.get('/companion/indicator.pine?book=LIVE_EVAL').text
    assert 'YOUR STATS (Live + Eval)' in pine
