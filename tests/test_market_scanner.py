"""Packet Q scanner contract, budget, schedule, and safe disabled paths."""
from __future__ import annotations

import json
import asyncio
from datetime import datetime
from zoneinfo import ZoneInfo

import pytest


NY = ZoneInfo('America/New_York')


def _valid_scan() -> dict:
    return {
        'as_of': '2026-12-03T08:41:00-05:00',
        'headline': 'Semiconductors lead while traders await the next official macro release.',
        'regime_read': {'bias': 'mixed', 'confidence': 'medium', 'why': 'Leadership is narrow.'},
        'movers': [
            {
                'ticker': 'NVDA', 'move_note': 'Leading NQ', 'catalyst': 'Company update',
                'direction': 'up', 'nq_relevance': 'high',
                'sources': ['https://www.reuters.com/markets/example'],
            }
        ],
        'themes': [
            {'title': 'Rates', 'summary': 'Yields remain the main macro sensitivity.',
             'sources': ['https://www.federalreserve.gov/example']}
        ],
        'watch_next': [{'time_et': '10:00 ET', 'event': 'Official release', 'why': 'May move rates.'}],
    }


def test_scanner_json_validation_accepts_contract_and_drops_unsourced_entries():
    from intelligence.prompts.market_scanner import parse_response

    payload = _valid_scan()
    payload['movers'].append({
        'ticker': 'AMD', 'move_note': 'Unknown', 'catalyst': 'Unknown', 'direction': 'mixed',
        'nq_relevance': 'medium', 'sources': [],
    })
    payload['themes'].append({'title': 'Rumor', 'summary': 'Unverified', 'sources': []})

    parsed = parse_response(json.dumps(payload))

    assert parsed['headline'] == payload['headline']
    assert [m['ticker'] for m in parsed['movers']] == ['NVDA']
    assert [t['title'] for t in parsed['themes']] == ['Rates']


@pytest.mark.parametrize('mutation', [
    lambda p: p.pop('regime_read'),
    lambda p: p['regime_read'].__setitem__('bias', 'long'),
    lambda p: p.__setitem__('movers', 'not-a-list'),
])
def test_scanner_json_validation_rejects_invalid_output(mutation):
    from intelligence.prompts.market_scanner import parse_response

    payload = _valid_scan()
    mutation(payload)
    with pytest.raises(ValueError):
        parse_response(json.dumps(payload))


def test_scanner_budget_is_separate_and_enforces_request_and_cost_caps(tmp_path):
    from intelligence.scanner_budget import BudgetExceeded, ScannerBudgetLedger

    ledger_path = tmp_path / 'scanner-budget.json'
    ledger = ScannerBudgetLedger(ledger_path, daily_cost_limit=0.10, daily_request_limit=2)
    first = ledger.reserve(0.04, now=datetime(2026, 12, 3, 9, tzinfo=NY))
    ledger.settle(first, 0.03, now=datetime(2026, 12, 3, 9, 1, tzinfo=NY))
    second = ledger.reserve(0.04, now=datetime(2026, 12, 3, 12, tzinfo=NY))
    ledger.settle(second, 0.04, now=datetime(2026, 12, 3, 12, 1, tzinfo=NY))

    with pytest.raises(BudgetExceeded):
        ledger.reserve(0.01, now=datetime(2026, 12, 3, 15, tzinfo=NY))

    state = ledger.snapshot(now=datetime(2026, 12, 3, 15, tzinfo=NY))
    assert state == {'date': '2026-12-03', 'request_count': 2, 'spent_usd': 0.07,
                     'reserved_count': 0, 'reserved_usd': 0.0}
    assert ledger_path.name == 'scanner-budget.json'
    assert 'nova_intelligence_budget' not in str(ledger_path)


def test_scanner_budget_resets_on_new_york_day(tmp_path):
    from intelligence.scanner_budget import ScannerBudgetLedger

    ledger = ScannerBudgetLedger(tmp_path / 'scanner-budget.json', 1.0, 4)
    reservation = ledger.reserve(0.10, now=datetime(2026, 12, 3, 23, 59, tzinfo=NY))
    ledger.settle(reservation, 0.08, now=datetime(2026, 12, 3, 23, 59, tzinfo=NY))
    assert ledger.snapshot(now=datetime(2026, 12, 4, 0, 1, tzinfo=NY))['spent_usd'] == 0.0


def test_schedule_slots_survive_restart_and_skip_weekends():
    from intelligence.market_scanner import due_slot, next_run_et

    completed = {'date': '2026-12-03', 'slots': ['08:40']}
    assert due_slot(datetime(2026, 12, 3, 8, 45, tzinfo=NY), completed) is None
    assert due_slot(datetime(2026, 12, 3, 12, 35, tzinfo=NY), completed) == '12:30'
    assert due_slot(datetime(2026, 12, 5, 12, 35, tzinfo=NY), {'date': '2026-12-05', 'slots': []}) is None
    assert next_run_et(datetime(2026, 12, 4, 16, 0, tzinfo=NY), {'date': '2026-12-04', 'slots': []}).startswith('2026-12-07T08:40')


def test_scanner_not_configured_and_manual_rate_limit_are_safe(monkeypatch, tmp_path):
    from intelligence import market_scanner

    monkeypatch.setattr(market_scanner, 'XAI_API_KEY', '')
    monkeypatch.setattr(market_scanner, 'SCAN_FILE', tmp_path / 'market_scan.json')
    monkeypatch.setattr(market_scanner, 'HISTORY_FILE', tmp_path / 'market_scan_history.jsonl')
    monkeypatch.setattr(market_scanner, 'BUDGET_FILE', tmp_path / 'scanner_budget.json')
    monkeypatch.setattr(market_scanner, 'SLOTS_FILE', tmp_path / 'scanner_slots.json')

    status = market_scanner.get_status(now=datetime(2026, 12, 3, 9, tzinfo=NY))
    assert status['status'] == 'not_configured'
    assert status['scan'] is None
    assert 'key' not in json.dumps(status).lower()

    assert market_scanner.claim_manual_run(datetime(2026, 12, 3, 9, tzinfo=NY)) is True
    assert market_scanner.claim_manual_run(datetime(2026, 12, 3, 9, 9, tzinfo=NY)) is False
    assert market_scanner.claim_manual_run(datetime(2026, 12, 3, 9, 10, tzinfo=NY)) is True


def test_manual_scan_post_enforces_ten_minute_rate_limit(monkeypatch):
    import main
    from fastapi import HTTPException

    monkeypatch.setattr(main, 'get_market_scan_status', lambda: {'status': 'ok'})
    monkeypatch.setattr(main, 'claim_market_scan_run', lambda: False)
    with pytest.raises(HTTPException) as exc:
        asyncio.run(main.market_scan_run_endpoint())
    assert exc.value.status_code == 429


def test_xai_adapter_never_returns_or_logs_api_key(monkeypatch, capsys):
    from intelligence.providers.xai_adapter import XAIAdapter

    secret = 'xai-secret-value-that-must-not-leak'
    captured = {}

    class Response:
        status_code = 200
        ok = True

        @staticmethod
        def json():
            return {
                'model': 'grok-4.20-0309-non-reasoning',
                'output': [{'type': 'message', 'content': [{'type': 'output_text', 'text': '{}'}]}],
                'usage': {'input_tokens': 10, 'output_tokens': 2},
            }

    def fake_post(url, **kwargs):
        captured.update(kwargs)
        return Response()

    monkeypatch.setenv('XAI_API_KEY', secret)
    monkeypatch.setattr('intelligence.providers.xai_adapter.requests.post', fake_post)
    result = XAIAdapter().call('SCAN_DATE_ET: 2026-12-03\nscan', 100, 5)

    assert secret in captured['headers']['Authorization']
    assert secret not in repr(result)
    output = capsys.readouterr()
    assert secret not in output.out + output.err


def test_holidays_skip_scheduled_scans():
    from datetime import datetime
    from intelligence import market_scanner as ms
    christmas = datetime(2026, 12, 25, 8, 45, tzinfo=ms.NY_TZ)
    assert ms.due_slot(christmas, {'date': '2026-12-25', 'slots': []}) is None
    nxt = ms.next_run_et(datetime(2026, 12, 24, 16, 0, tzinfo=ms.NY_TZ), {'date': '2026-12-24', 'slots': []})
    assert nxt.startswith('2026-12-28T08:40')


def test_manual_run_never_takes_a_scheduled_scan(monkeypatch):
    from datetime import datetime
    from intelligence import market_scanner as ms

    class FakeLedger:
        def __init__(self, used): self.used = used
        def snapshot(self, now=None): return {'spent_usd': 0.0, 'request_count': self.used}

    monkeypatch.setattr(ms.config, 'NOVA_SCANNER_DAILY_REQUEST_LIMIT', 4)
    monkeypatch.setattr(ms, '_read_json', lambda path, default: {'date': '2026-12-03', 'slots': []})
    before_open = datetime(2026, 12, 3, 7, 0, tzinfo=ms.NY_TZ)
    monkeypatch.setattr(ms, '_ledger', lambda: FakeLedger(0))
    assert ms.manual_run_allowed(before_open) is True   # 0 used + 3 still scheduled < 4
    monkeypatch.setattr(ms, '_ledger', lambda: FakeLedger(1))
    assert ms.manual_run_allowed(before_open) is False  # 1 used + 3 still scheduled = 4


def test_scanner_parser_accepts_real_world_wrapping_and_trims_long_text():
    from intelligence.prompts.market_scanner import parse_response

    payload = _valid_scan()
    payload['headline'] = 'x' * 300
    payload['extra_note'] = 'ignored'
    fenced = '```json\n' + json.dumps(payload) + '\n```'
    parsed = parse_response('Here is the scan:\n' + fenced)
    assert len(parsed['headline']) <= 140
    assert 'extra_note' not in parsed
    with pytest.raises(ValueError):
        parse_response('{"as_of": "2026-12-03T09:00:00-05:00", "headline": "cut')


def test_failure_reason_names_http_status_and_xai_message():
    from intelligence import market_scanner as ms
    from intelligence.providers.xai_adapter import _provider_error

    err = _provider_error('status_error_permanent', http_status=400, detail='Argument not supported: max_tool_calls')
    reason = ms._failure_reason(err)
    assert 'HTTP 400' in reason and 'max_tool_calls' in reason
