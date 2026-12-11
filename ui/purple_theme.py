"""Purple theme (Pedro, 2026-12-09): one violet identity across the whole app.

Pedro asked for the Today page to be just the purple command center and for the
rest of the system to match it. Nothing in styles.py is edited. Instead:

* recolor() swaps the old warm-metal hard-coded colours for violet at the moment
  the page is assembled, so every page that used the old accent picks up the new one.
* PURPLE_CSS is appended last. It re-points the colour variables for dark mode,
  gives the shell a violet glow, and on the Today page hides the old sidebar, top
  bar and ticker so the command center fills the screen. Navigation on Today moves
  into the HUD itself (#tdNav).

Warning and loss colours (amber, red, green) are left alone on purpose: they carry
meaning, so only the brand accent changes.

MIDNIGHT (Pedro, 2026-12-10): "a rich black midnight sky with stars" across the
whole app. MIDNIGHT_CSS is appended after the purple layer: near-black base,
surfaces barely lifted with hairline borders, violet only as a small accent
(active item, focus, key buttons), green/red only for money. A faint, static
starfield (inline SVG built below, no network, no animation) and a very subtle
deep-violet haze sit behind every page. Loud gradients and heavy glows from
earlier layers are flattened here rather than edited at their source.
"""
import random as _random
from urllib.parse import quote as _quote

_SWAPS = (
    ('184,134,11', '139,92,246'),
    ('197,155,81', '139,92,246'),
    ('213,161,80', '139,92,246'),
    ('240,180,41', '167,139,250'),
    ('#e5c678', '#c4b5fd'),
    ('#c59b51', '#8b5cf6'),
    ('#a77a32', '#7c3aed'),
    ('#e0ab4e', '#a78bfa'),
    ('#d5a150', '#a78bfa'),
)


def recolor(css: str) -> str:
    for old, new in _SWAPS:
        css = css.replace(old, new)
    return css


PURPLE_CSS = '''
/* ═══ PURPLE THEME ═══ */
:root,html[data-theme="dark"]{
  --bg:#06050b;--bg2:#0a0813;--panel:#0e0b19;--panel2:#141026;
  --line:#2a2342;--line2:#1b1630;
  --text:#ece8fa;--muted:#aaa3c6;--muted2:#8982a8;
  --blue:#8b5cf6;--blue2:#7c3aed;--blue-text:#c4b5fd;
  --gold:#a78bfa;--ai:#8b5cf6;--ai-text:#c4b5fd;--ai2:rgba(139,92,246,.13);
  --ai-rgb:139,92,246;--accent-rgb:139,92,246;
  --glass-line:rgba(167,139,250,.14);--glass-hi:rgba(196,181,253,.07);
  --glass-ctl-line:rgba(167,139,250,.18);
}
html:not([data-theme="light"]) body{
  background:radial-gradient(1000px 560px at 72% -8%,rgba(139,92,246,.13),transparent 62%),
             radial-gradient(800px 500px at -5% 105%,rgba(91,33,182,.10),transparent 60%),var(--bg);
  background-attachment:fixed}
.sidebar-mark{background:linear-gradient(135deg,#a78bfa,#5b21b6);box-shadow:0 0 18px rgba(139,92,246,.45)}
.sidebar-wordmark{color:#ece8fa}
.tab-btn.active{color:#c4b5fd}
.mc-brand i{color:#a78bfa}

/* Today: the orb is the voice display. The floating voice panel only appears when
   there is an action to confirm. */
.app-shell:has(#page-today.active) .voice-hud:not(:has(#voiceConfirmCard:not([hidden]))){display:none!important}

/* Today: the command center fills the screen. The old shell steps aside. */
.app-shell:has(#page-today.active) .sidebar,
.app-shell:has(#page-today.active) .mc-topbar,
.app-shell:has(#page-today.active) .mc-liveline,
.app-shell:has(#page-today.active) .footer{display:none}
.app-shell:has(#page-today.active){background:#06050b}
.wrap:has(> #page-today.active){max-width:none;padding:0}
#page-today .vstack{gap:0}
#page-today .td-hud{border-radius:0;border:0;box-shadow:none;min-height:100vh;display:flex;flex-direction:column;padding:22px 34px 20px}
#page-today .td-hud .hud-grid{flex:1}
#page-today .td-card{margin:18px 34px 0;border-color:rgba(167,139,250,.16)}
#page-today .td-grid{margin:0 34px}
#page-today .td-grid .td-card{margin:18px 0 0}
#page-today > .vstack > :last-child{margin-bottom:40px}

.hud-nav{display:flex;flex-wrap:wrap;gap:6px;justify-content:center;flex:1;padding-top:4px}
.hud-nav button{font-family:var(--font-mono);font-size:10px;letter-spacing:1.4px;text-transform:uppercase;
  padding:7px 12px;border-radius:999px;border:1px solid rgba(167,139,250,.18);background:rgba(167,139,250,.05);
  color:#aaa3c6;cursor:pointer;transition:all .15s}
.hud-nav button:hover{color:#ece8fa;border-color:rgba(167,139,250,.5);background:rgba(139,92,246,.16)}
.hud-nav button.on{color:#ece8fa;border-color:rgba(167,139,250,.55);background:rgba(139,92,246,.22)}
@media(max-width:900px){.hud-top{flex-wrap:wrap}.hud-nav{order:3;flex-basis:100%;justify-content:flex-start}
  #page-today .td-hud{padding:16px 16px 14px}#page-today .td-card{margin:14px 16px 0}#page-today .td-grid{margin:0 16px}}
'''


def _starfield(seed: int, size: int, count: int, rmin: float, rmax: float, amin: float, amax: float) -> str:
    """A tile of tiny stars as an inline SVG data URL. Deterministic (fixed seed)."""
    rnd = _random.Random(seed)
    tints = ('255,255,255', '255,255,255', '255,255,255', '214,204,255', '206,222,255')
    dots = []
    for _ in range(count):
        x, y = rnd.uniform(0, size), rnd.uniform(0, size)
        r = rnd.uniform(rmin, rmax)
        a = rnd.uniform(amin, amax)
        dots.append(f"<circle cx='{x:.1f}' cy='{y:.1f}' r='{r:.2f}' fill='rgb({rnd.choice(tints)})' fill-opacity='{a:.2f}'/>")
    svg = f"<svg xmlns='http://www.w3.org/2000/svg' width='{size}' height='{size}'>{''.join(dots)}</svg>"
    return 'url("data:image/svg+xml,' + _quote(svg, safe="/:=',()") + '")'


_STARS_NEAR = _starfield(7, 640, 54, .45, 1.05, .35, .95)
_STARS_FAR = _starfield(19, 1040, 120, .3, .65, .2, .6)

MIDNIGHT_CSS = '''
/* ═══ MIDNIGHT THEME (Pedro, 2026-12-10) ═══ */
:root,html[data-theme="dark"]{
  --bg:#06070c;--bg2:#08090f;--panel:#0d0e16;--panel2:#11121b;
  --line:rgba(255,255,255,.07);--line2:rgba(255,255,255,.055);
  --text:#ece8fa;--muted:#8b88a3;--muted2:#6e6b87;--mc-white:#ece8fa;
  --gold:#a78bfa;--blue-text:#c4b5fd;
  --glass-bg:#0c0d15;--glass-line:rgba(255,255,255,.06);--glass-hi:rgba(255,255,255,.022);
  --glass-shadow:0 1px 0 rgba(0,0,0,.4);--glass-ctl:rgba(255,255,255,.025);--glass-ctl-line:rgba(255,255,255,.08);
  --mn-accent:#a78bfa;--mn-accent-soft:rgba(167,139,250,.10);--mn-accent-line:rgba(167,139,250,.28);
  color-scheme:dark;
}
html{background:#06070c}
html body,html:not([data-theme="light"]) body{
  background:radial-gradient(1400px 460px at 50% -160px,rgba(76,29,149,.16),transparent 72%),#06070c;
  background-attachment:fixed}
/* the sky: two static tiles of tiny stars, fixed behind everything */
body::before{content:'';position:fixed;inset:0;z-index:0;pointer-events:none;
  background-image:''' + _STARS_NEAR + ''',''' + _STARS_FAR + ''';
  background-size:640px 640px,1040px 1040px;background-position:0 0,190px 330px;opacity:.62}
.app-shell,.app-shell:has(#page-today.active){position:relative;z-index:1;background:transparent}
::selection{background:rgba(167,139,250,.28)}
::-webkit-scrollbar-thumb{background:rgba(255,255,255,.08)}
::-webkit-scrollbar-thumb:hover{background:rgba(255,255,255,.16)}

/* ── sidebar: a quiet labelled column (Alltra-simple) ── */
@media(min-width:1024px){
  :root{--sidebar-w:216px}
  .sidebar{width:216px;margin:0;top:0;height:100vh;border-radius:0;border:0;border-right:1px solid rgba(255,255,255,.06);
    background:rgba(7,8,13,.86);box-shadow:none;padding:22px 12px 16px;gap:26px;align-items:stretch;overflow:visible}
  .sidebar-brand{justify-content:flex-start;padding:0 10px;gap:10px}
  .sidebar-brand-text{display:flex}
  .sidebar-subtitle{display:none}
  .sidebar-wordmark{font-family:var(--font-display);font-size:15px;font-weight:600;letter-spacing:.32em;color:#ece8fa}
  .sidebar-mark,.sidebar .sidebar-mark{width:14px;height:14px;border-radius:0;box-shadow:none;background:#a78bfa;
    -webkit-mask:var(--mn-star) center/contain no-repeat;mask:var(--mn-star) center/contain no-repeat}
  .sidebar .nav{align-items:stretch;gap:2px;margin-top:0;flex:0 0 auto}
  .sidebar .nav-grp,.sidebar .nav-ind{display:none!important}
  .sidebar .tab-btn{width:auto;height:38px;min-height:38px;padding:0 12px;gap:12px;justify-content:flex-start;border-radius:9px;
    border:0;font-family:var(--font-display);font-size:13.5px;font-weight:500;letter-spacing:.1px;color:#8b88a3;background:transparent}
  .sidebar .tab-btn::before{width:17px;height:17px;opacity:.9}
  .sidebar .tab-btn:hover:not(.active){background:rgba(255,255,255,.035);color:#ece8fa}
  .sidebar .tab-btn.active{background:rgba(167,139,250,.09);color:#ece8fa;box-shadow:inset 0 0 0 1px rgba(167,139,250,.13)}
  .sidebar .tab-btn.active::before{background-color:#a78bfa;opacity:1}
  .sidebar .tab-btn:focus-visible{outline:2px solid rgba(167,139,250,.7);outline-offset:1px}
  .sidebar [data-tip]::after{display:none!important}
  .sidebar-foot{margin-top:auto;padding-top:12px;border-top:1px solid rgba(255,255,255,.06);display:flex;flex-direction:column}
  /* Pipeline is reached through Settings, so Settings stays lit there */
  .app-shell:has(#page-pipeline.active) .sidebar-foot .tab-btn{color:#ece8fa}
}
:root{--mn-star:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24'%3E%3Cpath d='M12 0c.9 6.6 4.8 10.6 12 12-7.2 1.4-11.1 5.4-12 12-.9-6.6-4.8-10.6-12-12 7.2-1.4 11.1-5.4 12-12z' fill='black'/%3E%3C/svg%3E")}
@media(max-width:1023px){
  .sidebar{background:rgba(7,8,13,.96);border-color:rgba(255,255,255,.06)}
  .sidebar-foot{display:flex}
  .sidebar .tab-btn.active{background:rgba(167,139,250,.10);border-color:rgba(167,139,250,.22);color:#ece8fa}
}

/* ── top bar: one thin hairline row ── */
.mc-topbar{background:#06070c;border-bottom:1px solid rgba(255,255,255,.055)}
@media(min-width:1024px){.mc-topbar{height:48px;padding:0 24px;position:sticky;top:0;z-index:70}}
.mc-topbar .mc-pill,.mc-topbar .voice-mic,.mc-topbar .mc-sync:not(:empty){background:transparent;border-color:rgba(255,255,255,.07);box-shadow:none}
.mc-pill.online .d,.mc-pill.offline .d,.mc-pill.connecting .d{box-shadow:none}
.mc-pill.connecting .d{background:#a78bfa}
.mc-clock{font-size:15px;color:#ece8fa}

/* ── surfaces: barely lifted, hairline, no glow ── */
:is(#page-dashboard,#page-journal,#page-news,#page-assistant,#page-settings,#page-pipeline) :is(.panel,.mc-core,.ov-hero,.ov-second,.ov-board,.jn-dash-panel,.mk-panel,.mk-prov,.ni-mind,.ni-thread,.ni-panel,.st-room,.st-panel,.jn-ledger-wrap,.jn-daily,.jn-review,.jn-breakdown,.jn-record,.jst-card,.jst-panel),
#page-pipeline :is(.pl-panel,.pl-stage,.pl-ledger),.j-modal,.jtd-modal{
  background:#0c0d15!important;border-color:rgba(255,255,255,.06)!important;box-shadow:none!important}
:is(#page-dashboard,#page-journal,#page-news,#page-assistant,#page-settings,#page-pipeline) :is(.panel,.mc-core,.ov-hero,.ov-second,.ov-board,.jn-dash-panel,.mk-panel,.ni-mind,.ni-thread,.ni-panel,.st-room,.st-panel):hover{border-color:rgba(255,255,255,.09)!important}
:is(#page-dashboard,#page-journal,#page-news,#page-assistant,#page-settings,#page-pipeline) :is(.ov-rail .ri,.jn-rail .ri,.mk-rail .mk-cell,.st-band .st-bcell){
  background:#0c0d15!important;border:1px solid rgba(255,255,255,.06)!important;box-shadow:none!important;border-radius:14px}
:is(#page-dashboard,#page-journal,#page-news,#page-assistant,#page-settings,#page-pipeline) :is(.ov-rail .ri,.jn-rail .ri,.mk-rail .mk-cell):hover{transform:none;border-color:rgba(255,255,255,.1)!important}
.jn-rail .ri .l::before,.mk-ck i,.ov-rail .ri .l .d{box-shadow:none!important}
:is(#page-dashboard,#page-journal,#page-news,#page-assistant,#page-settings,#page-pipeline) :is(input:not([type="checkbox"]):not([type="radio"]):not([type="range"]),select,textarea),.j-modal :is(input:not([type="checkbox"]),select,textarea){
  background-color:rgba(255,255,255,.022);border-color:rgba(255,255,255,.08)}
:is(#page-dashboard,#page-journal,#page-news,#page-assistant,#page-settings,#page-pipeline) :is(input,select,textarea):focus,.j-modal :is(input,select,textarea):focus{
  border-color:rgba(167,139,250,.55)!important;box-shadow:0 0 0 3px rgba(167,139,250,.12)!important}
.j-modal-backdrop,.jtd-backdrop{background:rgba(3,3,8,.72)!important}

/* titles: plain, calm sans (no italic serif accent words) */
.accent{font-family:inherit!important;font-style:normal!important;font-weight:inherit!important;color:inherit!important}
:is(.ov-page-id,.jn-page-id,.mk-id,.ni-id,.st-id,.pl-identity) h1,.mk-title{font-family:var(--font-display);font-size:24px;font-weight:600;letter-spacing:-.02em;color:#ece8fa}

/* ── Journal: Alltra-simple tabs and sections ── */
#page-journal .jn-work-tabs{display:flex;gap:2px;width:100%;max-width:none;padding:0;border:0;border-bottom:1px solid rgba(255,255,255,.07);
  border-radius:0;background:transparent;box-shadow:none}
#page-journal .jn-work-tabs button{min-height:40px;padding:0 4px;margin-right:22px;border:0;border-radius:0;background:transparent!important;
  color:#8b88a3;font-family:var(--font-display);font-size:14px;font-weight:500;letter-spacing:0;text-transform:none;
  box-shadow:inset 0 -2px 0 transparent!important;transition:color .15s ease,box-shadow .15s ease}
#page-journal .jn-work-tabs button:hover{color:#ece8fa}
#page-journal .jn-work-tabs button.active{color:#ece8fa;background:transparent!important;box-shadow:inset 0 -2px 0 #a78bfa!important}
#page-journal .jn-notes-seg{display:inline-flex;gap:2px;margin:16px 0 2px;padding:3px;border:1px solid rgba(255,255,255,.07);border-radius:10px;
  background:rgba(255,255,255,.02);width:fit-content;max-width:100%;flex-wrap:wrap}
#page-journal .jn-notes-seg button{min-height:30px;padding:0 13px;border:0;border-radius:7px;background:transparent;color:#8b88a3;
  font-family:var(--font-display);font-size:12.5px;font-weight:500;cursor:pointer;transition:background-color .15s ease,color .15s ease}
#page-journal .jn-notes-seg button:hover{color:#ece8fa}
#page-journal .jn-notes-seg button.active{background:rgba(167,139,250,.12);color:#ece8fa}
#page-journal .jn-notes-seg button:focus-visible{outline:2px solid rgba(167,139,250,.7);outline-offset:1px}
/* Notes panels: the segmented control already names them */
#page-journal :is(#jWorkView-plans,#jWorkView-reflections,#jWorkView-studies,#jWorkView-goals) .jn-workspace-head{display:none}
#page-journal .jn-notes-seg:not([hidden]) ~ .jn-work-view .jn-entry-form{margin-top:14px}
/* Stats: the tab already says Stats; keep only its tools */
#page-journal #jWorkView-stats .jn-workspace-head{align-items:center;padding:16px 0 10px;border-bottom:0}
#page-journal #jWorkView-stats .jn-workspace-head > div:first-child{display:none}
#page-journal #jWorkView-stats .jn-workspace-head{justify-content:flex-end}
/* More charts: the former Dashboard tab, collapsed under Stats */
#page-journal .jn-morecharts{margin-top:22px;border-top:1px solid rgba(255,255,255,.07);scroll-margin-top:56px}
#page-journal .jn-morecharts > summary{display:flex;align-items:baseline;gap:12px;padding:16px 2px;cursor:pointer;list-style:none;
  font-family:var(--font-display);font-size:14px;font-weight:500;color:#ece8fa}
#page-journal .jn-morecharts > summary::-webkit-details-marker{display:none}
#page-journal .jn-morecharts > summary::before{content:'';width:7px;height:7px;border-right:1.5px solid #8b88a3;border-bottom:1.5px solid #8b88a3;
  transform:rotate(-45deg);transition:transform .15s ease;align-self:center;margin-right:2px}
#page-journal .jn-morecharts[open] > summary::before{transform:rotate(45deg)}
#page-journal .jn-morecharts > summary small{font-family:var(--font-display);font-size:12px;font-weight:400;color:#6e6b87}
#page-journal .jn-morecharts > summary:hover small{color:#8b88a3}
#page-journal .jn-morecharts > .jn-work-view{display:block}
#page-journal .jn-morecharts.as-tab > summary{display:none}
#page-journal .jn-morecharts.as-tab{border-top:0;margin-top:0}
/* primary action buttons: quiet violet, no glow */
#page-journal .jn-action,.submit-trade-btn{background:rgba(167,139,250,.12)!important;border:1px solid rgba(167,139,250,.32)!important;color:#ece8fa!important;
  box-shadow:none!important;font-family:var(--font-display);letter-spacing:.02em;text-transform:none}
#page-journal .jn-action:hover,.submit-trade-btn:hover{background:rgba(167,139,250,.2)!important}
.st-more-link{display:inline-flex;align-items:center;gap:6px;height:28px;padding:0 12px;border-radius:999px;border:1px solid rgba(255,255,255,.08);
  background:transparent;color:#8b88a3;font-family:var(--font-display);font-size:12px;cursor:pointer}
.st-more-link:hover{color:#ece8fa;border-color:rgba(167,139,250,.35)}

/* Journal panels lose the wine accent bar on top (red is for money only) */
.jn-review::before,.jn-ledger-wrap::before,.jn-breakdown::before,.jn-daily::before{background:transparent!important}
/* Stats: confidence ranges in quiet grey, the dot carries the green/red */
.jst-ci-track{background:rgba(255,255,255,.025)}
.jst-ci-track i{background:rgba(255,255,255,.13)}
@media(min-width:1200px){
  #page-journal #jWorkView-stats .jn-workspace-head{padding:12px 0 0;margin-bottom:-46px;position:relative;z-index:1;pointer-events:none}
  #page-journal #jWorkView-stats .jst-head-tools{pointer-events:auto}
  #page-journal #jWorkView-stats .jst-meta{min-height:46px;display:flex;align-items:center;padding:12px 0 16px;box-sizing:content-box}
}
/* every page sits on the same grid */
.wrap:has(> #page-news.active),.wrap:has(> #page-journal.active){padding-left:24px;padding-right:24px}

/* ── Today: same sky, the HUD keeps its own look ── */
#page-today .td-hud{background:transparent}
.hud-nav button{border-color:rgba(255,255,255,.08);background:transparent;color:#8b88a3}
.hud-nav button:hover{color:#ece8fa;border-color:rgba(167,139,250,.4);background:rgba(167,139,250,.08)}
.hud-nav button.on{color:#ece8fa;border-color:rgba(167,139,250,.45);background:rgba(167,139,250,.14)}
.hud-nav .hud-gear{width:31px;padding:0;display:inline-grid;place-items:center}
.hud-nav .hud-gear::before{content:'';width:14px;height:14px;background-color:currentColor;
  -webkit-mask:var(--mn-gear) center/contain no-repeat;mask:var(--mn-gear) center/contain no-repeat}
:root{--mn-gear:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'%3E%3Ccircle cx='12' cy='12' r='3'/%3E%3Cpath d='M19.4 15a1.7 1.7 0 0 0 .3 1.9l.1.1a2 2 0 1 1-2.8 2.8l-.1-.1a1.7 1.7 0 0 0-1.9-.3 1.7 1.7 0 0 0-1 1.5V21a2 2 0 1 1-4 0v-.1a1.7 1.7 0 0 0-1-1.6 1.7 1.7 0 0 0-1.9.3l-.1.1a2 2 0 1 1-2.8-2.8l.1-.1a1.7 1.7 0 0 0 .3-1.9 1.7 1.7 0 0 0-1.5-1H3a2 2 0 1 1 0-4h.1a1.7 1.7 0 0 0 1.6-1 1.7 1.7 0 0 0-.3-1.9l-.1-.1a2 2 0 1 1 2.8-2.8l.1.1a1.7 1.7 0 0 0 1.9.3H9a1.7 1.7 0 0 0 1-1.5V3a2 2 0 1 1 4 0v.1a1.7 1.7 0 0 0 1 1.5 1.7 1.7 0 0 0 1.9-.3l.1-.1a2 2 0 1 1 2.8 2.8l-.1.1a1.7 1.7 0 0 0-.3 1.9V9a1.7 1.7 0 0 0 1.5 1H21a2 2 0 1 1 0 4h-.1a1.7 1.7 0 0 0-1.5 1Z'/%3E%3C/svg%3E")}
'''

PURPLE_CSS = PURPLE_CSS + MIDNIGHT_CSS
