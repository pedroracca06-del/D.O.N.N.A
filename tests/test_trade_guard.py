"""Pedro's trade rules as a guardrail (services/trade_guard.py, 2026-12-18). Notifications only."""
from __future__ import annotations

import json
import re
from datetime import date

import pytest
from fastapi.testclient import TestClient

import main
from services import pocket_setup, trade_guard
from ui.trade_guard_banner import TRADE_GUARD_CSS, TRADE_GUARD_JS

DAY = date(2026, 12, 18)


def _t(entry, exit_, pnl=-57.5, book='EVAL', account='LFE02569291220004', d='2026-12-18'):
    return {'trade_date': d, 'entry_time': entry, 'exit_time': exit_, 'realized_pnl': pnl,
            'trade_mode': book, 'account': account}


@pytest.fixture
def data_dir(monkeypatch, tmp_path):
    monkeypatch.setattr(pocket_setup, 'DATA_DIR', tmp_path)
    return tmp_path


def test_sessions_cover_the_whole_day():
    assert trade_guard.session_of(trade_guard.day_minute('20:00'))[0] == 'Asia'
    assert trade_guard.session_of(trade_guard.day_minute('03:00'))[0] == 'London'
    assert trade_guard.session_of(trade_guard.day_minute('09:30'))[0] == 'NY AM'
    assert trade_guard.session_of(trade_guard.day_minute('09:29'))[0] == 'London'
    assert trade_guard.session_of(trade_guard.day_minute('13:45'))[0] == 'NY PM'
    assert trade_guard.day_minute('20:00') < trade_guard.day_minute('09:30')   # evening sorts first
    assert trade_guard.day_minute('nope') is None


def test_first_trade_of_the_session_is_clean():
    t = _t('09:52', '10:08', pnl=-317.5)
    note = trade_guard.review([t], [t], DAY)
    assert note['broken'] == []
    assert note['title'] == 'Trade closed −$317.50 · EVAL'
    assert 'NY AM 1/1 used' in note['body'] and 'today 1/2' in note['body']
    # NY AM is used: the next trade is in NY PM (12:00), later than exit + 10
    assert note['next_after'] == '12:00' and 'NY PM' in note['body']


def test_pedros_12_18_morning_breaks_every_rule():
    a, b, c = _t('10:00', '10:01', -317.5), _t('10:01', '10:02', -57.5), _t('10:02', '10:03', -187.5)
    note = trade_guard.review([a, b, c], [a, b, c], DAY)
    text = ' '.join(note['broken'])
    assert note['title'] == 'Rule broken · EVAL'
    assert 'trade 2 in NY AM' in text and 'trade 3 in NY AM' in text
    assert 'trade 3 today (rule: 2 a day)' in text
    assert '0 min after the last trade closed (rule: wait 10)' in text
    assert note['day_count'] == 3 and 'done for today' in note['body'] and note['next_after'] is None


def test_ten_minute_gap_and_second_trade_in_another_session():
    am = _t('09:50', '10:05')
    pm = _t('13:40', '13:55', pnl=120)
    note = trade_guard.review([am, pm], [pm], DAY)
    assert note['broken'] == [] and note['title'] == 'Trade closed +$120.00 · EVAL'
    assert 'NY PM 1/1 used' in note['body'] and 'today 2/2' in note['body'] and 'done for today' in note['body']
    # a London trade then NY AM 6 minutes later: allowed session, but too soon
    lo = _t('09:20', '09:28')
    ny = _t('09:34', '09:50')
    note = trade_guard.review([lo, ny], [ny], DAY)
    assert note['broken'] == ['09:34: 6 min after the last trade closed (rule: wait 10)']


def test_books_and_accounts_are_counted_apart_and_old_trades_are_quiet():
    paper = _t('09:50', '10:00', book='PAPER', account='TradingView Paper')
    ev = _t('10:20', '10:40')
    assert trade_guard.review([paper, ev], [ev], DAY)['broken'] == []
    old = _t('09:50', '10:00', d='2026-12-01')
    assert trade_guard.review([old], [old], DAY) is None


def test_notes_are_kept_and_pushed(monkeypatch, data_dir):
    sent = []
    monkeypatch.setattr(pocket_setup, 'subscriptions', lambda: [{'endpoint': 'x', 'keys': {}}])
    monkeypatch.setattr(pocket_setup, 'SENDER', lambda sub, payload: sent.append(json.loads(payload)) or 201)
    t = _t('09:52', '10:08')
    note = trade_guard.on_trades_logged([t], [t], today=DAY, background=False)
    assert note and sent and sent[0]['title'] == note['title'] and sent[0]['tag'] == 'nova-guard'
    got = TestClient(main.app).get('/companion/guard').json()['notes']
    assert got[0]['title'] == 'Trade closed −$57.50 · EVAL'


def test_a_guard_problem_never_stops_the_journal(monkeypatch, data_dir):
    monkeypatch.setattr(trade_guard, 'review', lambda *a, **k: 1 / 0)
    assert trade_guard.on_trades_logged([], [{}]) is None


def test_fills_route_calls_the_guard(monkeypatch, data_dir):
    store = {'trades': []}
    monkeypatch.setenv('NOVA_COMPANION_TOKEN', 'tok')
    monkeypatch.setattr(main, 'load_journal', lambda: list(store['trades']))
    monkeypatch.setattr(main, 'save_journal', lambda trades: store.__setitem__('trades', list(trades)))
    import ui.companion_fills as cf
    monkeypatch.setattr(cf, 'fetch_bars', lambda: None)
    seen = []
    monkeypatch.setattr(trade_guard, 'on_trades_logged', lambda journal, added: seen.append(len(added)) or {'title': 'x'})
    fills = [
        {'id': 'a', 'symbol': 'CME_MINI:MNQZ2026', 'side': 'buy', 'qty': 3, 'price': 27644.25, 'time': '2026-12-18T09:55:00-05:00'},
        {'id': 'b', 'symbol': 'CME_MINI:MNQZ2026', 'side': 'sell', 'qty': 3, 'price': 27700.0, 'time': '2026-12-18T10:30:00-05:00'},
    ]
    r = TestClient(main.app).post('/companion/fills', json={'broker': 'paper', 'fills': fills},
                                  headers={'X-Nova-Companion-Token': 'tok'})
    assert r.status_code == 200 and seen == [1] and r.json()['guard'] == {'title': 'x'}


def test_banner_is_read_only_and_polite():
    assert set(re.findall(r"fetch[(]'([^']+)'", TRADE_GUARD_JS)) == {'/companion/guard'}
    assert 'setInterval(' not in TRADE_GUARD_JS and 'setTimeout(tgdPoll, 60000)' in TRADE_GUARD_JS
    assert "document.getElementById('tdHud')" in TRADE_GUARD_JS and 'document.hidden' in TRADE_GUARD_JS
    assert '\\' not in TRADE_GUARD_JS and '\\' not in TRADE_GUARD_CSS
    for banned in ('method:', 'POST', '/execution', '/webhook'):
        assert banned not in TRADE_GUARD_JS
    from ui.html import DASHBOARD_HTML
    assert 'tgdPoll' in DASHBOARD_HTML and '.tgd-bad' in DASHBOARD_HTML
