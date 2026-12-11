"""Today page (2026-12-08): structure, honest placeholders, and endpoint boundaries."""
import re

from ui.html import DASHBOARD_HTML
from ui.pages.today import TODAY_HTML
from ui.today_assets import TODAY_CSS, TODAY_JS

_REQUIRED_IDS = (
    'tdDate', 'tdClock', 'tdNowTitle', 'tdNowSub', 'tdNowNext', 'tdBriefBody', 'tdEvents', 'tdDayType',
    'tdGuardState', 'tdGuardStats', 'tdLimLoss', 'tdLimTrades', 'tdLimUsd', 'tdTimeline',
    'tdForm', 'tdSetup', 'tdTicker', 'tdDir', 'tdMode', 'tdEntry', 'tdStop', 'tdTarget', 'tdExit',
    'tdPnl', 'tdOutcome', 'tdNotes', 'tdSave', 'tdMsg',
    # command-center home
    'tdStage', 'tdOrb', 'tdCoreCanvas', 'tdOrbSub', 'tdChips', 'tdVPnl', 'tdVSub', 'tdVGuard', 'tdMPnl', 'tdMSub',
    'tdGaugeNum', 'tdGaugeOf', 'tdGaugeBar', 'tdSpToday', 'tdSpMonth', 'tdStatus', 'tdPause', 'tdSkAll',
    'tdDock', 'tdDockInput', 'tdDockGo',
    'tdMarket', 'tdDirT0', 'tdDirT1', 'tdDirT2', 'tdDirC0', 'tdDirC1', 'tdDirC2',
    'tdSkPlan', 'tdSkCheck', 'tdSkLog', 'tdSkReview', 'tdSkEod', 'tdSkAsk', 'tdVoice', 'tdVoiceNote',
    'tdSkillPanel', 'tdSkillBody',
)


def test_today_is_the_first_tab_and_the_landing_page():
    today = DASHBOARD_HTML.index('<button class="tab-btn active" data-page="today"')
    overview = DASHBOARD_HTML.index('<button class="tab-btn" data-page="dashboard"')
    assert today < overview
    assert 'class="page active" id="page-today"' in DASHBOARD_HTML
    assert 'class="page" id="page-dashboard"' in DASHBOARD_HTML


def test_every_today_dom_id_is_present_once():
    for dom_id in _REQUIRED_IDS:
        assert DASHBOARD_HTML.count(f'id="{dom_id}"') == 1, dom_id


def test_today_reads_only_existing_endpoints_and_never_touches_the_bot():
    targets = set(re.findall(r"""(?:fetch|tdJson|tdPost)\(\s*['"]([^'"?]+)""", TODAY_JS))
    assert targets == {'/morning-brief', '/market/calendar', '/journal/data', '/journal/add',
                       '/journal/workspace', '/journal/workspace/plans', '/journal/workspace/reflections',
                       '/bot/status'}
    for banned in ('/webhook', '/execution', '/risk-engine', 'execute', 'auto_execute', 'broker', '/api/test/purge'):
        assert banned not in TODAY_JS, banned


def test_scoreboard_reads_the_shadow_bot_report_and_is_honest_when_empty_or_stale():
    assert 'id="tdBotBody"' in TODAY_HTML
    assert 'Bot scoreboard' in TODAY_HTML
    assert 'Not connected yet' not in TODAY_HTML
    assert 'No report yet' in TODAY_JS
    assert 'more than 20 minutes old' in TODAY_JS
    assert "tdJson('/bot/status')" in TODAY_JS
    # read-only: the page never POSTs to the bot endpoint
    assert "tdPost('/bot/status'" not in TODAY_JS


def test_ifvg_trade_is_sent_as_a_protocol_label_not_an_unapproved_live_model():
    # The journal rejects unapproved LIVE setup_type values, so IFVG must not travel as setup_type.
    assert "setup_type: (model === 'POWELL_10AM' || model === 'OTE' || model === 'IFVG') ? model : ''" in TODAY_JS
    assert "protocol: model === 'IFVG' ? 'IFVG'" in TODAY_JS


def test_js_has_no_backslashes_because_it_lives_in_a_plain_python_string():
    assert '\\' not in TODAY_JS


def test_today_css_hides_the_legacy_shell_chrome_like_overview_does():
    assert '#page-today.active' in TODAY_CSS


def test_quick_add_posts_to_journal_add(monkeypatch):
    import main
    from fastapi.testclient import TestClient
    saved = {}
    monkeypatch.setattr(main, 'load_journal', lambda: [])
    monkeypatch.setattr(main, 'save_journal', lambda value: saved.update(trades=value))
    monkeypatch.setattr(main, 'compute_journal_stats', lambda value: {'total': len(value)})
    r = TestClient(main.app).post('/journal/add', json={
        'ticker': 'MNQ', 'direction': 'LONG', 'trade_mode': 'LIVE', 'notes': 'why', 'protocol': 'IFVG',
        'setup_type': '', 'realized_pnl': 85, 'stop': 26655.25, 'tp1': 26915.0,
    })
    assert r.status_code == 200, r.text
    t = saved['trades'][-1]
    assert t['protocol'] == 'IFVG' and t['setup_type'] == '' and t['realized_pnl'] == 85.0 and t['outcome'] == 'WIN'


def test_today_adds_no_polling_timers_of_its_own():
    # one-shot setTimeout (focus after scroll) is fine; nothing may poll
    assert 'setInterval(' not in TODAY_JS
    assert DASHBOARD_HTML.count('setInterval(') == 7


def test_home_buttons_have_handlers_and_core_is_a_dependency_free_canvas():
    for dom_id in ('tdSkPlan', 'tdSkCheck', 'tdSkLog', 'tdSkReview', 'tdSkEod', 'tdSkAsk', 'tdSkAll', 'tdVoice', 'tdPause'):
        assert f"on('{dom_id}'" in TODAY_JS, dom_id
    assert 'tdHomeMarket' in DASHBOARD_HTML
    assert 'three.module' not in TODAY_JS and 'import(' not in TODAY_JS
    assert 'requestAnimationFrame(tdNetFrame)' in TODAY_JS
    # the core loop stops when the page is hidden and honours reduced motion
    assert "classList.contains('active')" in TODAY_JS and 'prefers-reduced-motion' in TODAY_JS


def test_home_never_invents_numbers():
    # vitals start as dashes and are only filled from the journal / market data
    for dom_id in ('tdVPnl', 'tdMPnl'):
        assert re.search(rf'id="{dom_id}"[^>]*>—<', TODAY_HTML), dom_id


def test_skills_save_only_to_existing_journal_sections_with_stable_ids():
    # one plan and one reflection per New York date: re-saving updates instead of piling up
    assert "'td-plan-' + n.date" in TODAY_JS and "'td-eod-' + n.date" in TODAY_JS
    assert "tdPost('/journal/workspace/plans'" in TODAY_JS and "tdPost('/journal/workspace/reflections'" in TODAY_JS


def test_pre_trade_check_is_advisory_and_review_is_local():
    # nothing in the skills may block a trade or call a model on its own
    assert 'preventDefault' not in TODAY_JS.split('function tdCheckOpen')[1].split('function tdReviewOpen')[0]
    review = TODAY_JS.split('function tdReviewOpen')[1].split('async function tdEodOpen')[0]
    assert 'fetch(' not in review and 'tdPost(' not in review and 'tdJson(' not in review


def test_voice_hud_shows_an_honest_browser_side_usage_estimate():
    from ui.html import DASHBOARD_HTML as page
    assert page.count('id="voiceUsage"') == 1
    assert 'nova_voice_usage' in page
    assert 'min recorded' in page and 'characters read aloud' in page
    # no dollar figure is invented for the read-aloud voice, only characters
    assert '_VOICE_STT_USD_PER_MIN' in page


def test_today_is_a_full_screen_purple_command_center_with_its_own_page_menu():
    from ui.html import DASHBOARD_HTML as page
    assert page.count('id="tdNav"') == 1
    for target in ('today', 'dashboard', 'journal', 'pipeline', 'news', 'assistant', 'settings'):
        assert f'data-go="{target}"' in page
    # the old sidebar, top bar and ticker are hidden only while Today is the active page
    assert '.app-shell:has(#page-today.active) .sidebar' in page
    # the old warm-metal accent is gone from the assembled page
    for old in ('#c59b51', '#e5c678', '184,134,11', '197,155,81'):
        assert old not in page, old
    # Ultra Black (2026-12-11): the purple accent is neutralised on the assembled page
    assert '#8b5cf6' not in page and 'html,body{background:#000!important}' in page


def test_purple_theme_keeps_warning_and_loss_colours_meaningful():
    from ui.purple_theme import PURPLE_CSS
    for kept in ('--red', '--green', '--yellow', '--amber-text'):
        assert kept + ':' not in PURPLE_CSS


def test_orb_is_interactive_and_reacts_to_voice():
    from ui.html import DASHBOARD_HTML as page
    # drag to spin, hover push, tap to talk
    for needle in ('function tdOrbWire', 'pointerdown', 'pointermove', 'setPointerCapture',
                   "document.getElementById('voiceMic')", 'function tdVoiceOrb', 'function tdVoiceReply'):
        assert needle in page, needle
    # the core scales with the voice level in both directions (you talking, NOVA answering)
    assert "_voiceOrb('listening'" in page and "_voiceOrb('speaking'" in page


def test_voice_stops_by_itself_and_reads_aloud_in_pieces():
    from ui.html import DASHBOARD_HTML as page
    assert 'vad.last - vad.first > 350' in page and 'now - vad.last > 1100' in page
    assert 'function _voiceSplit' in page
    assert 'pieces.map(piece => fetch' in page   # every piece requested at once, first one plays first


def test_floating_voice_panel_is_hidden_on_today_unless_confirming():
    from ui.purple_theme import PURPLE_CSS
    assert '.voice-hud:not(:has(#voiceConfirmCard:not([hidden])))' in PURPLE_CSS


def test_core_is_a_status_instrument_not_decoration():
    from ui.html import DASHBOARD_HTML as page
    for needle in ('function tdBuildNodes', 'function tdNodeLines', 'function tdOrbLine', 'function tdOrbEvents',
                   'TD_R = [', 'id="tdKey"'):
        assert needle in page, needle
    # no random particle field any more: every dot is built from a real trade or news event
    assert 'Math.random' not in page.split('function tdBuildNodes')[1].split('function tdNetStart')[0]
    assert 'function tdNetBuild' not in page
    # core colour follows the user's own rules guard: ok = violet, warn = amber, stop = red
    assert "gc === 'warn' ? '240,180,70'" in page and "gc === 'stop'" in page
    # the line under NOVA is built from data already on the page, never invented
    assert 'losses' in page and "' in ' + d + ' min'" in page
    # crisp rendering: glow sprites are built once and cached, never a gradient per frame
    assert 'createRadialGradient' not in page.split('function tdNetFrame')[1].split('function tdNetStart')[0]
    assert 'function tdSprite' in page and 'function tdGalaxy' in page
    # hover reads a dot, a click opens it
    assert "hv.nd.kind === 'trade'" in page and "switchJournalView('trades')" in page


def test_mic_button_in_the_ask_bar_starts_and_stops_voice():
    from ui.html import DASHBOARD_HTML as page
    dock = page.split('id="tdDock"')[1].split('</form>')[0]
    assert 'id="tdVoice"' in dock and 'class="hud-mic"' in dock and 'aria-pressed="false"' in dock
    assert "on('tdVoice'" in TODAY_JS and "document.getElementById('voiceMic')" in TODAY_JS
    # listening is shown on the button itself and announced; no shortcut hint is shown any more
    assert "btn.setAttribute('data-state', mode)" in TODAY_JS and "'Stop listening'" in TODAY_JS
    assert 'Ctrl+Shift+Space also works' not in page and 'Start voice</button>' not in page
