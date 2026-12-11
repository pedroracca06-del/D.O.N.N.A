"""TradingView companion, dashboard side: markup, hooks, and the UI invariants the repo pins."""
from __future__ import annotations

import re

from services.companion import ALLOWED_KINDS
from ui.companion_assets import COMPANION_CSS, COMPANION_JS
from ui.html import DASHBOARD_HTML
from ui.pages.today import TODAY_HTML
from ui.today_assets import TODAY_JS

CARD_IDS = ('tdTv', 'tdTvLine', 'tdTvNote', 'tdTvOut', 'tdTvLevels', 'tdTvAlerts', 'tdTvBrief', 'tdTvClear',
            'tdTvStats', 'tdTvCheck', 'tdTvReplayBtn', 'tdTvReplay', 'tdTvDate')


def test_today_card_markup_ids_once():
    for i in CARD_IDS:
        assert TODAY_HTML.count(f'id="{i}"') == 1, i
        assert DASHBOARD_HTML.count(f'id="{i}"') == 1, i


def test_card_sits_in_the_skills_column_after_skills():
    right = TODAY_HTML.index('hud-col hud-right')
    assert right < TODAY_HTML.index('id="tdSkAll"') < TODAY_HTML.index('id="tdTv"') < TODAY_HTML.index('class="hud-dock"')


def test_card_buttons_only_ask_for_allowed_kinds():
    kinds = set(re.findall(r'data-cp="([a-z_]+)"', TODAY_HTML))
    assert kinds - {'replay'} <= ALLOWED_KINDS
    assert {'level_map', 'set_alerts', 'chart_brief', 'clear_marks', 'pine_stats', 'pine_check',
            'replay_start', 'replay_step', 'replay_stop'} <= kinds
    for k in re.findall(r"data-cpj=\"([a-z_]+)\"|b[(]'([a-z_]+)'", COMPANION_JS):
        kind = k[0] or k[1]
        assert kind in ALLOWED_KINDS or kind == 'use_fill', kind
    assert 'Nothing is traded' in TODAY_HTML


def test_buttons_start_disabled_until_the_companion_is_online():
    block = TODAY_HTML[TODAY_HTML.index('id="tdTv"'):TODAY_HTML.index('id="tdTvOut"')]
    buttons = re.findall(r'<button[^>]*>', block)
    assert buttons and all('disabled' in b for b in buttons)


def test_assets_are_included_once():
    from ui.ultra_black import ultra_black as _ub  # the page is shown in the Ultra Black look
    assert DASHBOARD_HTML.count(_ub(COMPANION_JS)) == 1
    assert DASHBOARD_HTML.count(_ub(COMPANION_CSS).replace('html,body{background:#000!important}\n', '')) == 1
    assert DASHBOARD_HTML.index(_ub(TODAY_JS)) < DASHBOARD_HTML.index(_ub(COMPANION_JS))


def test_no_backslashes_in_companion_js_or_css():
    assert '\\' not in COMPANION_JS
    assert '\\' not in COMPANION_CSS


def test_no_new_interval_and_one_nav():
    assert 'setInterval(' not in COMPANION_JS
    assert DASHBOARD_HTML.count('setInterval(') == 7
    assert DASHBOARD_HTML.count('<nav') == 1


def test_status_hooks_into_today_minimally():
    status_fn = TODAY_JS[TODAY_JS.index('function tdStatusLine('):]
    status_fn = status_fn[:status_fn.index('\n}\n')]
    assert "typeof cpChip === 'function' ? cpChip() : ''" in status_fn
    refresh = TODAY_JS[TODAY_JS.index('async function refreshToday('):]
    refresh = refresh[:refresh.index('\n}\n')]
    assert refresh.count('cpTodayRefresh') == 2  # one guarded call
    assert 'TradingView' in COMPANION_JS and "'/companion/status'" in COMPANION_JS


def test_jobs_poll_with_settimeout_for_at_most_30s():
    wait = COMPANION_JS[COMPANION_JS.index('function cpWait('):COMPANION_JS.index('async function cpRun(')]
    assert 'setTimeout(step, 1000)' in wait and '30000' in wait
    assert "'/companion/jobs/'" in wait


def test_auto_screenshot_and_guard_mark():
    assert "addEventListener('nova:trade-logged', cpOnTradeLogged)" in COMPANION_JS
    on = COMPANION_JS[COMPANION_JS.index('function cpOnTradeLogged('):COMPANION_JS.index('function cpGuardCheck(')]
    assert "d.editing" in on and "'screenshot'" in on and 'cpReady()' in on
    guard = COMPANION_JS[COMPANION_JS.index('function cpGuardCheck('):COMPANION_JS.index('function cpJournalIndex(')]
    assert "g.cls !== 'stop'" in guard and "'cp_done_mark_' + cpToday()" in guard
    assert "NOVA: loss limit reached - done for the day" in guard


def test_journal_review_row_and_fill_needs_a_click():
    assert "getElementById('jnReviewInner')" in COMPANION_JS and 'MutationObserver' in COMPANION_JS
    for label in ('Grab screenshot', 'Fill prices from chart', 'Review with chart', 'Add to setup gallery', 'Use these'):
        assert label in COMPANION_JS
    # the journal is only written from the "Use these" click handler
    assert COMPANION_JS.count("'/journal/trade/update'") == 1
    use = COMPANION_JS[COMPANION_JS.index('async function cpUseFill('):COMPANION_JS.index('function cpJournalWire(')]
    assert "'/journal/trade/update'" in use and 'entry_price' in use and 'exit_price' in use
    assert 'realized_pnl' not in use


def test_levels_go_to_the_premarket_plan_and_chat_goes_through_tdask():
    assert "getElementById('jPlanLevels')" in COMPANION_JS
    assert "fetch('/assistant/chat'" not in COMPANION_JS
    assert 'tdAsk(q, true)' in COMPANION_JS
    assert "name: 'NOVA EXECUTION V1'" in COMPANION_JS


def test_chat_context_label():
    from ui.scripts import DASHBOARD_SCRIPT
    assert "tradingview_chart: 'Your TradingView chart'" in DASHBOARD_SCRIPT
