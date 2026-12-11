"""Every page wears the Today frame (Pedro, 2026-12-10: "Like Today, everywhere")."""
from ui.html import DASHBOARD_HTML as PAGE
from ui.nova_frame import FRAME_CSS, FRAME_JS


def test_frame_header_is_on_the_page_once_with_menu_and_clock():
    assert PAGE.count('id="novaFrame"') == 1
    for needle in ('id="nfNav"', 'id="nfClock"', 'id="nfDate"', 'id="nfPage"', 'data-go="journal"'):
        assert needle in PAGE


def test_old_shell_is_hidden_everywhere_and_today_keeps_its_own_header():
    assert '.app-shell .sidebar' in FRAME_CSS and 'display:none!important' in FRAME_CSS
    assert '.wrap:has(> #page-today.active) .nova-frame{display:none}' in FRAME_CSS


def test_no_timers_no_backslashes_one_nav():
    assert 'setInterval(' not in FRAME_JS and chr(92) not in FRAME_JS
    assert PAGE.count('<nav') == 1 and PAGE.count('setInterval(') == 7
