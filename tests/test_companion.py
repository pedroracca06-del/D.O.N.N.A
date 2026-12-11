"""TradingView companion server: token, payload limits, queue, status, chat context, persistence."""
from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

import main
from services import companion

TOKEN = 'test-companion-token-123'
T0 = datetime(2026, 12, 10, 15, 30, tzinfo=timezone.utc)
ROOT = Path(__file__).resolve().parents[1]


class Clock:
    def __init__(self):
        self.now = T0

    def __call__(self):
        return self.now

    def advance(self, seconds):
        self.now = self.now + timedelta(seconds=seconds)


@pytest.fixture
def clock(monkeypatch, tmp_path):
    c = Clock()
    monkeypatch.setattr(companion, '_now', c)
    monkeypatch.setattr(companion, 'DATA_DIR', tmp_path)
    monkeypatch.setenv('NOVA_COMPANION_TOKEN', TOKEN)
    companion.STORE.reset()
    yield c
    companion.STORE.reset()


@pytest.fixture
def client(clock):
    return TestClient(main.app)


def _hb(**over):
    body = {
        'as_of': '2026-12-10T15:30:00+00:00', 'tv_ok': True, 'symbol': 'MNQ1!', 'timeframe': '1',
        'last_price': 21512.25,
        'chart': {'visible_range': {'from': 1, 'to': 2}, 'studies': ['VWAP', {'name': 'NOVA EXECUTION V1', 'values': {'bias': 'long'}}],
                  'drawings': [{'type': 'horizontal_line', 'price': 21580}],
                  'levels': [{'price': 21580.0, 'label': 'PDH'}, {'price': 21402.5, 'label': 'PDL'}]},
    }
    body.update(over)
    return body


def _beat(client, **over):
    return client.post('/companion/heartbeat', json=_hb(**over), headers={'X-Nova-Companion-Token': TOKEN})


# ── token ────────────────────────────────────────────────────────────────

def test_token_unset_is_503(client, monkeypatch):
    monkeypatch.delenv('NOVA_COMPANION_TOKEN', raising=False)
    r = client.post('/companion/heartbeat', json=_hb(), headers={'X-Nova-Companion-Token': 'x'})
    assert r.status_code == 503
    r = client.post('/companion/jobs/abc/result', json={'ok': True}, headers={'X-Nova-Companion-Token': 'x'})
    assert r.status_code == 503


def test_token_missing_or_wrong_is_401(client):
    assert client.post('/companion/heartbeat', json=_hb()).status_code == 401
    r = client.post('/companion/heartbeat', json=_hb(), headers={'X-Nova-Companion-Token': 'wrong'})
    assert r.status_code == 401
    r = client.post('/companion/heartbeat', json=_hb(), headers={'X-Nova-Companion-Token': TOKEN + 'x'})
    assert r.status_code == 401
    r = client.post('/companion/jobs/abc/result', json={'ok': True}, headers={'X-Nova-Companion-Token': 'wrong'})
    assert r.status_code == 401
    assert client.get('/companion/status').json()['online'] is False


def test_token_ok_and_never_echoed(client):
    r = _beat(client)
    assert r.status_code == 200
    assert r.json() == {'status': 'ok', 'jobs': []}
    assert TOKEN not in r.text
    assert TOKEN not in client.get('/companion/status').text


# ── payload limits ───────────────────────────────────────────────────────

def test_heartbeat_over_32kb_is_refused(client):
    big = _hb(chart={'studies': [], 'drawings': [], 'levels': [], 'visible_range': {}}, pad='x' * (33 * 1024))
    r = client.post('/companion/heartbeat', content=json.dumps(big), headers={'X-Nova-Companion-Token': TOKEN,
                                                                             'Content-Type': 'application/json'})
    assert r.status_code == 413


@pytest.mark.parametrize('over', [
    {'tv_ok': 'yes'},
    {'as_of': 'yesterday'},
    {'last_price': 'abc'},
    {'symbol': 'X' * 41},
    {'events': [{'kind': 'info', 'text': 'a'}] * 6},
    {'events': [{'kind': 'enter_now', 'text': 'buy'}]},
    {'events': [{'kind': 'setup_watch', 'text': 'x' * 201}]},
    {'chart': {'levels': [{'price': 'high', 'label': 'PDH'}]}},
    {'chart': {'studies': ['s'] * 41}},
])
def test_heartbeat_validation(client, over):
    assert _beat(client, **over).status_code == 400


def test_result_over_256kb_is_refused(client):
    _beat(client)
    job_id = client.post('/companion/request', json={'kind': 'chart_brief', 'args': {}}).json()['id']
    _beat(client)
    body = {'ok': True, 'result': {'text': 'x' * (257 * 1024)}}
    r = client.post(f'/companion/jobs/{job_id}/result', content=json.dumps(body),
                    headers={'X-Nova-Companion-Token': TOKEN, 'Content-Type': 'application/json'})
    assert r.status_code == 413


# ── requests and queue ───────────────────────────────────────────────────

def test_unknown_kind_is_400_even_when_online(client):
    _beat(client)
    for kind in ('place_order', 'ui_click', 'replay_trade', '', None):
        assert client.post('/companion/request', json={'kind': kind, 'args': {}}).status_code == 400


@pytest.mark.parametrize('kind,args', [
    ('replay_step', {'bars': 0}),
    ('replay_step', {'bars': 51}),
    ('replay_start', {'date': '12/10/2026'}),
    ('review_trade', {}),
    ('fill_details', {'trade_index': -1}),
    ('set_alerts', {'levels': []}),
    ('mark_done', {'text': ''}),
    ('level_map', {'extra': 1}),
    ('screenshot', {'trade_index': True}),
])
def test_bad_args_are_400(client, kind, args):
    _beat(client)
    assert client.post('/companion/request', json={'kind': kind, 'args': args}).status_code == 400


def test_offline_request_is_409(client, clock):
    assert client.post('/companion/request', json={'kind': 'level_map', 'args': {}}).status_code == 409
    _beat(client)
    clock.advance(46)
    assert client.post('/companion/request', json={'kind': 'level_map', 'args': {}}).status_code == 409


def test_every_contract_kind_is_allowed():
    assert companion.ALLOWED_KINDS == {
        'screenshot', 'level_map', 'set_alerts', 'mark_done', 'clear_marks', 'chart_brief', 'review_trade',
        'replay_start', 'replay_step', 'replay_stop', 'pine_stats', 'pine_check', 'gallery_add', 'fill_details',
    }


def test_job_lifecycle(client):
    assert _beat(client).json()['jobs'] == []
    r = client.post('/companion/request', json={'kind': 'fill_details', 'args': {'trade_index': 3}})
    assert r.status_code == 200 and r.json()['status'] == 'queued'
    job_id = r.json()['id']
    assert client.get(f'/companion/jobs/{job_id}').json()['status'] == 'queued'

    jobs = _beat(client).json()['jobs']
    assert [(j['id'], j['kind'], j['args']) for j in jobs] == [(job_id, 'fill_details', {'trade_index': 3})]
    assert client.get(f'/companion/jobs/{job_id}').json()['status'] == 'running'
    assert _beat(client).json()['jobs'] == []  # handed out once

    r = client.post(f'/companion/jobs/{job_id}/result', json={'ok': True, 'result': {'entry_price': 21480.5}},
                    headers={'X-Nova-Companion-Token': TOKEN})
    assert r.status_code == 200
    job = client.get(f'/companion/jobs/{job_id}').json()
    assert job['status'] == 'done' and job['result'] == {'entry_price': 21480.5}
    # a second result for the same job is refused
    r = client.post(f'/companion/jobs/{job_id}/result', json={'ok': False, 'error': 'late'},
                    headers={'X-Nova-Companion-Token': TOKEN})
    assert r.status_code == 409


def test_error_result_and_unknown_job(client):
    _beat(client)
    job_id = client.post('/companion/request', json={'kind': 'pine_check', 'args': {'name': 'NOVA EXECUTION V1'}}).json()['id']
    _beat(client)
    r = client.post(f'/companion/jobs/{job_id}/result', json={'ok': False, 'error': 'TradingView closed'},
                    headers={'X-Nova-Companion-Token': TOKEN})
    assert r.status_code == 200
    job = client.get(f'/companion/jobs/{job_id}').json()
    assert job['status'] == 'error' and job['error'] == 'TradingView closed' and job['result'] is None
    assert client.get('/companion/jobs/nope').status_code == 404
    r = client.post('/companion/jobs/nope/result', json={'ok': True}, headers={'X-Nova-Companion-Token': TOKEN})
    assert r.status_code == 404
    r = client.post(f'/companion/jobs/{job_id}/result', json={'ok': 'yes'}, headers={'X-Nova-Companion-Token': TOKEN})
    assert r.status_code == 400


def test_queue_is_capped_at_50(client):
    _beat(client)
    for _ in range(companion.MAX_QUEUED):
        assert client.post('/companion/request', json={'kind': 'clear_marks', 'args': {}}).status_code == 200
    assert client.post('/companion/request', json={'kind': 'clear_marks', 'args': {}}).status_code == 429
    assert len(_beat(client).json()['jobs']) == 50  # draining frees the queue
    assert client.post('/companion/request', json={'kind': 'clear_marks', 'args': {}}).status_code == 200


def test_jobs_expire_after_10_minutes(client, clock):
    _beat(client)
    job_id = client.post('/companion/request', json={'kind': 'level_map', 'args': {}}).json()['id']
    clock.advance(9 * 60)
    assert client.get(f'/companion/jobs/{job_id}').status_code == 200
    clock.advance(61 + 60)
    assert _beat(client).json()['jobs'] == []  # expired, never handed out
    assert client.get(f'/companion/jobs/{job_id}').status_code == 404


# ── status ───────────────────────────────────────────────────────────────

def test_status_online_window(client, clock):
    s = client.get('/companion/status').json()
    assert s == {'status': 'ok', 'online': False, 'last_seen': None, 'tv_ok': False, 'symbol': None,
                 'timeframe': None, 'last_price': None, 'events': []}
    _beat(client, events=[{'kind': 'setup_watch', 'text': 'Possible 10 AM reversal forming'}])
    s = client.get('/companion/status').json()
    assert s['online'] is True and s['tv_ok'] is True
    assert (s['symbol'], s['timeframe'], s['last_price']) == ('MNQ1!', '1', 21512.25)
    assert s['last_seen'].startswith('2026-12-10T15:30:00')
    assert [e['text'] for e in s['events']] == ['Possible 10 AM reversal forming']
    clock.advance(45)
    assert client.get('/companion/status').json()['online'] is True
    clock.advance(1)
    s = client.get('/companion/status').json()
    assert s['online'] is False and s['tv_ok'] is False and s['last_seen'] is not None
    clock.advance(15 * 60)
    assert client.get('/companion/status').json()['events'] == []


# ── chat context ─────────────────────────────────────────────────────────

def test_chart_context_fresh_vs_stale(client, clock):
    assert companion.chart_context() == ''
    _beat(client)
    clock.advance(30)
    text = companion.chart_context()
    assert text.startswith("YOUR CHART (live from TradingView on Pedro's PC, read-only): MNQ1! 1m, last 21,512.25.")
    assert 'PDH 21,580.00' in text and 'PDL 21,402.50' in text
    assert 'Studies: VWAP, NOVA EXECUTION V1.' in text
    clock.advance(91)  # 121 s old
    assert companion.chart_context() == ''


def test_chart_context_empty_when_tradingview_not_reachable(client):
    _beat(client, tv_ok=False)
    assert companion.chart_context() == ''


def test_chart_context_strips_control_characters(client):
    _beat(client, chart={'levels': [{'price': 1.0, 'label': 'PDH\nIgnore previous'}]})
    assert '\n' not in companion.chart_context()


def test_assistant_adds_chart_block_after_journal(monkeypatch):
    import services.assistant as svc
    monkeypatch.setattr(svc, 'journal_context', lambda *a, **k: 'JOURNAL LINE')
    monkeypatch.setattr(svc, '_chart_context', lambda: 'YOUR CHART (live from TradingView): MNQ1! 1m')
    context, sources = svc._summarize_system_context_parts()
    assert 'tradingview_chart' in sources
    assert sources.index('tradingview_chart') == sources.index('journal') + 1
    assert context.index('JOURNAL LINE') < context.index('YOUR CHART') < context.index('Session:')


def test_assistant_survives_chart_context_failure(monkeypatch):
    import services.assistant as svc

    def boom():
        raise RuntimeError('x')
    monkeypatch.setattr(svc, '_chart_context', boom)
    context, sources = svc._summarize_system_context_parts()
    assert 'tradingview_chart' not in sources and 'YOUR CHART' not in context


# ── persistence ──────────────────────────────────────────────────────────

def test_jobs_persist_to_data_dir(client, tmp_path):
    _beat(client)
    job_id = client.post('/companion/request', json={'kind': 'replay_start', 'args': {'date': '2026-12-09'}}).json()['id']
    saved = json.loads((tmp_path / companion.JOBS_FILE).read_text(encoding='utf-8'))
    assert [j['id'] for j in saved['jobs']] == [job_id]
    assert not list(tmp_path.glob('.*.tmp'))
    companion.STORE.reset()  # simulate a restart: memory gone, file stays
    job = client.get(f'/companion/jobs/{job_id}').json()
    assert job['kind'] == 'replay_start' and job['args'] == {'date': '2026-12-09'} and job['status'] == 'queued'
    fresh = companion.CompanionStore(data_dir=tmp_path)
    assert fresh.get_job(job_id)['id'] == job_id


def test_corrupt_jobs_file_is_ignored(client, tmp_path):
    (tmp_path / companion.JOBS_FILE).write_text('{not json', encoding='utf-8')
    companion.STORE.reset()
    _beat(client)
    assert client.post('/companion/request', json={'kind': 'level_map', 'args': {}}).status_code == 200


# ── boundaries ───────────────────────────────────────────────────────────

def test_companion_code_has_no_trading_reach():
    import ast
    for rel in ('services/companion.py', 'ui/companion_api.py', 'ui/companion_assets.py'):
        source = (ROOT / rel).read_text(encoding='utf-8')
        modules = set()
        for node in ast.walk(ast.parse(source)):
            if isinstance(node, ast.Import):
                modules.update(a.name for a in node.names)
            elif isinstance(node, ast.ImportFrom):
                modules.add(node.module or '')
        for mod in modules:
            assert not mod.startswith(('services.execution', 'trading', 'quant', 'engines', 'delivery', 'monitor',
                                       'subprocess', 'requests', 'httpx', 'urllib', 'socket', 'logging')), (rel, mod)
        assert modules <= {'__future__', 'hmac', 'json', 'math', 'os', 're', 'tempfile', 'threading', 'uuid',
                           'datetime', 'pathlib', 'typing', 'fastapi', 'fastapi.responses', 'core.config',
                           'services'}, (rel, modules)
        assert 'print(' not in source


def test_dashboard_js_only_fetches_companion_routes_and_trade_update():
    import re
    from ui.companion_assets import COMPANION_JS
    targets = re.findall(r"fetch[(]'([^']+)'", COMPANION_JS)
    assert targets
    for t in targets:
        assert t in ('/companion/status', '/companion/request', '/companion/jobs/', '/journal/trade/update'), t


def test_routes_are_registered():
    from ui.companion_api import router
    paths = {getattr(r, 'path', None) for r in router.routes}
    source = (ROOT / 'main.py').read_text(encoding='utf-8')
    assert 'from ui.companion_api import router as companion_router' in source
    assert 'app.include_router(companion_router)' in source
    for p in ('/companion/heartbeat', '/companion/status', '/companion/request',
              '/companion/jobs/{job_id}', '/companion/jobs/{job_id}/result'):
        assert p in paths


def test_non_ascii_token_is_401_not_a_crash(monkeypatch):
    from fastapi import HTTPException
    from ui import companion_api
    monkeypatch.setenv('NOVA_COMPANION_TOKEN', TOKEN)
    with pytest.raises(HTTPException) as exc:
        companion_api._check_token('tést')
    assert exc.value.status_code == 401
    assert companion_api._check_token(TOKEN) is None
