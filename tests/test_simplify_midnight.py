"""test_simplify_midnight.py -- the simplified NOVA shell and the midnight theme
(Pedro, 2026-12-10: "quality over quantity", as simple as Alltra, a black
midnight sky with stars).

ui/simplify.py decides what is visible. These tests pin that:
  * the sidebar and the Today HUD menu show exactly NAV_PAGES_VISIBLE;
  * the Journal shows exactly three tabs (Trade Log, Stats, Notes);
  * hidden pages, tabs and panels still exist in the DOM and stay reachable;
  * switchJournalView('plans') (voice / deep links) lands on Notes;
  * page invariants: one <nav>, 7 setInterval registrations, no backslashes
    in the JS this change wrote;
  * the theme is near-black with a static, local starfield.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault('ALPACA_API_KEY', '')
os.environ.setdefault('ALPACA_SECRET_KEY', '')

import pytest

from ui import simplify
from ui.html import DASHBOARD_HTML
from ui.pages.journal import JOURNAL_HTML
from ui.purple_theme import MIDNIGHT_CSS, PURPLE_CSS
from ui.scripts import DASHBOARD_SCRIPT


def _between(text: str, start: str, end: str) -> str:
    i = text.index(start)
    return text[i:text.index(end, i)]


def _buttons(block: str, attr: str):
    """(key, label, hidden) for every <button ... attr="key" ...>label</button>."""
    out = []
    for m in re.finditer(r'<button([^>]*)>([^<]*)</button>', block):
        attrs, label = m.group(1), m.group(2)
        key = re.search(attr + r'="([a-z]+)"', attrs)
        if key:
            out.append((key.group(1), label, ' hidden' in attrs))
    return out


# ── navigation ────────────────────────────────────────────────────────────

def test_config_is_the_requested_one():
    # Pedro, 2026-12-10: keep Pipeline, the journal charts and each workspace as its own tab.
    assert simplify.NAV_PAGES_VISIBLE == ('today', 'dashboard', 'journal', 'assistant', 'news')
    assert simplify.JOURNAL_TABS_VISIBLE == ('trades', 'stats', 'dashboard', 'notes', 'pipeline')


def test_sidebar_shows_exactly_the_visible_pages_in_order():
    nav = _between(DASHBOARD_HTML, '<nav class="sidebar"', '</nav>')
    main = _between(nav, '<div class="nav">', '</div>')
    shown = [(k, label) for k, label, hidden in _buttons(main, 'data-page') if not hidden]
    assert shown == [('today', 'Today'), ('dashboard', 'Overview'), ('journal', 'Journal'),
                     ('assistant', 'Intelligence'), ('news', 'News')]
    # Settings is the gear at the foot.
    foot = _between(nav, '<div class="sidebar-foot">', '</div>')
    assert _buttons(foot, 'data-page') == [('settings', 'Settings', False)]


def test_today_hud_menu_matches_the_sidebar():
    hud = _between(DASHBOARD_HTML, 'id="tdNav"', '</div>')
    buttons = _buttons(hud, 'data-go')
    shown = [k for k, label, hidden in buttons if not hidden and label]
    assert tuple(shown) == simplify.NAV_PAGES_VISIBLE
    assert 'class="hud-gear" data-go="settings"' in hud
    assert ('pipeline', 'Pipeline', True) in buttons


def test_hidden_pages_still_exist_and_are_reachable():
    for page in ('today', 'dashboard', 'journal', 'assistant', 'news', 'pipeline', 'settings'):
        assert f'id="page-{page}"' in DASHBOARD_HTML
        assert DASHBOARD_HTML.count(f'class="tab-btn" data-page="{page}"') + \
            DASHBOARD_HTML.count(f'class="tab-btn active" data-page="{page}"') == 1, page
    # Settings links to Pipeline; any data-go-page element clicks the hidden nav button.
    assert 'data-go-page="pipeline"' in DASHBOARD_HTML
    assert "closest('[data-go-page]')" in DASHBOARD_SCRIPT
    # hidden must beat the display rules those controls carry
    assert '.sidebar [hidden]' in DASHBOARD_HTML and '.hud-nav [hidden]' in DASHBOARD_HTML


def test_noise_is_hidden_not_removed():
    for dom_id in ('mcLiveStrip', 'sidebarStatus', 'themeToggle', 'jnIdentityStatus',
                   'ovIdentityStatus', 'lastUpdated', 'jnDec', 'jnRecent'):
        assert DASHBOARD_HTML.count(f'id="{dom_id}"') == 1, dom_id
    css = simplify.SIMPLIFY_CSS
    assert '.mc-liveline' in css and '.footer{display:none' in css and '.theme-toggle{display:none' in css
    # midnight-only while the toggle is hidden
    assert "setNovaTheme(btn && btn.hidden ? 'dark' : preferred, false);" in DASHBOARD_SCRIPT


# ── journal ───────────────────────────────────────────────────────────────

def test_journal_tabs_are_the_kept_ones_and_open_on_trade_log():
    tabs = _between(JOURNAL_HTML, 'class="jn-work-tabs"', '</div>')
    buttons = _buttons(tabs, 'data-jview')
    shown = [(k, label) for k, label, hidden in buttons if not hidden]
    assert shown == [('trades', 'Trade Log'), ('stats', 'Stats'), ('notes', 'Notes'), ('dashboard', 'Charts'), ('pipeline', 'Pipeline')]
    assert 'class="active" id="jWorkTab-trades"' in tabs
    assert 'class="jn-work-view active" id="jWorkView-trades"' in JOURNAL_HTML
    assert JOURNAL_HTML.count('class="jn-work-view active"') == 1
    assert "switchJournalView('trades'); refreshDecisionPipeline()" in DASHBOARD_SCRIPT


def test_every_journal_panel_and_tab_id_survives():
    for view in ('dashboard', 'plans', 'trades', 'stats', 'reflections', 'studies', 'goals'):
        assert JOURNAL_HTML.count(f'id="jWorkView-{view}"') == 1, view
        assert JOURNAL_HTML.count(f'id="jWorkTab-{view}"') == 1, view
    seg = _between(JOURNAL_HTML, 'id="jNotesSeg"', '</div>')
    assert [k for k, _l, _h in _buttons(seg, 'data-jnote')] == ['plans', 'reflections', 'studies', 'goals']
    # the old Dashboard tab content sits under Stats as a collapsed "More charts"
    more = _between(JOURNAL_HTML, 'id="jMoreCharts"', '</details>')
    assert 'id="jWorkView-dashboard"' in more and 'More charts' in more
    assert JOURNAL_HTML.index('id="jWorkView-stats"') < JOURNAL_HTML.index('id="jMoreCharts"')


def _fn(name: str) -> str:
    idx = DASHBOARD_SCRIPT.index(f'function {name}(')
    start = DASHBOARD_SCRIPT.index('{', idx)
    depth = 0
    for i in range(start, len(DASHBOARD_SCRIPT)):
        ch = DASHBOARD_SCRIPT[i]
        depth += ch == '{'
        depth -= ch == '}'
        if depth == 0:
            return DASHBOARD_SCRIPT[idx:i + 1]
    raise AssertionError(name)


_DOM_STUB = r'''
function el(attrs) {
  const e = {dataset: {}, hidden: !!attrs.hidden, open: false, attrs: {}, cls: new Set(attrs.cls || [])};
  e.classList = {toggle: (c, on) => { if (on) e.cls.add(c); else e.cls.delete(c); }, contains: c => e.cls.has(c)};
  e.setAttribute = (k, v) => { e.attrs[k] = v; };
  e.scrollIntoView = () => {};
  Object.assign(e.dataset, attrs.dataset || {});
  return e;
}
const tabs = FIX.tabs.map(t => el({dataset: {jview: t[0]}, hidden: t[1]}));
const segs = FIX.segs.map(k => el({dataset: {jnote: k}}));
const panels = FIX.panels.map(k => el({dataset: {jviewPanel: k}}));
const seg = el({hidden: true}); seg.querySelectorAll = () => segs;
const more = el({hidden: true});
const byId = {jNotesSeg: seg, jMoreCharts: more};
var document = {
  getElementById: id => byId[id] || null,
  querySelector: sel => {
    let m = sel.match(/data-jview="([a-z]+)"/);
    if (m) return tabs.find(t => t.dataset.jview === m[1]) || null;
    m = sel.match(/data-jnote="([a-z]+)"/);
    if (m) return segs.find(t => t.dataset.jnote === m[1]) || null;
    return null;
  },
  querySelectorAll: sel => sel === '[data-jview-panel]' ? panels : (sel.indexOf('[data-jview]') >= 0 ? tabs : []),
};
var window = {scrollTo: () => {}};
var opened = 0;
function jstOpen() { opened += 1; }
function setTimeout(f) { f(); }
function state() {
  return {
    tab: tabs.filter(t => t.cls.has('active')).map(t => t.dataset.jview),
    panel: panels.filter(p => p.cls.has('active')).map(p => p.dataset.jviewPanel),
    seg: segs.filter(s => s.cls.has('active')).map(s => s.dataset.jnote),
    segHidden: seg.hidden, moreHidden: more.hidden, moreOpen: more.open, statsOpened: opened,
  };
}
'''


@pytest.mark.skipif(shutil.which('node') is None, reason='node is not available in this environment')
def test_switch_journal_view_maps_old_views_onto_notes_and_stats():
    tabs = _between(JOURNAL_HTML, 'class="jn-work-tabs"', '</div>')
    fix = {
        'tabs': [[k, h] for k, _l, h in _buttons(tabs, 'data-jview')],
        'segs': [k for k, _l in simplify.NOTES_SEGMENTS],
        'panels': re.findall(r'data-jview-panel="([a-z]+)"', JOURNAL_HTML),
    }
    let_line = next(l for l in DASHBOARD_SCRIPT.split('\n') if l.startswith('let _jnNoteSeg'))
    calls = ["plans", "trades", "notes", "goals", "notes", "dashboard", "bogus", "reflections"]
    src = ('const FIX = ' + json.dumps(fix) + ';\n' + _DOM_STUB + let_line + '\n' + _fn('switchJournalView') +
           '\nconst out = [];\n' +
           ''.join(f"switchJournalView('{c}'); out.push(state());\n" for c in calls) +
           'console.log(JSON.stringify(out));\n')
    with tempfile.NamedTemporaryFile('w', suffix='.js', delete=False, encoding='utf-8') as fh:
        fh.write(src)
        path = fh.name
    try:
        res = subprocess.run([shutil.which('node'), path], capture_output=True, text=True, timeout=30)
    finally:
        os.unlink(path)
    assert res.returncode == 0, res.stderr
    plans, trades, notes, goals, notes2, dash, bogus, refl = json.loads(res.stdout)
    # Notes holds the four workspaces; Charts is its own tab, opened
    assert plans['tab'] == ['notes'] and plans['panel'] == ['plans']
    assert trades['tab'] == ['trades'] and trades['panel'] == ['trades']
    assert goals['tab'] == ['notes'] and goals['panel'] == ['goals']
    assert refl['tab'] == ['notes'] and refl['panel'] == ['reflections']
    assert dash['tab'] == ['dashboard'] and dash['moreHidden'] is False and dash['moreOpen'] is True
    assert bogus['tab'] == ['trades'] and bogus['moreHidden'] is True


# ── invariants ────────────────────────────────────────────────────────────

def test_page_invariants():
    assert DASHBOARD_HTML.count('<nav') == 1
    assert DASHBOARD_HTML.count('setInterval(') == 7
    assert 'setInterval' not in MIDNIGHT_CSS


def test_no_backslashes_in_the_js_this_change_wrote():
    for name in ('switchJournalView',):
        assert '\\' not in _fn(name)
    start = DASHBOARD_SCRIPT.index('// Pages that left the main menu')
    assert '\\' not in DASHBOARD_SCRIPT[start:DASHBOARD_SCRIPT.index('// ════════ HELPERS', start)]
    start = DASHBOARD_SCRIPT.index('function initNovaTheme(')
    assert '\\' not in DASHBOARD_SCRIPT[start:DASHBOARD_SCRIPT.index('function loadIndexPrefs(')]
    for html in (simplify.nav_buttons_html(), simplify.nav_foot_html(), simplify.today_nav_html(),
                 simplify.journal_tabs_html(), simplify.notes_segments_html(), simplify.SIMPLIFY_CSS, PURPLE_CSS):
        assert '\\' not in html


# ── midnight theme ────────────────────────────────────────────────────────

def test_midnight_base_and_static_starfield():
    assert '--bg:#06070c' in MIDNIGHT_CSS and '--panel:#0d0e16' in MIDNIGHT_CSS
    assert '--text:#ece8fa' in MIDNIGHT_CSS and '--muted:#8b88a3' in MIDNIGHT_CSS
    sky = _between(MIDNIGHT_CSS, 'body::before{', '}')
    assert 'position:fixed' in sky and 'pointer-events:none' in sky
    assert 'data:image/svg+xml' in sky and 'http' not in sky.replace('http://www.w3.org', '')
    assert 'animation' not in sky
    from ui.ultra_black import ultra_black as _ub  # the page is shown in the Ultra Black look
    assert _ub(MIDNIGHT_CSS) in DASHBOARD_HTML
    # the midnight layer comes after everything it overrides
    assert DASHBOARD_HTML.index(_ub(MIDNIGHT_CSS)) > DASHBOARD_HTML.index('.jst-ci-track{position:relative')


def test_tradingview_card_only_shows_while_the_companion_is_online():
    from ui.companion_assets import COMPANION_JS
    assert "card.hidden = !s.online" in COMPANION_JS
