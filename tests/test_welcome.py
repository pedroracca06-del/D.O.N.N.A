"""The entrance: hyperspace jump + 'Good afternoon, Pedro' (Pedro, 2026-12-10)."""
from ui.html import DASHBOARD_HTML as PAGE
from ui.welcome import WELCOME_CSS, WELCOME_JS


def test_entrance_is_on_the_page_and_skippable():
    assert PAGE.count('id="nvWarp"') == 1 and 'id="nvHelloText"' in PAGE
    assert "addEventListener('click', nvWarpEnd)" in WELCOME_JS and "addEventListener('keydown'" in WELCOME_JS


def test_greets_pedro_and_respects_reduced_motion():
    assert ', Pedro' in WELCOME_JS and 'prefers-reduced-motion' in WELCOME_JS and 'prefers-reduced-motion' in WELCOME_CSS


def test_full_jump_once_per_session_short_warp_on_page_switch():
    assert "sessionStorage.getItem('nv_welcomed')" in WELCOME_JS and "nvWarpStart(seen ? 'short' : 'full')" in WELCOME_JS
    assert ".tab-btn[data-page]" in WELCOME_JS


def test_no_timers_no_backslashes():
    assert 'setInterval(' not in WELCOME_JS and chr(92) not in WELCOME_JS
    assert PAGE.count('setInterval(') == 7 and PAGE.count('<nav') == 1
