"""Stats tab: routes, Pine generator, Log Trade tags, and the shipped renderer."""
import json
import shutil
import subprocess

import pytest
from fastapi.testclient import TestClient

import main
import ui.stats_api as stats_api
from services.journal_pine import pine_string, stats_to_pine
from services.journal_stats import compute_journal_stats
from ui.html import DASHBOARD_HTML as PAGE
from ui.journal_stats_assets import STATS_CSS, STATS_JS
from ui.pages.journal import JOURNAL_HTML, JOURNAL_MODALS_HTML
from ui.scripts import DASHBOARD_SCRIPT


def _trade(pnl, setup='IFVG', **extra):
    row = {'ticker': 'MNQ', 'trade_mode': 'LIVE', 'setup_type': setup, 'realized_pnl': pnl,
           'outcome': 'WIN' if pnl > 0 else ('LOSS' if pnl < 0 else 'BREAKEVEN'),
           'trade_date': '2026-12-08', 'entry_time': '10:05'}
    row.update(extra)
    return row


SAMPLE = ([_trade(120, 'POWELL_10AM', confluence_tags=['LIQUIDITY_SWEEP'], target_reached='T1')]
          + [_trade(-80, 'IFVG', confluence_tags=['IFVG', 'FVG'], stop_protection='SWEEP_POINT')] * 6
          + [_trade(60, 'OTE', confluence_tags=['OTE_ZONE', 'HTF_FVG'], target_reached='T2', news_day=True)] * 7
          + [_trade(-10, '', behavioral_flags=['FOMO'])] * 2
          + [_trade(40, 'IFVG', trade_mode='PAPER')])


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setattr(stats_api, 'load_journal', lambda: [dict(t) for t in SAMPLE])
    return TestClient(main.app)


# ── routes ──

def test_stats_route_default_live(client):
    r = client.get('/journal/stats')
    assert r.status_code == 200
    d = r.json()
    assert d['status'] == 'ok' and d['book'] == 'LIVE' and d['n_closed'] == 16 and d['min_n'] == 20
    for key in ('setups', 'untagged', 'by_time', 'by_weekday', 'news', 'behaviour', 'confluences',
                'targets', 'protected_stop', 'as_of'):
        assert key in d
    assert [s['code'] for s in d['setups']][:3] == ['POWELL_10AM', 'IFVG', 'OTE']
    assert d['untagged']['n'] == 2


def test_stats_route_paper_and_bad_book(client):
    assert client.get('/journal/stats?book=paper').json()['n_closed'] == 1
    r = client.get('/journal/stats?book=DEMO')
    assert r.status_code == 400


def test_pine_route_is_display_only(client):
    r = client.get('/journal/stats/pine')
    assert r.status_code == 200 and r.headers['content-type'].startswith('text/plain')
    src = r.text
    assert src.startswith('//@version=6')
    assert 'indicator("NOVA Stats"' in src and 'table.new(position.top_right' in src
    assert 'NOVA Stats · as of ' in src and '· LIVE"' in src
    for banned in ('request.security', 'strategy', 'alert', 'order.', 'strategy.entry'):
        assert banned not in src.lower(), banned
    assert client.get('/journal/stats/pine?book=nope').status_code == 400


def test_pine_escapes_labels_and_caps_rows():
    assert pine_string('say "hi" \\ now') == '"say \\"hi\\" \\\\ now"'
    stats = compute_journal_stats([_trade(10, setup=f'S{i}') for i in range(20)])
    next(c for c in stats['setups'] if c['n'])['label'] = 'Evil "quote" label'
    src = stats_to_pine(stats)
    assert 'Evil \\"quote\\" label' in src
    rows = {int(line.split(',')[2]) for line in src.splitlines() if line.strip().startswith('table.cell(')}
    assert max(rows) <= 13 and len(rows) <= 14
    assert 'table.new(position.top_right, 4, 14' in src


def test_pine_header_date_and_book():
    stats = compute_journal_stats([], book='PAPER', today='2026-12-10T15:00:00+00:00')
    src = stats_to_pine(stats)
    assert '"NOVA Stats · as of 2026-12-10 · PAPER"' in src
    assert 'No closed trades with a setup yet' in src


# ── /journal/add and /journal/trade/update ──

def _main_client(monkeypatch, trades, calendar=None):
    monkeypatch.setattr(main, 'load_journal', lambda: trades)
    monkeypatch.setattr(main, 'save_journal', lambda value: None)
    monkeypatch.setattr(main, 'load_risk_state', lambda: {})
    monkeypatch.setattr(main, 'build_harvey_payload', lambda: {})
    monkeypatch.setattr(main, 'compute_journal_stats', lambda value: {'total': len(value)})
    monkeypatch.setattr(main, 'get_calendar_payload',
                        calendar or (lambda **_: {'status': 'none', 'items': [], 'sources': []}))
    return TestClient(main.app)


def _add_body(**extra):
    body = {'ticker': 'MNQ', 'direction': 'LONG', 'outcome': 'WIN', 'realized_pnl': 50,
            'trade_mode': 'LIVE', 'setup_type': 'IFVG', 'trade_date': '2026-12-09', 'trade_date_explicit': True}
    body.update(extra)
    return body


def test_add_stores_validated_tags(monkeypatch):
    trades = []
    r = _main_client(monkeypatch, trades).post('/journal/add', json=_add_body(
        confluence_tags=['liquidity_sweep', 'FVG', 'FVG', 'MADE_UP'], target_reached='t1', stop_protection='SWEEP_POINT'))
    assert r.status_code == 200
    t = trades[0]
    assert t['confluence_tags'] == ['LIQUIDITY_SWEEP', 'FVG']
    assert t['target_reached'] == 'T1' and t['stop_protection'] == 'SWEEP_POINT'
    assert 'news_day' not in t  # the calendar could not answer


def test_add_without_tags_leaves_them_absent(monkeypatch):
    trades = []
    r = _main_client(monkeypatch, trades).post('/journal/add', json=_add_body(
        confluence_tags=[], target_reached='', stop_protection=None))
    assert r.status_code == 200
    for key in ('confluence_tags', 'target_reached', 'stop_protection'):
        assert key not in trades[0]


def test_add_rejects_unknown_enum(monkeypatch):
    c = _main_client(monkeypatch, [])
    assert c.post('/journal/add', json=_add_body(target_reached='T9')).status_code == 400
    assert c.post('/journal/add', json=_add_body(stop_protection='VIBES')).status_code == 400


def test_add_sets_news_day_from_cached_calendar(monkeypatch):
    calls = []

    def calendar(**kwargs):
        calls.append(kwargs)
        return {'status': 'ok', 'sources': [{'name': 'BLS', 'status': 'ok'}],
                'items': [{'importance': 'high', 'time_et': '2026-12-09T08:30:00-05:00', 'title': 'CPI'}]}
    trades = []
    r = _main_client(monkeypatch, trades, calendar).post('/journal/add', json=_add_body())
    assert r.status_code == 200 and trades[0]['news_day'] is True and calls


def test_add_survives_a_broken_calendar(monkeypatch):
    def calendar(**_):
        raise RuntimeError('cache corrupt')
    trades = []
    r = _main_client(monkeypatch, trades, calendar).post('/journal/add', json=_add_body())
    assert r.status_code == 200 and 'news_day' not in trades[0]


def test_update_sets_clears_and_keeps_tags(monkeypatch):
    trades = [{'ticker': 'MNQ', 'outcome': 'WIN', 'realized_pnl': 10, 'trade_mode': 'LIVE', 'setup_type': 'OTE',
               'confluence_tags': ['OTE_ZONE'], 'target_reached': 'T2', 'stop_protection': 'FVG', 'news_day': False}]
    c = _main_client(monkeypatch, trades)
    assert c.post('/journal/trade/update', json={'index': 0, 'notes': 'x'}).status_code == 200
    assert trades[0]['confluence_tags'] == ['OTE_ZONE'] and trades[0]['target_reached'] == 'T2'
    r = c.post('/journal/trade/update', json={'index': 0, 'confluence_tags': ['HTF_FVG', 'nope'],
                                               'target_reached': '', 'stop_protection': 'swing'})
    assert r.status_code == 200
    t = trades[0]
    assert t['confluence_tags'] == ['HTF_FVG'] and 'target_reached' not in t and t['stop_protection'] == 'SWING'
    assert t['news_day'] is False  # edits never touch the server-set news flag
    assert c.post('/journal/trade/update', json={'index': 0, 'target_reached': 'T4'}).status_code == 400
    c.post('/journal/trade/update', json={'index': 0, 'confluence_tags': []})
    assert 'confluence_tags' not in trades[0]


# ── Log Trade form ──

def test_form_has_the_three_chip_groups_before_more_details():
    head = JOURNAL_MODALS_HTML.split('id="jMoreDetails"')[0]
    assert head.index('id="jRealizedPnl"') < head.index('id="jWhyBlock"')
    for box in ('jConfluenceChips', 'jStopProtChips', 'jTargetChips'):
        assert f'id="{box}"' in head
    for label in ('Liquidity sweep', 'FVG', 'Inverse FVG', 'Premium/discount', 'OTE zone', 'HTF FVG',
                  'Session high/low', 'PDH/PDL', 'Key open', 'SMT', 'Displacement',
                  'Sweep point', 'OTE range', 'HTF level', 'Swing', 'Stopped', 'T1', 'T2', 'T3', 'Manual exit'):
        assert f'>{label}</button>' in head, label
    from services.journal_stats import CONFLUENCE_CODES, STOP_PROTECTION_CODES, TARGET_CODES
    conf = head.split('id="jConfluenceChips"')[1].split('</div>')[0]
    assert [c for c in CONFLUENCE_CODES if f'data-tag="{c}"' in conf] == list(CONFLUENCE_CODES)
    stop = head.split('id="jStopProtChips"')[1].split('</div>')[0]
    assert all(f'data-tag="{c}"' in stop for c in STOP_PROTECTION_CODES)
    tgt = head.split('id="jTargetChips"')[1].split('</div>')[0]
    assert all(f'data-tag="{c}"' in tgt for c in TARGET_CODES)
    # the free-text confluences field is untouched
    assert 'id="jConfluences"' in JOURNAL_MODALS_HTML


def test_save_edit_reset_and_event_are_wired():
    s = DASHBOARD_SCRIPT
    assert "payload.confluence_tags = jqTagValues('jConfluenceChips');" in s
    assert "payload.stop_protection = jqTagValues('jStopProtChips')[0] || '';" in s
    assert "payload.target_reached  = jqTagValues('jTargetChips')[0] || '';" in s
    edit = s[s.index('function editTrade('):s.index('function switchJTab(')]
    assert "jqSetTags('jConfluenceChips', t.confluence_tags || [])" in edit
    assert "jqSetTags('jTargetChips', t.target_reached || [])" in edit
    assert "jqSetTags('jStopProtChips', t.stop_protection || [])" in edit
    save = s[s.index("document.getElementById('jSubmitBtn').addEventListener"):]
    assert 'jqResetTags();' in save
    assert ("window.dispatchEvent(new CustomEvent('nova:trade-logged', "
            "{detail: {index: data.index, editing: wasEditing}}));") in save
    assert save.index('const wasEditing') < save.index("nova:trade-logged")
    # the payload literal itself is unchanged (an edit never sends trade_checklist)
    assert 'trade_management, risk_checklist};' in PAGE


# ── Stats tab shell ──

def test_stats_tab_follows_trade_log_and_switches():
    tabs = JOURNAL_HTML.split('class="jn-work-tabs"')[1].split('</div>')[0]
    # Simplify (2026-12-10): the visible tabs are Trade Log, Stats, Notes.
    assert tabs.index('data-jview="trades"') < tabs.index('data-jview="stats"') < tabs.index('data-jview="notes"')
    assert 'id="jWorkView-stats"' in JOURNAL_HTML and 'id="jStatsTvBtn"' in JOURNAL_HTML
    assert "'trades','stats'," in DASHBOARD_SCRIPT
    assert "if (next === 'stats' && typeof jstOpen === 'function') jstOpen();" in DASHBOARD_SCRIPT


def test_page_invariants_hold():
    assert PAGE.count('<nav') == 1
    assert PAGE.count('setInterval(') == 7
    from ui.ultra_black import ultra_black as _ub  # the page is shown in the Ultra Black look
    assert _ub(STATS_JS) in PAGE and _ub(STATS_CSS) in PAGE
    assert 'setInterval' not in STATS_JS


def test_no_backslashes_in_the_new_js():
    assert '\\' not in STATS_JS
    assert '\\' not in STATS_CSS
    start = DASHBOARD_SCRIPT.index('const _JQ_TAG_BOXES')
    end = DASHBOARD_SCRIPT.index('function jnModelLabel(')
    assert '\\' not in DASHBOARD_SCRIPT[start:end]


def test_stats_js_talks_only_to_its_endpoints():
    assert "fetch('/journal/stats?book=' + encodeURIComponent(_jstBook)" in STATS_JS
    assert "fetch('/companion/request'" in STATS_JS and "kind: 'pine_stats'" in STATS_JS
    assert 'TradingView companion is offline' in STATS_JS
    assert "window.addEventListener('nova:trade-logged'" in STATS_JS


# ── shipped renderer, executed in node ──

_NODE_STUB = '''
const document = {getElementById: () => null, querySelectorAll: () => []};
const window = {addEventListener: () => {}};
'''


def _render(stats):
    script = _NODE_STUB + STATS_JS + '\nprocess.stdout.write(JSON.stringify({html: jstRenderHTML(DATA), meta: jstMetaText(DATA)}));'
    script = script.replace('jstRenderHTML(DATA)', 'jstRenderHTML(' + json.dumps(stats) + ')')
    script = script.replace('jstMetaText(DATA)', 'jstMetaText(' + json.dumps(stats) + ')')
    # A file, not `node -e`: Windows caps a command line at ~32 KB and this script is larger.
    import tempfile, os
    fd, path = tempfile.mkstemp(suffix='.js')
    try:
        with os.fdopen(fd, 'w', encoding='utf-8') as fh:
            fh.write(script)
        out = subprocess.run([shutil.which('node') or 'node', path], capture_output=True, text=True, timeout=30, encoding='utf-8')
    finally:
        os.unlink(path)
    assert out.returncode == 0, out.stderr
    return json.loads(out.stdout)


needs_node = pytest.mark.skipif(shutil.which('node') is None, reason='node is not available')


@needs_node
def test_renderer_populated():
    stats = compute_journal_stats(SAMPLE)
    res = _render(stats)
    html = res['html']
    for text in ('Setup scorecard', '10 AM reversal', 'IFVG', 'OTE', 'No setup tagged', 'When it works',
                 'Your behaviour', 'Confluences', 'Targets reached', 'Stop protection',
                 'Mechanical rule · H-011 backtest', 'per 1 MNQ after costs', 'Not enough yet',
                 'n=1, too few', 'Not enough trades yet (6 of 20)', '95% range of avg'):
        assert text in html, text
    assert 'NaN' not in html and 'undefined' not in html and 'null' not in html
    assert 'Live book · 16 closed trades' in res['meta']
    # small samples are faded
    assert 'jst-row few' in html


@needs_node
def test_renderer_empty_and_untagged_states():
    empty = _render(compute_journal_stats([]))['html']
    assert 'Log trades with a setup tag to fill this in.' in empty
    untagged_only = _render(compute_journal_stats([_trade(10, '')] * 3))['html']
    assert 'Log trades with a setup tag to fill this in.' in untagged_only
    assert 'Setup scorecard' in untagged_only
    assert 'Pick &ldquo;Why this trade&rdquo; chips' in untagged_only
    bad = _render({'status': 'error'})['html']
    assert 'Stats could not be read.' in bad


@needs_node
def test_renderer_shows_verdicts_once_there_are_enough_trades():
    trades = [_trade(100 + i, 'OTE') for i in range(20)] + [_trade(-100 - i, 'IFVG') for i in range(20)]
    html = _render(compute_journal_stats(trades))['html']
    assert 'Making money' in html and 'Losing money' in html
    assert 'jst-verdict pos' in html and 'jst-verdict neg' in html
