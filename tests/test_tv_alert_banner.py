"""The newest NOVA setup alert as a banner on the Today page (2026-12-15)."""
import re

from ui.html import DASHBOARD_HTML
from ui.tv_alert_banner import TV_ALERT_CSS, TV_ALERT_JS


def test_banner_is_on_the_page_once_and_reads_only_the_alert_list():
    assert DASHBOARD_HTML.count('function tvaPoll()') == 1 and DASHBOARD_HTML.count('.tva-x{') == 1
    assert set(re.findall(r"fetch[(]'([^']+)'", TV_ALERT_JS)) == {'/companion/tv-alerts'}
    for banned in ('/webhook', '/execution', 'execute', 'broker', 'POST'):
        assert banned not in TV_ALERT_JS, banned


def test_banner_polls_without_a_new_interval_and_has_no_backslashes():
    assert 'setInterval(' not in TV_ALERT_JS and 'setTimeout(tvaPoll, 30000)' in TV_ALERT_JS
    assert '\\' not in TV_ALERT_JS and '\\' not in TV_ALERT_CSS
    assert "document.getElementById('tdHud')" in TV_ALERT_JS and 'TVA_MAX_AGE_MIN = 90' in TV_ALERT_JS
    assert '/Test alert/i' in TV_ALERT_JS and "localStorage.setItem('tva_dismissed'" in TV_ALERT_JS
