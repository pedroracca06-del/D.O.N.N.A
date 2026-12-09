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
"""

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
