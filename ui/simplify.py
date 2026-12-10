"""ui/simplify.py -- one place that decides what NOVA shows (Pedro, 2026-12-10).

Pedro asked for "quality over quantity": a few clear places, as simple as
Alltra. Nothing is deleted. Every page, tab, panel and element id still exists
in the DOM and every route, script and voice deep link keeps working. This file
only decides what is VISIBLE.

To bring something back, edit the tuples below:

  * add 'pipeline' or 'settings' to NAV_PAGES_VISIBLE and it gets a normal
    entry in the sidebar and in the Today HUD menu again;
  * add 'plans', 'reflections', 'studies', 'goals' to JOURNAL_TABS_VISIBLE and
    that panel gets its own Journal tab again (it also stays inside Notes);
  * add 'dashboard' to JOURNAL_TABS_VISIBLE for the old Journal Dashboard tab
    (its charts are otherwise under Stats -> More charts);
  * flip a SHOW_* flag to True to show a hidden piece of chrome again.

Pages that are not in NAV_PAGES_VISIBLE stay reachable: Settings sits as a
gear at the foot of the sidebar (and in the Today menu), Pipeline is linked
from the top of Settings, and voice / in-app links still open both.
"""

# ── Main navigation ─────────────────────────────────────────────────────────
# Every page the app has, in menu order: (data-page key, visible label).
ALL_PAGES = (
    ('today', 'Today'),
    ('dashboard', 'Overview'),
    ('journal', 'Journal'),
    ('assistant', 'Intelligence'),
    ('news', 'News'),
    ('pipeline', 'Pipeline'),
    ('settings', 'Settings'),
)
# Pedro (2026-12-10): the bot is off, so Pipeline lives inside the Journal as a tab, not in the menu.
NAV_PAGES_VISIBLE = ('today', 'dashboard', 'journal', 'assistant', 'news')

# Settings is always reachable from the sidebar foot (a gear) and the Today menu.
SETTINGS_PAGE = 'settings'

# ── Journal work tabs ───────────────────────────────────────────────────────
# Every Journal workspace, in tab order: (data-jview key, visible label).
JOURNAL_TABS = (
    ('trades', 'Trade Log'),
    ('stats', 'Stats'),
    ('notes', 'Notes'),
    ('dashboard', 'Charts'),
    ('pipeline', 'Pipeline'),
    ('plans', 'Pre-Market Plan'),
    ('reflections', 'Reflections'),
    ('studies', 'Study Book'),
    ('goals', 'Goals & System'),
)
# Pedro kept these (2026-12-10): the charts and each workspace as its own tab. Notes is hidden.
JOURNAL_TABS_VISIBLE = ('trades', 'stats', 'dashboard', 'notes', 'pipeline')
JOURNAL_DEFAULT_TAB = 'trades'

# The Notes tab holds these panels behind a small segmented control.
NOTES_SEGMENTS = (
    ('plans', 'Pre-Market Plan'),
    ('reflections', 'Reflections'),
    ('studies', 'Study Book'),
    ('goals', 'Goals & System'),
)

# ── Chrome that added noise (hidden with CSS, never removed) ────────────────
SHOW_LIVE_TICKER = False       # the scrolling LIVE line under the top bar
SHOW_TOPBAR_BRAND = False      # "+ NOVA // D.O.N.N.A" (the sidebar already says NOVA)
SHOW_DUPLICATE_STATUS = False  # extra "Connected" chips; the top bar keeps the one real one
SHOW_PAGE_KICKERS = False      # small uppercase lines above page titles
SHOW_FOOTER = False            # "NOVA v5.0 // LIVE MARKET CORE" footer line
SHOW_THEME_TOGGLE = False      # light mode; NOVA is midnight-only while this is False
SHOW_DECISION_PANELS = False   # bot decision funnel / recent decisions (Pipeline has them)


def _esc(label: str) -> str:
    return label.replace('&', '&amp;')


def nav_buttons_html() -> str:
    """Sidebar nav buttons. Hidden pages keep a real (hidden) button so every
    `.tab-btn[data-page=...]` click path keeps working."""
    out = []
    for key, label in ALL_PAGES:
        if key == SETTINGS_PAGE and key not in NAV_PAGES_VISIBLE:
            continue  # rendered in the sidebar foot instead
        cls = 'tab-btn active' if key == 'today' else 'tab-btn'
        extra = ' aria-current="page"' if key == 'today' else ''
        hidden = '' if key in NAV_PAGES_VISIBLE else ' hidden'
        out.append(f'      <button class="{cls}" data-page="{key}" data-tip="{_esc(label)}"{extra}{hidden}>{_esc(label)}</button>')
    return '\n'.join(out)


def nav_foot_html() -> str:
    """The Settings gear at the sidebar foot (only when Settings is not a main item)."""
    if SETTINGS_PAGE in NAV_PAGES_VISIBLE:
        return ''
    label = dict(ALL_PAGES)[SETTINGS_PAGE]
    return (f'    <div class="sidebar-foot">\n'
            f'      <button class="tab-btn" data-page="{SETTINGS_PAGE}" data-tip="{label}">{label}</button>\n'
            f'    </div>')


def today_nav_html() -> str:
    """The Today HUD's own page menu (#tdNav), matching the sidebar."""
    out = []
    for key, label in ALL_PAGES:
        on = ' class="on"' if key == 'today' else ''
        cur = ' aria-current="page"' if key == 'today' else ''
        if key in NAV_PAGES_VISIBLE:
            out.append(f'            <button type="button"{on} data-go="{key}"{cur}>{_esc(label)}</button>')
        elif key == SETTINGS_PAGE:
            out.append(f'            <button type="button" class="hud-gear" data-go="{key}" aria-label="{label}" title="{label}"></button>')
        else:
            out.append(f'            <button type="button" data-go="{key}" hidden>{_esc(label)}</button>')
    return '\n'.join(out)


def journal_tabs_html() -> str:
    out = []
    for key, label in JOURNAL_TABS:
        cls = ' class="active"' if key == JOURNAL_DEFAULT_TAB else ''
        hidden = '' if key in JOURNAL_TABS_VISIBLE else ' hidden'
        out.append(f'        <button{cls} id="jWorkTab-{key}" data-jview="{key}" type="button" role="tab"{hidden}>{_esc(label)}</button>')
    return '\n'.join(out)


def notes_segments_html() -> str:
    out = []
    for i, (key, label) in enumerate(NOTES_SEGMENTS):
        cls = ' class="active"' if i == 0 else ''
        pressed = 'true' if i == 0 else 'false'
        out.append(f'<button type="button"{cls} data-jnote="{key}" aria-pressed="{pressed}">{_esc(label)}</button>')
    return ''.join(out)


def simplify_css() -> str:
    """CSS that hides what the flags above switch off. Appended after the theme."""
    rules = [
        # `hidden` must win over the display rules these controls carry.
        '.sidebar [hidden],.hud-nav [hidden],.jn-work-tabs [hidden],#jNotesSeg[hidden],#jMoreCharts[hidden]{display:none!important}',
    ]
    if not SHOW_LIVE_TICKER:
        rules.append('.mc-liveline,.live-strip-row{display:none!important}')
    if not SHOW_TOPBAR_BRAND:
        rules.append('.mc-topbar .mc-brand{display:none!important}')
    if not SHOW_DUPLICATE_STATUS:
        rules.append('.sidebar .sidebar-status,.content-header,#page-dashboard .ov-id-right,'
                     '#page-journal .jn-id-meta{display:none!important}')
    if not SHOW_PAGE_KICKERS:
        rules.append('.ov-kicker,.jn-page-id .jn-kicker,.ni-kicker,.st-kicker,.pl-identity .pl-kicker{display:none!important}')
    if not SHOW_FOOTER:
        rules.append('.footer{display:none!important}')
    if not SHOW_THEME_TOGGLE:
        rules.append('.theme-toggle{display:none!important}')
    if not SHOW_DECISION_PANELS:
        rules.append('#page-journal .jn-dec-panel,#page-journal .jn-recent-panel{display:none!important}'
                     '#page-journal .jn-mcs > .jn-mc-panel{grid-column:1/8}'
                     '#page-journal .jn-mcs > .jn-equity-panel{grid-column:8/13}'
                     '#page-journal .jn-mcs > [aria-labelledby="jnHeatTitle"]{grid-column:1/-1}')
    return '\n/* ═══ SIMPLIFY (ui/simplify.py) ═══ */\n' + '\n'.join(rules) + '\n'


SIMPLIFY_CSS = simplify_css()
