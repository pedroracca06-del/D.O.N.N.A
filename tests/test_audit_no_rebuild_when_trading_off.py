"""The startup audit must not re-add the retired trading system's orders (Pedro, 2026-12-11)."""
import json

import services.audit as audit


def _trace():
    return [
        {'event_type': 'PRE_ORDER_INTENT', 'id': 'i1', 'etf': 'QQQ', 'direction': 'LONG', 'timestamp_et': '2026-06-25 10:01'},
        {'event_type': 'POST_ORDER_SUBMITTED', 'intent_id': 'i1', 'order_id': 'o1'},
        {'event_type': 'EXECUTED', 'order_id': 'o1', 'etf': 'QQQ', 'direction': 'LONG', 'timestamp_et': '2026-06-25 10:01'},
    ]


def test_trading_off_reports_but_does_not_write(monkeypatch):
    saved = []
    monkeypatch.setattr(audit, '_read_trace', _trace)
    monkeypatch.setattr(audit, 'load_journal', lambda: [])
    monkeypatch.setattr(audit, 'save_journal', lambda trades: saved.append(list(trades)))
    monkeypatch.setattr(audit._cfg, 'NOVA_TRADING_SUBSYSTEM_ENABLED', False)
    out = audit.reconcile_execution_audit()
    assert out['reconstructed'] == 0 and out['not_rebuilt_trading_off'] == ['o1']
    assert saved == []


def test_trading_on_still_rebuilds(monkeypatch):
    saved = []
    monkeypatch.setattr(audit, '_read_trace', _trace)
    monkeypatch.setattr(audit, 'load_journal', lambda: [])
    monkeypatch.setattr(audit, 'save_journal', lambda trades: saved.append(list(trades)))
    monkeypatch.setattr(audit._cfg, 'NOVA_TRADING_SUBSYSTEM_ENABLED', True)
    out = audit.reconcile_execution_audit()
    assert out['reconstructed'] == 1 and saved and saved[-1][0]['source'] == 'NOVA_AUTO_RECONSTRUCTED'
