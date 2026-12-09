"""The Trade Log tab and the Log Trade form after the clean-up."""
from fastapi.testclient import TestClient

import main
from ui.html import DASHBOARD_HTML as PAGE
from ui.pages.journal import JOURNAL_HTML as JOURNAL_TAB, JOURNAL_MODALS_HTML as MODAL

JOURNAL = JOURNAL_TAB + MODAL


def _client(monkeypatch, trades):
    monkeypatch.setattr(main, 'load_journal', lambda: trades)
    monkeypatch.setattr(main, 'save_journal', lambda value: None)
    monkeypatch.setattr(main, 'load_risk_state', lambda: {})
    monkeypatch.setattr(main, 'build_harvey_payload', lambda: {})
    monkeypatch.setattr(main, 'compute_journal_stats', lambda value: {'total': len(value)})
    return TestClient(main.app)


def test_prime_checklist_is_gone_from_the_form_and_the_payload():
    assert 'jPrime' not in JOURNAL and 'PRIME Checklist' not in JOURNAL
    assert 'jPrime' not in PAGE
    # an edit never sends trade_checklist, so older trades keep the data they already have
    assert 'trade_management, risk_checklist};' in PAGE


def test_setup_is_one_tap_with_the_three_real_setups():
    for code in ('POWELL_10AM', 'IFVG', 'OTE'):
        assert 'data-setup="%s"' % code in JOURNAL
    assert '10 AM reversal' in JOURNAL
    assert 'Powell 10AM' not in JOURNAL
    # old models stay selectable only when an old trade already carries one
    assert 'id="jSetupChipKlr" hidden' in JOURNAL and 'id="jSetupChipOrb" hidden' in JOURNAL


def test_quick_fields_first_and_the_long_tail_is_folded_away():
    head, tail = JOURNAL.split('id="jMoreDetails"')
    for needle in ('id="jTicker"', 'id="jDate"', 'id="jRealizedPnl"', 'id="jNotes"', 'id="jScreenshot"', 'id="jEntryTime"'):
        assert needle in head, needle
    for needle in ('id="jStop"', 'id="jTp1"', 'id="jCommission"', 'id="jRiskSize"', 'id="jReflection"', 'id="jAccount"'):
        assert needle in tail, needle


def test_ledger_shows_the_setup_and_drops_the_empty_price_columns():
    assert '<th scope="col">Setup</th>' in JOURNAL
    assert '>Entry</th>' not in JOURNAL.split('jnLedger')[1].split('</thead>')[0]
    assert 'colspan="7"' not in JOURNAL


def test_ifvg_can_be_logged_live(monkeypatch):
    trades = []
    r = _client(monkeypatch, trades).post('/journal/add', json={
        'ticker': 'MNQ', 'direction': 'SHORT', 'outcome': 'LOSS', 'realized_pnl': 120,
        'trade_mode': 'LIVE', 'setup_type': 'IFVG'})
    assert r.status_code == 200
    assert trades[0]['setup_type'] == 'IFVG' and trades[0]['realized_pnl'] == -120.0


def test_ten_am_reversal_and_old_models_still_work(monkeypatch):
    for code in ('POWELL_10AM', 'OTE', 'KLR', 'ORB'):
        r = _client(monkeypatch, []).post('/journal/add', json={
            'ticker': 'MNQ', 'direction': 'LONG', 'outcome': 'WIN', 'realized_pnl': 50,
            'trade_mode': 'LIVE', 'setup_type': code})
        assert r.status_code == 200, code


def test_unknown_live_model_is_still_refused(monkeypatch):
    r = _client(monkeypatch, []).post('/journal/add', json={
        'ticker': 'MNQ', 'direction': 'LONG', 'outcome': 'WIN', 'realized_pnl': 50,
        'trade_mode': 'LIVE', 'setup_type': 'SOMETHING_ELSE'})
    assert r.status_code == 400 and 'IFVG' in r.json()['detail']


def test_editing_a_trade_keeps_its_old_prime_checklist(monkeypatch):
    trades = [{'ticker': 'MNQ', 'outcome': 'WIN', 'realized_pnl': 10, 'trade_mode': 'LIVE',
               'trade_checklist': ['POSITION', 'EXECUTION'], 'setup_type': 'KLR'}]
    r = _client(monkeypatch, trades).post('/journal/trade/update', json={'index': 0, 'notes': 'edited'})
    assert r.status_code == 200
    assert trades[0]['trade_checklist'] == ['POSITION', 'EXECUTION']
