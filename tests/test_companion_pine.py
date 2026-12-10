"""The NOVA Companion TradingView indicator: display and notifications only."""
import re

from fastapi.testclient import TestClient

import main
from services.companion_pine import companion_pine


def test_indicator_is_display_only_and_has_every_part():
    src = companion_pine({'as_of': '2026-12-10', 'book': 'LIVE', 'setups': []})
    assert src.startswith('//@version=6') and 'indicator("NOVA Companion"' in src
    for banned in ('strategy(', 'strategy.entry', 'strategy.order', 'strategy.exit'):
        assert banned not in src
    # the only security call reads the previous daily bar, non-repainting form
    assert src.count('request.security(') == 1 and '[high[1], low[1]]' in src
    for part in ('10:00 open', 'IFVG', 'OTE', 'sweep', 'NOVA checklist', 'T" + str.tostring(i + 1)', 'var table novaStats',
                 'if showStats and barstate.islast', 'alertcondition('):
        assert part in src, part
    # ta.* calls stay at global scope (not inside an if), so they run on every bar
    for line in src.splitlines():
        if re.search(r'\bta\.', line):
            assert not line.startswith(' '), line


def test_route_serves_the_indicator(monkeypatch):
    monkeypatch.setattr('ui.stats_api.load_journal', lambda: [])
    r = TestClient(main.app).get('/companion/indicator.pine')
    assert r.status_code == 200 and 'indicator("NOVA Companion"' in r.text
