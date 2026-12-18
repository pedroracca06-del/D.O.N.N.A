"""ui/html.py — DASHBOARD_HTML composer.

Commit #9 split the former ~3900-line inline monolith into the modules
below. Commit #11 changed only the nav buttons' visible text (Dashboard
-> Overview, News -> Markets, Assistant -> NOVA Intelligence); every
`data-page`/`id="page-*"` value, route, and backend contract stayed
unchanged. See ui/pages/overview.py and ui/pages/market_news.py for the
rest of #11 (Morning Brief, Macro Radar / NOVA Says consolidation).

Commit #12 (visual-system shell checkpoint): sidebar (desktop) /
compact-bar (tablet) / bottom-bar (mobile) responsive shell, dark-
authoritative tokens, CSS-only nav icons. `data-page` values, button
text, and click semantics unchanged -- only container markup/
positioning changed. No third-party request: fonts and three.js are self-hosted under
/static (approved 2026-11-30, see ui/static/SOURCES.md). Page-specific
redesigns remain deferred.
"""
from ui.styles import DASHBOARD_CSS
from ui.scripts import DASHBOARD_SCRIPT
from ui.voice import VOICE_HUD_HTML
from ui.pages.pipeline import PIPELINE_HTML
from ui.pages.today import TODAY_HTML
from ui.today_assets import TODAY_CSS, TODAY_JS
from ui.companion_assets import COMPANION_CSS, COMPANION_JS
from ui.tv_alert_banner import TV_ALERT_CSS, TV_ALERT_JS
from ui.trade_guard_banner import TRADE_GUARD_CSS, TRADE_GUARD_JS
from ui.purple_theme import PURPLE_CSS, recolor
from ui.nova_frame import FRAME_HTML, FRAME_CSS, FRAME_JS
from ui.welcome import WELCOME_HTML, WELCOME_CSS, WELCOME_JS
from ui.declutter import DECLUTTER_CSS, DECLUTTER_JS
from ui.live_sky import LIVE_SKY_HTML, LIVE_SKY_CSS, LIVE_SKY_JS
from ui.simplify import SIMPLIFY_CSS, SHOW_THEME_TOGGLE, nav_buttons_html, nav_foot_html
from ui.journal_stats_assets import STATS_CSS, STATS_JS
from ui.pages import (
    OVERVIEW_HTML, MARKET_NEWS_HTML, NOVA_AI_HTML,
    JOURNAL_MODALS_HTML, SETTINGS_HTML, JOURNAL_HTML,
)

DASHBOARD_HTML = (
    '''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>NOVA v5.0</title>
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'%3E%3Crect width='64' height='64' rx='14' fill='%2306050b'/%3E%3Cpath d='M16 46V18h7l18 20V18h7v28h-7L23 26v20z' fill='%238b5cf6'/%3E%3C/svg%3E" />
<style>
'''
    + recolor(DASHBOARD_CSS + TODAY_CSS) + STATS_CSS + COMPANION_CSS + TV_ALERT_CSS + TRADE_GUARD_CSS + PURPLE_CSS + SIMPLIFY_CSS + FRAME_CSS + WELCOME_CSS + DECLUTTER_CSS + LIVE_SKY_CSS +
    '''</style>
</head>
<body>
''' + LIVE_SKY_HTML + '''
<div class="app-shell">
''' + WELCOME_HTML + '''

  <!-- SIDEBAR / RESPONSIVE NAV (desktop: left sidebar, tablet: compact bar, mobile: bottom bar) -->
  <nav class="sidebar" aria-label="Primary">
    <div class="sidebar-brand">
      <span class="sidebar-mark" aria-hidden="true"></span>
      <span class="sidebar-brand-text">
        <span class="sidebar-wordmark">NOVA</span>
        <span class="sidebar-subtitle">Market Intelligence</span>
      </span>
    </div>
    <div class="nav">
''' + nav_buttons_html() + '''
    </div>
''' + nav_foot_html() + '''
    <!-- Backend connection state, set by _ovSetConnection() from the actual
         /dashboard-data cycle. Deliberately NOT a hard-coded "All systems
         normal": the frontend cannot substantiate a whole-system health
         claim, so it reports only what it can prove. -->
    <button class="theme-toggle" id="themeToggle" type="button" data-tip="Switch theme" aria-label="Switch color mode"''' + ('' if SHOW_THEME_TOGGLE else ' hidden') + '''>◐ &nbsp;Light mode</button>
    <div class="sidebar-status connecting" id="sidebarStatus" data-tip="Connecting"><span class="d"></span>Connecting…</div>
  </nav>

  <div class="main-content">

  <!-- MISSION CONTROL TOP BAR + LIVE LINE (shared on every page).
       Every value here is real: connection state from _ovSetConnection(),
       session + ticker mirrored from the existing /dashboard-data cycle,
       clock computed client-side in America/New_York. -->
  <header class="mc-topbar" aria-label="System status">
    <span class="mc-brand">+ NOVA<i>//</i>D.O.N.N.A</span>
    <span class="mc-pill connecting" id="mcConn"><span class="d"></span>Connecting…</span>
    <span class="mc-pill" title="Current market session">SESSION <b id="mcSession">—</b></span>
    <span class="mc-sp"></span>
    <span class="mc-sync" id="mcSync"></span>
    <button class="voice-mic" id="voiceMic" type="button" aria-label="Start voice command"
            aria-pressed="false" disabled title="Voice needs OPENAI_API_KEY on the server">
      <span class="voice-mic-glyph" aria-hidden="true"><i></i></span>
      <span class="voice-mic-key">CTRL+SHIFT+SPACE</span>
    </button>
    <span class="mc-clock" id="mcClock" aria-label="New York time">--:--:--<small>ET</small></span>
  </header>
  <div class="mc-liveline" aria-label="Live intelligence">
    <div class="live-label">LIVE</div>
    <div class="ticker-wrap">
      <div class="ticker-track" id="mcLiveStrip">Loading…</div>
    </div>
  </div>

'''
    + VOICE_HUD_HTML +
    '''
  <div class="wrap">
''' + FRAME_HTML + '''

  <!-- CONTENT HEADER -->
  <div class="content-header">
    <span class="brand-tag">v5.0 // LIVE MARKET CORE</span>
    <div class="status-badge"><span class="dot"></span>ONLINE</div>
  </div>

  <!-- LIVE STRIP -->
  <div class="live-strip-row">
    <div class="live-label">⬤ LIVE INTELLIGENCE</div>
    <div class="ticker-wrap">
      <div class="ticker-track" id="liveStrip">Loading...</div>
    </div>
    <div class="session-chip">
      <div class="lab">Current Session</div>
      <div class="val" id="sessionVal">—</div>
    </div>
  </div>

'''
    + TODAY_HTML + OVERVIEW_HTML + MARKET_NEWS_HTML + NOVA_AI_HTML + PIPELINE_HTML
    + JOURNAL_MODALS_HTML + SETTINGS_HTML + JOURNAL_HTML +
    '''  <!-- FOOTER -->
  <div class="footer">
    <span>NOVA v5.0 // LIVE MARKET CORE</span>
    <span id="lastUpdated">Connecting...</span>
  </div>

  </div>
  </div>

</div>

<script>
'''
    + recolor(DASHBOARD_SCRIPT) + TODAY_JS + STATS_JS + COMPANION_JS + TV_ALERT_JS + TRADE_GUARD_JS + FRAME_JS + WELCOME_JS + DECLUTTER_JS + LIVE_SKY_JS +
    '''</script>
</body>
</html>'''
)

# Journal "Import trades" modal + its CSS/JS (ui/trade_import_assets.py).
from ui.trade_import_assets import with_trade_import  # noqa: E402
DASHBOARD_HTML = with_trade_import(DASHBOARD_HTML)

# Final look (Pedro, 2026-12-11): Ultra Black. Purple colours become neutral greys (ui/ultra_black.py).
from ui.ultra_black import ultra_black  # noqa: E402
DASHBOARD_HTML = ultra_black(DASHBOARD_HTML)
