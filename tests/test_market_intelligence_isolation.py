"""Scanner/calendar are display and chat context only, never decision inputs."""
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_quant_and_execution_bridge_do_not_import_scanner_or_calendar():
    targets = list((ROOT / 'quant').rglob('*.py')) + [ROOT / 'services' / 'execution_bridge.py']
    forbidden = ('intelligence.market_scanner', 'market_calendar')
    for target in targets:
        source = target.read_text(encoding='utf-8')
        assert not any(name in source for name in forbidden), target


def test_assistant_is_the_calendar_chat_context_boundary():
    source = (ROOT / 'services' / 'assistant.py').read_text(encoding='utf-8')
    assert 'from market_calendar import assistant_context as _calendar_context' in source
    assert '_calendar_context()' in source
    assert "context_sources.append('market_calendar')" in source


def test_ui_has_new_fetches_without_new_interval_and_keeps_headings():
    from ui.html import DASHBOARD_HTML
    assert "fetch('/market/scan'" in DASHBOARD_HTML
    assert "fetch('/market/calendar?days=7'" in DASHBOARD_HTML
    assert DASHBOARD_HTML.count('setInterval(') == 7
    for heading in ('Market News', 'News field', 'Now reading', 'Macro week'):
        assert heading in DASHBOARD_HTML

