"""ui/styles.py — NOVA dashboard CSS, extracted verbatim from ui/html.py
during the interface-modularization foundation (commit #9). No visual,
selector, or rule change was made — this is the exact same CSS text that
was previously inline inside DASHBOARD_HTML's <style> block.
"""
DASHBOARD_CSS = '''*{box-sizing:border-box;margin:0;padding:0}
:root{
  color-scheme:dark;
  --bg:#050505;
  --bg2:#0a0a0a;
  --panel:#101010;
  --panel2:#171717;
  --line:#2a2825;
  --line2:#211f1d;
  --text:#f5f3ee;
  --muted:#b0aaa0;
  --muted2:#8e887f;
  /* Legacy variable names remain for compatibility; the visible identity is
     now warm metal, never blue. */
  --blue:#c59b51;
  --blue2:#a77a32;
  --blue-text:#e5c678;
  --green:#3ddc97;
  --green-text:#7ee3b4;
  --green2:rgba(61,220,151,.12);
  --yellow:#fbbf24;
  --amber-text:#f3cd7a;
  --red:#ff6b6b;
  --red-text:#ff9d9d;
  --red2:rgba(255,107,107,.12);
  --gold:#e0ab4e;
  --wine-text:#c66f82;
  --ai:#8c5f87;
  --ai-text:#d0a9c9;
  --ai2:rgba(var(--ai-rgb),.13);
  --shadow:0 1px 4px rgba(0,0,0,.45);
  --shadow2:0 2px 8px rgba(0,0,0,.35);
  --radius:3px;
  --radius2:2px;
  --sidebar-w:224px;
  --tablet-nav-h:60px;
  --mobile-nav-h:64px;
}
@media(prefers-color-scheme:light){
  :root:not([data-theme]){
    color-scheme:light;
    --bg:#ffffff;
    --bg2:#f6f3ee;
    --panel:#ffffff;
    --panel2:#fafaf9;
    --line:#e8e2d9;
    --line2:#f0ebe4;
    --text:#1a1a1a;
    --muted:#6b5e50;
    --muted2:#716a62;
    --blue:#8f213b;
    --blue2:#6f172c;
    --blue-text:#6f172c;
    --green:#1e6e41;
    --green-text:#1e6e41;
    --green2:rgba(30,110,65,.08);
    --yellow:#b8860b;
    --amber-text:#795600;
    --red:#c0392b;
    --red-text:#9d252d;
    --red2:rgba(192,57,43,.08);
    --gold:#b8860b;
    --wine-text:#8f213b;
    --ai:#76516f;
    --ai-text:#68405f;
    --ai2:rgba(118,81,111,.08);
    --shadow:0 1px 3px rgba(0,0,0,.07);
    --shadow2:0 1px 2px rgba(0,0,0,.05);
  }
}
html[data-theme="dark"]{color-scheme:dark}
html[data-theme="light"]{
  color-scheme:light;
  --bg:#ffffff;--bg2:#f6f3ee;--panel:#ffffff;--panel2:#f8f6f2;
  --line:#ddd7ce;--line2:#ebe6df;--text:#171513;--muted:#635d55;--muted2:#716a62;
  --blue:#8f213b;--blue2:#6f172c;--blue-text:#6f172c;
  --green:#1e6e41;--green-text:#1e6e41;--green2:rgba(30,110,65,.08);
  --yellow:#9a6d08;--amber-text:#795600;
  --red:#a92f36;--red-text:#9d252d;--red2:rgba(169,47,54,.08);--gold:#8f681e;--wine-text:#8f213b;
  --ai:#76516f;--ai-text:#68405f;--ai2:rgba(118,81,111,.08);
  --shadow:0 1px 3px rgba(0,0,0,.07);--shadow2:0 1px 2px rgba(0,0,0,.05);
}

html,body{min-height:100%;background:var(--bg)}
body{
  font-family:var(--font-ui);
  color:var(--text);
  background:var(--bg);
  padding:0;
}
.wrap{max-width:1560px;margin:0 auto;padding:20px 24px 40px}

/* News and Journal are dense work surfaces. Let them use the available
   desktop canvas instead of preserving decorative gutters on wide screens. */
.wrap:has(> #page-news.active),.wrap:has(> #page-journal.active){max-width:none;padding-left:12px;padding-right:12px}

/* ── APP SHELL ── */
.app-shell{display:flex;align-items:stretch;min-height:100vh}
.main-content{flex:1;min-width:0}

/* ── SIDEBAR / RESPONSIVE NAV ── */
.sidebar{
  flex-shrink:0;width:var(--sidebar-w);
  display:flex;flex-direction:column;gap:24px;
  padding:20px 14px;
  background:var(--bg2);border-right:1px solid var(--line);
  position:sticky;top:0;height:100vh;overflow-y:auto;
}
.sidebar-brand{display:flex;align-items:center;gap:10px;padding:0 8px}
.sidebar-mark{
  width:26px;height:26px;border-radius:2px;flex-shrink:0;
  background:linear-gradient(135deg,#8f213b,var(--ai));
}
.sidebar-brand-text{display:flex;flex-direction:column;gap:1px;min-width:0}
.sidebar-wordmark{
  font-family:var(--font-display);font-size:19px;font-weight:700;
  letter-spacing:4px;color:var(--text);line-height:1.05;
}
/* Approved brand subtitle. "Market Intelligence" names what the product is,
   so it is meaningful text and sits on the 11px floor like every other
   meaningful label -- not the 10px optional-kicker exception it previously
   claimed. Letter-spacing tightened so it still fits the 224px sidebar on
   one line at the larger size. */
.sidebar-subtitle{
  font-family:var(--font-mono);font-size:11px;letter-spacing:.9px;
  color:var(--muted2);text-transform:uppercase;white-space:nowrap;
}
/* Backend connection state -- never a hard-coded "All systems normal". */
.sidebar-status{
  margin-top:auto;display:flex;align-items:center;gap:8px;
  font-family:var(--font-mono);font-size:11px;letter-spacing:.4px;
  padding:8px 10px;border-radius:2px;background:var(--panel2);
  color:var(--muted2);
}
.sidebar-status .d{width:7px;height:7px;border-radius:50%;background:var(--muted2);flex-shrink:0}
.sidebar-status.online{color:var(--green)}.sidebar-status.online .d{background:var(--green)}
.sidebar-status.offline{color:var(--red)}.sidebar-status.offline .d{background:var(--red)}
.sidebar-status.connecting{color:var(--muted2)}.sidebar-status.connecting .d{background:var(--muted2)}
.content-header{
  display:flex;justify-content:space-between;align-items:center;
  gap:16px;flex-wrap:wrap;margin-bottom:16px;
}
.brand-tag{
  font-family:var(--font-mono);
  font-size:10px;color:var(--muted2);letter-spacing:1px;
  border:1px solid var(--line);padding:4px 8px;border-radius:2px;
}
.status-badge{
  display:flex;align-items:center;gap:8px;
  padding:8px 14px;border-radius:999px;
  background:var(--green2);border:1px solid rgba(52,211,153,.25);
  font-family:var(--font-mono);font-size:11px;color:var(--green);font-weight:700;
  letter-spacing:1px;
}
.dot{
  width:8px;height:8px;border-radius:50%;background:var(--green);
  animation:pulse 2s ease-in-out infinite;
}
@keyframes pulse{0%,100%{opacity:1;transform:scale(1)}50%{opacity:.6;transform:scale(.85)}}
.nav{display:flex;flex-direction:column;gap:4px;flex:1}
/* Sentence case per the approved design family (was uppercase). min-height
   44px meets the touch-target floor without changing the nav's layout. */
.tab-btn{
  display:flex;align-items:center;gap:10px;
  font-family:var(--font-display);font-size:14px;font-weight:700;letter-spacing:.3px;
  border:1px solid transparent;padding:11px 12px;border-radius:2px;min-height:44px;
  background:transparent;color:var(--muted);text-align:left;
  cursor:pointer;transition:all .15s ease;
}
.tab-btn::before{
  content:'';display:block;flex-shrink:0;width:18px;height:18px;
  background-color:currentColor;
  -webkit-mask-image:var(--icon);mask-image:var(--icon);
  -webkit-mask-size:contain;mask-size:contain;
  -webkit-mask-repeat:no-repeat;mask-repeat:no-repeat;
  -webkit-mask-position:center;mask-position:center;
}
.tab-btn[data-page="dashboard"]{--icon:url('data:image/svg+xml,%3Csvg xmlns=%22http://www.w3.org/2000/svg%22 viewBox=%220 0 24 24%22 fill=%22none%22 stroke=%22%23000%22 stroke-width=%222%22 stroke-linecap=%22round%22 stroke-linejoin=%22round%22%3E%3Crect x=%223%22 y=%223%22 width=%228%22 height=%228%22 rx=%221.5%22/%3E%3Crect x=%2213%22 y=%223%22 width=%228%22 height=%225%22 rx=%221.5%22/%3E%3Crect x=%2213%22 y=%2212%22 width=%228%22 height=%229%22 rx=%221.5%22/%3E%3Crect x=%223%22 y=%2215%22 width=%228%22 height=%226%22 rx=%221.5%22/%3E%3C/svg%3E')}
.tab-btn[data-page="journal"]{--icon:url('data:image/svg+xml,%3Csvg xmlns=%22http://www.w3.org/2000/svg%22 viewBox=%220 0 24 24%22 fill=%22none%22 stroke=%22%23000%22 stroke-width=%222%22 stroke-linecap=%22round%22 stroke-linejoin=%22round%22%3E%3Cpath d=%22M6 3h11a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2V3Z%22/%3E%3Cpath d=%22M6 3a2 2 0 0 0-2 2v13a2 2 0 0 0 2 2%22/%3E%3Cline x1=%229%22 y1=%228%22 x2=%2214%22 y2=%228%22/%3E%3Cline x1=%229%22 y1=%2212%22 x2=%2214%22 y2=%2212%22/%3E%3C/svg%3E')}
.tab-btn[data-page="news"]{--icon:url('data:image/svg+xml,%3Csvg xmlns=%22http://www.w3.org/2000/svg%22 viewBox=%220 0 24 24%22 fill=%22none%22 stroke=%22%23000%22 stroke-width=%222%22 stroke-linecap=%22round%22 stroke-linejoin=%22round%22%3E%3Cpolyline points=%223 17 9 11 13 15 21 6%22/%3E%3Cpolyline points=%2215 6 21 6 21 12%22/%3E%3C/svg%3E')}
.tab-btn[data-page="assistant"]{--icon:url('data:image/svg+xml,%3Csvg xmlns=%22http://www.w3.org/2000/svg%22 viewBox=%220 0 24 24%22 fill=%22none%22 stroke=%22%23000%22 stroke-width=%222%22 stroke-linecap=%22round%22 stroke-linejoin=%22round%22%3E%3Cpath d=%22M12 3l1.8 5.2L19 10l-5.2 1.8L12 17l-1.8-5.2L5 10l5.2-1.8L12 3Z%22/%3E%3Cpath d=%22M19 15l.8 2.2L22 18l-2.2.8L19 21l-.8-2.2L16 18l2.2-.8L19 15Z%22/%3E%3C/svg%3E')}
.tab-btn[data-page="settings"]{--icon:url('data:image/svg+xml,%3Csvg xmlns=%22http://www.w3.org/2000/svg%22 viewBox=%220 0 24 24%22 fill=%22none%22 stroke=%22%23000%22 stroke-width=%222%22 stroke-linecap=%22round%22 stroke-linejoin=%22round%22%3E%3Ccircle cx=%2212%22 cy=%2212%22 r=%223%22/%3E%3Cpath d=%22M19.4 15a1.7 1.7 0 0 0 .3 1.9l.1.1a2 2 0 1 1-2.8 2.8l-.1-.1a1.7 1.7 0 0 0-1.9-.3 1.7 1.7 0 0 0-1 1.5V21a2 2 0 1 1-4 0v-.1a1.7 1.7 0 0 0-1-1.6 1.7 1.7 0 0 0-1.9.3l-.1.1a2 2 0 1 1-2.8-2.8l.1-.1a1.7 1.7 0 0 0 .3-1.9 1.7 1.7 0 0 0-1.5-1H3a2 2 0 1 1 0-4h.1a1.7 1.7 0 0 0 1.6-1 1.7 1.7 0 0 0-.3-1.9l-.1-.1a2 2 0 1 1 2.8-2.8l.1.1a1.7 1.7 0 0 0 1.9.3H9a1.7 1.7 0 0 0 1-1.5V3a2 2 0 1 1 4 0v.1a1.7 1.7 0 0 0 1 1.5 1.7 1.7 0 0 0 1.9-.3l.1-.1a2 2 0 1 1 2.8 2.8l-.1.1a1.7 1.7 0 0 0-.3 1.9V9a1.7 1.7 0 0 0 1.5 1H21a2 2 0 1 1 0 4h-.1a1.7 1.7 0 0 0-1.5 1Z%22/%3E%3C/svg%3E')}
.tab-btn:hover{color:var(--text);background:var(--panel2)}
.tab-btn.active{
  background:rgba(var(--accent-rgb),.12);
  border-color:rgba(var(--accent-rgb),.32);color:var(--text);
}
.theme-toggle{
  width:100%;min-height:40px;border:1px solid var(--line);border-radius:2px;
  background:var(--panel);color:var(--muted);cursor:pointer;padding:8px 10px;
  font-family:var(--font-mono);font-size:11px;letter-spacing:.6px;text-align:left;
}
.theme-toggle:hover{color:var(--text);border-color:var(--muted2)}
.theme-toggle:focus-visible{outline:2px solid var(--gold);outline-offset:2px}

/* ── LIVE STRIP ── */
.live-strip-row{
  display:grid;grid-template-columns:160px 1fr 200px;gap:10px;
  align-items:center;margin-bottom:16px;
}
.live-label{
  font-family:var(--font-mono);font-size:10px;letter-spacing:2px;
  color:var(--red);text-transform:uppercase;
  padding:12px 14px;border-radius:var(--radius2);
  background:var(--red2);border:1px solid rgba(192,57,43,.15);
}
.ticker-wrap{
  overflow:hidden;border-radius:var(--radius2);
  background:var(--panel);border:1px solid var(--line);
  height:42px;display:flex;align-items:center;position:relative;
}
.ticker-wrap::before,.ticker-wrap::after{
  content:'';position:absolute;top:0;bottom:0;width:40px;z-index:2;
}
.ticker-wrap::before{left:0;background:linear-gradient(to right,var(--panel),transparent)}
.ticker-wrap::after{right:0;background:linear-gradient(to left,var(--panel),transparent)}
.ticker-track{
  display:inline-flex;white-space:nowrap;padding-left:100%;
  animation:tickerMove 35s linear infinite;
}
@keyframes tickerMove{0%{transform:translateX(0)}100%{transform:translateX(-100%)}}
.ticker-item{
  padding-right:36px;font-family:var(--font-mono);font-size:11px;
  color:var(--muted);
}
.ticker-item b{color:var(--text);font-weight:700}
.ticker-item .up{color:var(--green)}
.ticker-item .dn{color:var(--red)}
.session-chip{
  font-family:var(--font-display);
  text-align:center;padding:10px 14px;border-radius:var(--radius2);
  background:var(--panel);border:1px solid var(--line);
}
.session-chip .lab{font-size:10px;letter-spacing:1.5px;color:var(--muted2);text-transform:uppercase}
.session-chip .val{font-size:20px;font-weight:700;margin-top:2px;letter-spacing:1px}

/* ── SHARED PANEL ── */
.panel,.card{
  background:var(--panel);
  border:1px solid var(--line);border-radius:var(--radius);
  box-shadow:var(--shadow2);padding:17px;
}
.panel-sm{padding:11px 14px}
.kicker{
  font-family:var(--font-mono);font-size:10px;letter-spacing:2px;
  color:var(--muted2);text-transform:uppercase;margin-bottom:10px;
}
.section-title{
  font-family:var(--font-display);font-size:22px;font-weight:700;
  letter-spacing:.5px;line-height:1.1;
}
.page{display:none}.page.active{display:block}
.vstack{display:grid;gap:16px}

/* ── TABLES ── */
table{width:100%;border-collapse:collapse}
th{
  font-family:var(--font-mono);font-size:10px;letter-spacing:1.5px;
  color:var(--muted2);text-transform:uppercase;text-align:left;
  padding:0 0 10px;border-bottom:1px solid var(--line2);
}
td{
  padding:11px 0;border-bottom:1px solid var(--line2);
  font-size:14px;font-weight:600;
}
tr:last-child td{border-bottom:none}
tbody tr:hover td{background:var(--panel2)}
.up{color:var(--green)}.dn{color:var(--red)}
.neutral{color:var(--muted)}

/* ── RISK BADGES ── */
.risk-badge{
  display:inline-block;padding:4px 10px;border-radius:2px;
  font-family:var(--font-mono);font-size:11px;font-weight:700;
  letter-spacing:1px;text-transform:uppercase;
}
.risk-low{background:var(--green2);color:var(--green);border:1px solid rgba(30,110,65,.2)}
.risk-medium{background:rgba(184,134,11,.08);color:var(--yellow);border:1px solid rgba(184,134,11,.2)}
.risk-high{background:var(--red2);color:var(--red);border:1px solid rgba(192,57,43,.2)}

/* ── KV ROWS ── */
.kv-row{
  display:flex;justify-content:space-between;align-items:center;gap:12px;
  padding:11px 0;border-bottom:1px solid var(--line2);
}
.kv-row:last-child{border-bottom:none}
.kv-k{color:var(--muted);font-size:13px}
.kv-v{color:var(--text);font-size:13px;font-weight:600;text-align:right;max-width:60%}

/* ── OBSERVATION CARDS ── */
.obs-item{
  padding:13px 16px;border-radius:3px;margin-bottom:10px;
  border-left:3px solid var(--muted2);
  background:var(--panel2);border:1px solid var(--line);
}
.obs-item:last-child{margin-bottom:0}
.obs-item.high{border-left-color:var(--red);background:var(--red2)}
.obs-item.medium{border-left-color:var(--yellow);background:rgba(184,134,11,.05)}
.obs-item.low{border-left-color:var(--line);background:var(--panel2)}
.obs-title{font-size:13px;font-weight:700;margin-bottom:4px}
.obs-body{font-size:12px;color:var(--muted);line-height:1.5}

/* ── STAT GRID ── */
.stat-grid{display:grid;grid-template-columns:repeat(4,1fr);gap:14px}
.stat-card{text-align:center;padding:18px 14px}
.stat-card .s-lab{
  font-family:var(--font-mono);font-size:9px;letter-spacing:1.5px;
  color:var(--muted2);text-transform:uppercase;margin-bottom:10px;
}
.stat-card .s-val{
  font-family:var(--font-display);font-size:26px;font-weight:700;letter-spacing:1px;
  line-height:1;
}
.stat-card .s-sub{margin-top:6px;font-size:11px;color:var(--muted2);line-height:1.4}

/* ── MAIN GRID ── */
.main-grid{display:grid;grid-template-columns:1.2fr .8fr;gap:16px;align-items:start}
.left-stack,.right-stack{display:grid;gap:16px}

/* ── KV ROW (shared: Settings) ── */
.exec-row{display:flex;justify-content:space-between;align-items:baseline;gap:8px;
  padding:8px 0;border-bottom:1px solid var(--line2)}
.exec-row:last-child{border-bottom:none}
.exec-row-label{font-size:12px;color:var(--muted)}
.exec-row-val{font-size:13px;font-weight:700;color:var(--text);text-align:right;max-width:65%}

/* ── NEWS ── */
.breaking-bar{
  display:flex;align-items:center;gap:0;overflow:hidden;
  border-radius:3px;background:var(--red2);
  border:1px solid rgba(192,57,43,.2);height:38px;margin-bottom:0;
}
.breaking-label{
  flex-shrink:0;padding:0 14px;font-family:var(--font-mono);
  font-size:10px;letter-spacing:2px;color:var(--red);text-transform:uppercase;
  border-right:1px solid rgba(192,57,43,.2);height:100%;
  display:flex;align-items:center;background:rgba(192,57,43,.1);
}
.breaking-ticker-wrap{
  flex:1;overflow:hidden;position:relative;height:100%;display:flex;align-items:center;
}
.breaking-ticker-track{
  display:inline-flex;white-space:nowrap;padding-left:100%;
  animation:tickerMove 50s linear infinite;font-size:12px;font-weight:600;color:var(--text);
  gap:0;
}
.breaking-item{margin-right:60px;color:var(--text)}
.breaking-item::before{content:'▸ ';color:var(--red);margin-right:4px}
.index-tiles{display:grid;grid-template-columns:repeat(5,1fr);gap:10px}
.index-tile{
  padding:14px 16px;border-radius:3px;border:1px solid var(--line);
  background:var(--panel);text-align:center;transition:border-color .15s;
  position:relative;
}
.index-tile:hover{border-color:var(--muted2)}
/* ── CUSTOMIZABLE TILE PICKER ── */
.tile-edit-btn{
  position:absolute;top:6px;right:6px;
  width:18px;height:18px;border-radius:2px;
  border:1px solid var(--line);background:var(--panel2);
  color:var(--muted2);font-size:10px;cursor:pointer;
  display:flex;align-items:center;justify-content:center;
  opacity:0;transition:opacity .15s;padding:0;line-height:1;
}
.index-tile:hover .tile-edit-btn{opacity:1}
.tile-picker{
  position:absolute;top:calc(100% + 4px);left:0;right:0;z-index:200;
  background:var(--panel);border:1px solid var(--line);border-radius:3px;
  box-shadow:0 4px 20px rgba(0,0,0,.12);padding:4px;
  display:none;
}
.tile-picker.open{display:block}
.tile-picker-item{
  padding:6px 10px;border-radius:2px;font-family:var(--font-mono);
  font-size:10px;letter-spacing:.5px;cursor:pointer;color:var(--text);
  transition:background .1s;
}
.tile-picker-item:hover{background:var(--panel2)}
.tile-picker-item.active{color:var(--green);font-weight:700}
.tile-picker-reset{
  padding:5px 10px 4px;font-family:var(--font-mono);font-size:9px;
  letter-spacing:.5px;cursor:pointer;color:var(--muted2);
  border-top:1px solid var(--line);margin-top:2px;padding-top:6px;
}
.tile-picker-reset:hover{color:var(--red)}
.index-tile-name{
  font-family:var(--font-mono);font-size:9px;letter-spacing:2px;
  color:var(--muted2);text-transform:uppercase;margin-bottom:6px;
}
.index-tile-val{
  font-family:var(--font-display);font-size:22px;font-weight:700;line-height:1;
}
.index-tile-chg{
  margin-top:4px;font-family:var(--font-mono);font-size:10px;letter-spacing:.5px;
}
.index-tile.up{border-left:3px solid var(--green)}
.index-tile.dn{border-left:3px solid var(--red)}
.feature-story{
  padding:20px 22px;border-radius:3px;
  border:1px solid var(--line);
  background:var(--panel);
  box-shadow:var(--shadow2);
}
.story-tag{
  display:inline-block;padding:3px 10px;border-radius:2px;margin-bottom:10px;
  font-family:var(--font-mono);font-size:9px;letter-spacing:2px;
  text-transform:uppercase;font-weight:700;
}
.story-tag.MACRO{background:rgba(var(--wine-rgb),.08);color:var(--blue);border:1px solid rgba(var(--wine-rgb),.15)}
.story-tag.MARKET{background:var(--green2);color:var(--green);border:1px solid rgba(30,110,65,.2)}
.story-tag.ENERGY{background:rgba(184,134,11,.08);color:var(--gold);border:1px solid rgba(184,134,11,.2)}
.story-tag.GEOPOLITICAL{background:var(--red2);color:var(--red);border:1px solid rgba(192,57,43,.2)}
.story-tag.CALENDAR{background:rgba(184,134,11,.08);color:var(--yellow);border:1px solid rgba(184,134,11,.2)}
.feature-headline{
  font-family:var(--font-display);font-size:26px;font-weight:700;
  line-height:1.1;letter-spacing:.3px;margin-bottom:10px;
}
.feature-note{font-size:13px;color:var(--muted);line-height:1.6}
.news-numbered-item{
  display:flex;gap:12px;padding:13px 0;border-bottom:1px solid var(--line2);
}
.news-numbered-item:last-child{border-bottom:none}
.news-num{
  flex-shrink:0;width:22px;font-family:var(--font-mono);
  font-size:11px;color:var(--muted2);padding-top:2px;
}
.news-body{}
.news-headline{font-size:13px;font-weight:600;line-height:1.45;color:var(--text)}
.news-meta{margin-top:4px;font-size:11px;color:var(--muted2)}
.news-summary{margin-top:5px;font-size:12px;color:var(--muted);line-height:1.5}
.news-link{color:var(--blue);font-size:11px;text-decoration:none}
.news-link:hover{text-decoration:underline}
.news-sidebar-panel{
  padding:18px;border-radius:3px;
  border:1px solid var(--line);background:var(--panel);
  box-shadow:var(--shadow);
}
.sidebar-section{margin-bottom:20px}
.sidebar-section:last-child{margin-bottom:0}
.sidebar-kicker{
  font-family:var(--font-mono);font-size:9px;letter-spacing:2px;
  color:var(--muted2);text-transform:uppercase;margin-bottom:10px;
  padding-bottom:6px;border-bottom:1px solid var(--line2);
}
.donna-read{font-size:12px;color:var(--muted);line-height:1.6}
.risk-level-row{
  display:flex;justify-content:space-between;align-items:center;
  padding:7px 0;border-bottom:1px solid var(--line2);
}
.risk-level-row:last-child{border-bottom:none}
.risk-level-label{font-size:12px;color:var(--muted)}
.watch-name{
  display:inline-block;padding:3px 10px;border-radius:2px;margin:3px 3px 3px 0;
  background:rgba(var(--wine-rgb),.06);border:1px solid rgba(var(--wine-rgb),.12);
  font-family:var(--font-display);font-size:14px;font-weight:700;color:var(--blue);
}

#newsList{min-height:120px}

/* ── NEWS FUTURES STRIP ── */
.news-futures-strip{
  display:flex;align-items:center;gap:0;overflow:hidden;
  border-radius:3px;background:var(--panel);border:1px solid var(--line);height:36px;
}
.news-futures-label{
  flex-shrink:0;padding:0 12px;font-family:var(--font-mono);
  font-size:9px;letter-spacing:2px;color:var(--muted2);text-transform:uppercase;
  border-right:1px solid var(--line);height:100%;
  display:flex;align-items:center;background:var(--panel2);white-space:nowrap;
}
.news-futures-track-wrap{flex:1;overflow:hidden;position:relative;height:100%;display:flex;align-items:center}
.news-futures-track{
  display:inline-flex;white-space:nowrap;padding-left:100%;
  animation:tickerMove 45s linear infinite;
}
.nf-item{
  margin-right:28px;font-family:var(--font-mono);font-size:10px;
  display:inline-flex;align-items:center;gap:5px;
}
.nf-sym{color:var(--muted2);letter-spacing:1px;font-size:9px;text-transform:uppercase}
.nf-val{color:var(--text);font-weight:700}
.nf-pct{font-size:9px}.nf-pct.up{color:var(--green)}.nf-pct.dn{color:var(--red)}

/* ── TRENDING MOVERS ── */
.movers-grid{display:grid;grid-template-columns:1fr 1fr;gap:14px}
.movers-col-title{
  font-family:var(--font-mono);font-size:9px;letter-spacing:2px;text-transform:uppercase;
  margin-bottom:8px;padding-bottom:6px;border-bottom:1px solid var(--line2);
}
.movers-col-title.gainers{color:var(--green)}.movers-col-title.losers{color:var(--red)}
.mover-row{
  display:flex;justify-content:space-between;align-items:center;
  padding:7px 0;border-bottom:1px solid var(--line2);
}
.mover-row:last-child{border-bottom:none}
.mover-left{display:flex;flex-direction:column}
.mover-sym{font-family:var(--font-display);font-size:14px;font-weight:700;color:var(--text)}
.mover-name{font-size:10px;color:var(--muted2)}
.mover-pct{font-family:var(--font-mono);font-size:11px;font-weight:700}
.mover-pct.up{color:var(--green)}.mover-pct.dn{color:var(--red)}

/* ── SECTOR HEAT / TREEMAP ── */
.donna-says-box{padding:16px 18px;border-radius:3px;background:var(--bg2);border:1px solid var(--line)}
.donna-says-label{font-family:var(--font-mono);font-size:8px;letter-spacing:2px;text-transform:uppercase;color:var(--muted2);margin-bottom:8px}
.donna-says-text{font-size:12px;color:#888;line-height:1.65}

/* ── MACRO RADAR (Economic Calendar) ── */
.econ-no-events{font-size:12px;color:var(--muted2);padding:4px 0}
.mre-day-sep{font-family:var(--font-mono);font-size:9px;letter-spacing:1.5px;text-transform:uppercase;padding:8px 0 6px;margin-top:10px;border-bottom:1px solid var(--line);margin-bottom:8px}
.mre-day-sep:first-child{margin-top:0}
.mre-day-sep.today{color:var(--text);font-weight:700}
.mre-day-sep.other{color:var(--muted2)}
/* Event cards */
.macro-radar-event{border-radius:3px;margin-bottom:8px;overflow:hidden;border:1px solid var(--line);border-left:3px solid transparent}
.macro-radar-event.impact-high{border-color:rgba(192,57,43,.25);border-left-color:var(--red)}
.macro-radar-event.impact-high.live{box-shadow:0 0 0 1px rgba(192,57,43,.2)}
.macro-radar-event.impact-medium{border-left-color:var(--gold)}
.macro-radar-event.impact-low{border-left-color:var(--line);border-color:transparent}
.macro-radar-event.released{opacity:.55}
.mre-header{display:flex;align-items:center;justify-content:space-between;padding:8px 12px;gap:8px}
.mre-header.impact-high{background:rgba(192,57,43,.04)}
.mre-header.impact-medium{background:rgba(184,134,11,.03)}
.mre-header.impact-low{background:transparent;padding:6px 10px}
.mre-impact-badge{display:flex;align-items:center;gap:5px;font-family:var(--font-mono);font-size:8px;letter-spacing:1px;text-transform:uppercase;font-weight:700}
.mre-impact-badge.high{color:var(--red)}
.mre-impact-badge.medium{color:var(--gold)}
.mre-impact-badge.low{color:var(--muted2)}
.mre-impact-dot{width:7px;height:7px;border-radius:50%;flex-shrink:0}
.mre-impact-dot.high{background:var(--red)}
.mre-impact-dot.medium{background:var(--gold)}
.mre-impact-dot.low{background:var(--muted2);opacity:.5}
/* Countdown badges */
.mre-countdown{font-family:var(--font-mono);font-size:8px;font-weight:700;letter-spacing:.8px;padding:3px 8px;border-radius:2px;text-transform:uppercase;white-space:nowrap;flex-shrink:0}
.mre-countdown.live{background:rgba(192,57,43,.14);color:var(--red);animation:_mrePulse 1.4s ease-in-out infinite}
.mre-countdown.lock{background:rgba(192,57,43,.1);color:var(--red)}
.mre-countdown.soon{background:rgba(192,57,43,.08);color:var(--red)}
.mre-countdown.upcoming{background:rgba(184,134,11,.08);color:var(--gold)}
.mre-countdown.future{color:var(--muted2);padding:0}
.mre-countdown.released{color:var(--muted2);padding:0}
@keyframes _mrePulse{0%,100%{opacity:1}50%{opacity:.5}}
/* Card body */
.mre-body{padding:0 12px 10px}
.mre-title-high{font-family:var(--font-display);font-size:16px;font-weight:700;line-height:1.2;color:var(--text);margin-bottom:5px}
.mre-title-med{font-family:var(--font-display);font-size:14px;font-weight:700;line-height:1.2;color:var(--text);margin-bottom:4px}
.mre-meta-row{display:flex;align-items:center;gap:8px;flex-wrap:wrap}
.mre-time{font-family:var(--font-mono);font-size:9px;color:var(--muted2);white-space:nowrap}
.mre-vals{font-family:var(--font-mono);font-size:9px;color:var(--muted2)}
.mre-verdict{display:inline-block;padding:1px 6px;border-radius:2px;font-family:var(--font-mono);font-size:8px;font-weight:700}
.mre-verdict.hot{background:rgba(192,57,43,.1);color:var(--red)}
.mre-verdict.miss{background:rgba(30,110,65,.1);color:var(--green)}
.mre-verdict.inline{background:rgba(0,0,0,.05);color:var(--muted2)}
/* Gov lock bar */
.mre-gov-bar{padding:5px 12px;border-top:1px solid rgba(192,57,43,.15);background:rgba(192,57,43,.04);display:flex;align-items:center;gap:6px;font-family:var(--font-mono);font-size:7px;color:var(--red);letter-spacing:.5px;text-transform:uppercase}
/* Compact LOW rows */
.mre-compact{display:flex;align-items:center;gap:8px;padding:4px 10px;border-radius:2px}
.mre-compact:hover{background:var(--panel2)}
.mre-compact .mre-time{width:34px;flex-shrink:0}
.mre-compact-title{font-size:11px;color:var(--muted);flex:1;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.mre-compact-dot{width:4px;height:4px;border-radius:50%;background:var(--muted2);opacity:.4;flex-shrink:0}

/* ── ASSISTANT ── */
.donna-header{
  text-align:center;padding:24px 20px 16px;
  border-bottom:1px solid var(--line);margin-bottom:0;
}
.donna-logo{
  font-family:var(--font-display);font-size:52px;font-weight:700;letter-spacing:12px;
  color:var(--text);line-height:1;
}
.donna-online-row{
  display:flex;align-items:center;justify-content:center;gap:8px;margin-top:8px;
}
.donna-online-dot{
  width:7px;height:7px;border-radius:50%;background:var(--green);
  animation:pulse 2s ease-in-out infinite;
}
.donna-online-text{
  font-family:var(--font-mono);font-size:10px;letter-spacing:2.5px;
  color:var(--green);text-transform:uppercase;
}
.donna-tagline{
  margin-top:6px;font-family:var(--font-mono);font-size:9px;
  letter-spacing:1.5px;color:var(--muted2);
}
.chat-terminal{
  min-height:320px;max-height:500px;overflow-y:auto;
  border-radius:3px;
  background:var(--panel2);
  border:1px solid var(--line);
  padding:16px;margin-bottom:12px;
}
.chat-terminal::-webkit-scrollbar{width:4px}
.chat-terminal::-webkit-scrollbar-track{background:transparent}
.chat-terminal::-webkit-scrollbar-thumb{background:rgba(0,0,0,.12);border-radius:2px}
.msg{margin-bottom:12px;max-width:82%;line-height:1.55;font-size:13px;clear:both}
.msg.user{
  float:right;text-align:right;
  padding:10px 14px;border-radius:14px 14px 4px 14px;
  background:var(--text);color:var(--panel);
  border:none;
}
.msg.assistant{
  float:left;
  padding:10px 14px 10px 16px;border-radius:14px 14px 14px 4px;
  background:var(--panel);
  border:1px solid var(--line);
  border-left:3px solid var(--green);
}
.msg-clearfix{clear:both;display:table;width:100%}
.msg .role{
  display:block;font-family:var(--font-mono);font-size:9px;
  letter-spacing:1.5px;color:var(--muted2);text-transform:uppercase;margin-bottom:5px;
}
.msg.user .role{color:rgba(255,255,255,.5)}
.msg.assistant .role{color:var(--green)}
.msg-tag{
  display:inline-block;margin-top:6px;padding:2px 8px;border-radius:2px;
  font-family:var(--font-mono);font-size:8px;letter-spacing:1.5px;
  text-transform:uppercase;
}
.msg-tag.ANALYSIS{background:rgba(var(--wine-rgb),.08);color:var(--blue);border:1px solid rgba(var(--wine-rgb),.15)}
.msg-tag.EXECUTION{background:var(--green2);color:var(--green);border:1px solid rgba(30,110,65,.2)}
.msg-tag.RISK{background:var(--red2);color:var(--red);border:1px solid rgba(192,57,43,.2)}
.msg-tag.CALENDAR{background:rgba(184,134,11,.08);color:var(--yellow);border:1px solid rgba(184,134,11,.2)}
.typing-indicator{
  float:left;clear:both;padding:10px 16px;border-radius:14px 14px 14px 4px;
  background:var(--panel);border:1px solid var(--line);border-left:3px solid var(--green);
  font-family:var(--font-mono);font-size:11px;color:var(--green);
  display:none;margin-bottom:12px;
}
.typing-indicator.active{display:block}
@keyframes blink{0%,80%,100%{opacity:.2}40%{opacity:1}}
.typing-dots span{display:inline-block;width:5px;height:5px;border-radius:50%;
  background:var(--green);margin:0 2px;animation:blink 1.4s infinite}
.typing-dots span:nth-child(2){animation-delay:.2s}
.typing-dots span:nth-child(3){animation-delay:.4s}
.quick-cmds{display:flex;flex-wrap:wrap;gap:8px;margin-bottom:12px}
.quick-cmd-btn{
  padding:7px 13px;border-radius:2px;cursor:pointer;
  border:1px solid var(--line);background:var(--panel2);
  color:var(--muted);font-family:var(--font-mono);font-size:10px;
  letter-spacing:.5px;transition:all .15s;
}
.quick-cmd-btn:hover{border-color:var(--muted2);color:var(--text)}
.chat-input-row{display:flex;gap:10px}
.chat-input{
  flex:1;padding:12px 16px;border-radius:3px;
  border:1px solid var(--line);background:var(--panel2);
  color:var(--text);font-family:system-ui,-apple-system,sans-serif;font-size:13px;
  outline:none;transition:border-color .15s;
}
.chat-input:focus{border-color:var(--muted2)}
.send-btn{
  padding:12px 22px;border-radius:3px;border:1px solid var(--text);cursor:pointer;
  background:var(--text);
  color:var(--panel);font-family:var(--font-display);font-size:15px;font-weight:700;
  letter-spacing:1px;transition:opacity .15s;white-space:nowrap;
}
.send-btn:hover{opacity:.82}
.send-btn:disabled{opacity:.4;cursor:not-allowed}
.del-btn{
  background:none;border:none;color:var(--muted2);cursor:pointer;
  font-size:15px;padding:2px 6px;border-radius:2px;transition:all .15s;
}
.del-btn:hover{background:var(--red2);color:var(--red)}


/* ── FOOTER ──
   Both halves are meaningful: the left names the running build, the right
   (#lastUpdated) is the page's freshness statement -- the only place the
   last successful sync time is reported. Neither is decorative, so both sit
   on the 11px meaningful-text floor rather than the former 10px. */
.footer{
  margin-top:24px;display:flex;justify-content:space-between;
  gap:12px;flex-wrap:wrap;
  font-family:var(--font-mono);font-size:11px;color:var(--muted2);
  letter-spacing:.5px;
}

/* ── JOURNAL TAB ── */
/* sub-nav */
.j-subnav{display:flex;gap:4px;border-bottom:1px solid var(--line);margin-bottom:20px;padding-bottom:0}
.j-subnav-btn{font-family:var(--font-mono);font-size:9px;letter-spacing:1.5px;text-transform:uppercase;padding:9px 18px;border:none;background:none;color:var(--muted2);cursor:pointer;border-bottom:2px solid transparent;margin-bottom:-1px;transition:all .15s}
.j-subnav-btn:hover{color:var(--text)}
.j-subnav-btn.active{color:var(--gold);border-bottom-color:var(--gold)}
.j-subnav-count{display:inline-block;background:rgba(184,134,11,.12);color:var(--gold);border-radius:3px;padding:1px 7px;font-size:8px;margin-left:6px;vertical-align:middle}
/* overview header */
.j-overview{display:flex;gap:28px;align-items:center;flex-wrap:wrap;padding:14px 20px;border-radius:3px;background:var(--panel2);border:1px solid var(--line);margin-bottom:16px}
.j-ov-item{display:flex;flex-direction:column;gap:3px}
.j-ov-lab{font-family:var(--font-mono);font-size:8px;letter-spacing:1.5px;color:var(--muted2);text-transform:uppercase}
.j-ov-val{font-family:var(--font-display);font-size:20px;font-weight:700;line-height:1}
.j-ov-div{width:1px;background:var(--line);align-self:stretch}
/* intelligence trade card */
.itc{border:1px solid var(--line);border-radius:3px;background:var(--panel2);padding:16px 18px;margin-bottom:12px;border-left:3px solid transparent;transition:border-color .15s}
.itc:hover{border-color:rgba(184,134,11,.25)}
.itc.outcome-WIN{border-left-color:var(--green)}
.itc.outcome-LOSS{border-left-color:var(--red)}
.itc.outcome-BREAKEVEN{border-left-color:var(--yellow)}
.itc.outcome-OPEN{border-left-color:var(--muted2)}
.itc-header{display:flex;justify-content:space-between;align-items:flex-start;margin-bottom:10px}
.itc-badges{display:flex;gap:5px;flex-wrap:wrap;align-items:center}
.itc-badge{font-family:var(--font-mono);font-size:8px;letter-spacing:1px;padding:3px 8px;border-radius:2px;border:1px solid var(--line);color:var(--muted);text-transform:uppercase;background:var(--panel)}
.itc-badge.b-grade-a{border-color:rgba(74,222,128,.4);color:var(--green);background:rgba(74,222,128,.06)}
.itc-badge.b-grade-b{border-color:rgba(251,191,36,.4);color:var(--yellow);background:rgba(251,191,36,.06)}
.itc-badge.b-grade-c{border-color:var(--line);color:var(--muted2)}
.itc-badge.b-nova{border-color:rgba(var(--accent-rgb),.4);color:var(--blue);background:rgba(var(--accent-rgb),.06)}
.itc-badge.b-session-a{border-color:rgba(74,222,128,.3);color:var(--green)}
.itc-pnl{font-family:var(--font-display);font-size:22px;font-weight:700;line-height:1;text-align:right}
.itc-time{font-family:var(--font-mono);font-size:9px;color:var(--muted2);margin-top:2px;text-align:right}
.itc-exec{font-family:var(--font-mono);font-size:11px;color:var(--text);padding:8px 0;border-top:1px solid var(--line);border-bottom:1px solid var(--line);margin:8px 0;display:flex;gap:20px;flex-wrap:wrap}
.itc-exec-item{display:flex;flex-direction:column;gap:2px}
.itc-exec-lab{font-size:8px;color:var(--muted2);letter-spacing:1px;text-transform:uppercase}
.itc-exec-val{font-size:12px;font-weight:700;color:var(--text)}
.itc-nova{background:rgba(184,134,11,.04);border:1px solid rgba(184,134,11,.12);border-radius:2px;padding:10px 12px;margin:8px 0;font-size:12px;color:var(--muted);font-style:italic;line-height:1.5}
.itc-nova-label{font-family:var(--font-mono);font-size:8px;letter-spacing:1.5px;color:var(--gold);text-transform:uppercase;margin-bottom:5px;font-style:normal}
.itc-ctx{display:flex;gap:16px;flex-wrap:wrap;margin-top:8px}
.itc-ctx-item{display:flex;flex-direction:column;gap:2px}
.itc-ctx-lab{font-family:var(--font-mono);font-size:8px;color:var(--muted2);letter-spacing:1px;text-transform:uppercase}
.itc-ctx-val{font-size:11px;font-weight:600;color:var(--text)}
.itc-footer{display:flex;justify-content:space-between;align-items:center;margin-top:10px;padding-top:8px;border-top:1px solid var(--line)}
.itc-outcome-badge{font-family:var(--font-mono);font-size:8px;letter-spacing:1.5px;padding:3px 10px;border-radius:2px;text-transform:uppercase;font-weight:700}
.itc-outcome-badge.WIN{background:rgba(74,222,128,.1);color:var(--green);border:1px solid rgba(74,222,128,.3)}
.itc-outcome-badge.LOSS{background:rgba(255,107,107,.1);color:var(--red);border:1px solid rgba(255,107,107,.3)}
.itc-outcome-badge.BREAKEVEN{background:rgba(251,191,36,.1);color:var(--yellow);border:1px solid rgba(251,191,36,.3)}
.itc-outcome-badge.OPEN{background:rgba(160,160,160,.1);color:var(--muted);border:1px solid var(--line)}
/* signal feed */
.sf-card{border:1px solid var(--line);border-radius:3px;background:var(--panel2);padding:12px 16px;margin-bottom:8px;transition:border-color .15s}
.sf-card:hover{border-color:rgba(184,134,11,.2)}
.sf-header{display:flex;justify-content:space-between;align-items:center;margin-bottom:6px}
.sf-meta{display:flex;gap:10px;align-items:center;flex-wrap:wrap}
.sf-time{font-family:var(--font-mono);font-size:9px;color:var(--muted2)}
.sf-symbol{font-family:var(--font-display);font-size:15px;font-weight:700;color:var(--text)}
.sf-cmd{font-family:var(--font-mono);font-size:9px;font-weight:700;padding:2px 8px;border-radius:2px;text-transform:uppercase}
.sf-cmd.WAIT{color:var(--muted2);background:rgba(160,160,160,.08);border:1px solid var(--line)}
.sf-cmd.WATCH{color:var(--yellow);background:rgba(251,191,36,.08);border:1px solid rgba(251,191,36,.2)}
.sf-cmd.BUY,.sf-cmd.LONG{color:var(--green);background:rgba(74,222,128,.08);border:1px solid rgba(74,222,128,.2)}
.sf-cmd.SELL,.sf-cmd.SHORT{color:var(--red);background:rgba(255,107,107,.08);border:1px solid rgba(255,107,107,.2)}
.sf-grade{font-family:var(--font-mono);font-size:9px;font-weight:700}
.sf-grade.A{color:var(--green)}.sf-grade.B{color:var(--yellow)}.sf-grade.C,.sf-grade.D{color:var(--muted2)}
.sf-chips{display:flex;gap:8px;flex-wrap:wrap;margin-top:5px}
.sf-chip{font-family:var(--font-mono);font-size:8px;color:var(--muted2);letter-spacing:.5px}
.sf-chip strong{color:var(--text)}
.sf-notes{font-size:11px;color:var(--muted);font-style:italic;margin-top:6px;padding-top:6px;border-top:1px solid var(--line);line-height:1.45;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
/* analytics */
.j-analytics-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(180px,1fr));gap:12px}
.j-stat-card{padding:16px;border-radius:3px;border:1px solid var(--line);background:var(--panel2);text-align:center}
.j-stat-card .jsc-lab{font-family:var(--font-mono);font-size:8px;letter-spacing:1.5px;color:var(--muted2);text-transform:uppercase;margin-bottom:8px}
.j-stat-card .jsc-val{font-family:var(--font-display);font-size:26px;font-weight:700;line-height:1}
.j-stat-card .jsc-sub{font-size:10px;color:var(--muted2);margin-top:4px}
.regime-breakdown-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(200px,1fr));gap:12px;margin-top:12px}
.regime-card{padding:14px 16px;border-radius:3px;border:1px solid var(--line);background:var(--panel2)}
.regime-card .rc-name{font-family:var(--font-display);font-size:16px;font-weight:700;margin-bottom:8px}
.regime-card .rc-wr{font-family:var(--font-display);font-size:26px;font-weight:700;line-height:1}
.regime-card .rc-sub{font-size:11px;color:var(--muted2);margin-top:4px}
/* log trade modal */
.j-modal-backdrop{position:fixed;inset:0;background:rgba(0,0,0,.55);z-index:1000;display:flex;align-items:center;justify-content:center;padding:20px}
.j-modal{background:var(--panel);border:1px solid var(--line);border-radius:3px;padding:28px;width:100%;max-width:500px;max-height:90vh;overflow-y:auto}
.j-modal-header{display:flex;justify-content:space-between;align-items:center;margin-bottom:20px}
.j-modal-close{background:none;border:none;font-size:20px;cursor:pointer;color:var(--muted);padding:4px 8px;border-radius:2px}
.j-modal-close:hover{color:var(--text)}
.trade-label{font-family:var(--font-mono);font-size:11px;letter-spacing:1.2px;color:var(--muted2);text-transform:uppercase;margin-bottom:6px;display:block}
.trade-input,.trade-select{width:100%;padding:10px 12px;border-radius:3px;border:1px solid var(--line);background:var(--panel2);color:var(--text);font-family:system-ui,-apple-system,sans-serif;font-size:13px;outline:none;transition:border-color .15s}
.trade-input:focus,.trade-select:focus{border-color:var(--muted2)}
.submit-trade-btn{width:100%;padding:13px;border-radius:3px;border:1px solid var(--text);cursor:pointer;background:var(--text);color:var(--panel);font-family:var(--font-display);font-size:16px;font-weight:700;letter-spacing:1px;transition:opacity .15s;margin-top:4px}
.submit-trade-btn:hover{opacity:.82}
.submit-trade-btn:disabled{opacity:.4;cursor:not-allowed}
.j-filter-bar{display:flex;gap:8px;align-items:center;margin-bottom:14px;flex-wrap:wrap}
.j-filter-btn{padding:5px 14px;border-radius:2px;border:1px solid var(--line);background:var(--panel2);color:var(--muted2);font-family:var(--font-mono);font-size:9px;letter-spacing:1px;cursor:pointer;transition:all .15s;text-transform:uppercase}
.j-filter-btn:hover{border-color:rgba(184,134,11,.3);color:var(--gold)}
.j-filter-btn.active{background:rgba(184,134,11,.08);border-color:rgba(184,134,11,.3);color:var(--gold)}
@media(max-width:600px){.j-overview{gap:16px}.itc-exec{gap:12px}.sf-chips{gap:6px}}

/* ── PAGE HEADER (shared: Settings) ── */
.fd-page-header{display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:12px;margin-bottom:14px}
.fd-page-title{font-family:var(--font-display);font-size:22px;font-weight:700;letter-spacing:1px}
.fd-meta{font-family:var(--font-mono);font-size:9px;color:var(--muted2);letter-spacing:.5px}
.fd-refresh-btn{padding:5px 14px;border-radius:2px;border:1px solid var(--line);background:transparent;color:var(--muted2);font-family:var(--font-mono);font-size:9px;letter-spacing:1px;cursor:pointer;transition:all .15s;text-transform:uppercase}
.fd-refresh-btn:hover{color:var(--text);border-color:var(--muted2)}

/* ── NOVA REVIEW PANEL ── */
.itc-review{margin-top:10px;border:1px solid rgba(184,134,11,.15);border-radius:3px;overflow:hidden}
.itc-review-hdr{display:flex;justify-content:space-between;align-items:center;padding:8px 12px;cursor:pointer;background:rgba(184,134,11,.04);transition:background .15s}
.itc-review-hdr:hover{background:rgba(184,134,11,.08)}
.itc-review-hdr-label{font-family:var(--font-mono);font-size:8px;letter-spacing:1.5px;color:var(--gold);text-transform:uppercase}
.itc-review-hdr-ts{font-family:var(--font-mono);font-size:8px;color:var(--muted2)}
.itc-review-body{padding:12px 14px;font-size:12px;color:var(--muted);line-height:1.65;display:none;white-space:pre-wrap}
.itc-review-body.open{display:block}
.nova-gen-btn{font-family:var(--font-mono);font-size:8px;letter-spacing:1px;padding:5px 14px;border-radius:2px;border:1px solid rgba(184,134,11,.3);background:rgba(184,134,11,.06);color:var(--gold);cursor:pointer;transition:all .15s;text-transform:uppercase;margin-top:8px}
.nova-gen-btn:hover{background:rgba(184,134,11,.12);border-color:rgba(184,134,11,.5)}
.nova-gen-btn:disabled{opacity:.5;cursor:not-allowed}
/* behavioral */
.itc-behavioral{margin-top:8px;padding-top:8px;border-top:1px solid var(--line)}
.itc-beh-label{font-family:var(--font-mono);font-size:8px;letter-spacing:1.5px;color:var(--muted2);text-transform:uppercase;margin-bottom:6px}
.beh-flags{display:flex;gap:6px;flex-wrap:wrap}
.beh-flag{font-family:var(--font-mono);font-size:8px;padding:2px 8px;border-radius:2px;background:rgba(192,57,43,.08);color:var(--red);border:1px solid rgba(192,57,43,.2)}
.beh-state{font-family:var(--font-mono);font-size:8px;padding:2px 8px;border-radius:2px;background:rgba(var(--accent-rgb),.08);color:var(--blue);border:1px solid rgba(var(--accent-rgb),.2);display:inline-block;margin-bottom:5px}
.beh-reflection{font-size:11px;color:var(--muted);font-style:italic;margin-top:5px}
/* checkbox flags */
.flag-checks{display:flex;gap:10px;flex-wrap:wrap;margin-top:4px}
.flag-check{display:flex;align-items:center;gap:5px;font-size:12px;color:var(--text);cursor:pointer}
.flag-check input{width:14px;height:14px;cursor:pointer;accent-color:var(--gold)}

/* ── TRADE DETAIL MODAL ── */
.jtd-backdrop{position:fixed;inset:0;background:rgba(0,0,0,.65);z-index:1100;display:flex;align-items:flex-start;justify-content:center;padding:24px;overflow-y:auto}
.jtd-modal{background:var(--panel);border:1px solid var(--line);border-radius:3px;width:100%;max-width:900px;min-height:400px;margin:auto}
.jtd-header{display:flex;justify-content:space-between;align-items:center;padding:18px 24px;border-bottom:1px solid var(--line);gap:12px;flex-wrap:wrap}
.jtd-title{display:flex;gap:8px;align-items:center;flex-wrap:wrap}
.jtd-close{background:none;border:none;font-size:18px;cursor:pointer;color:var(--muted);padding:4px 10px;border-radius:2px}
.jtd-close:hover{color:var(--text)}
.jtd-body{padding:20px 24px;display:grid;gap:16px}
.jtd-screenshot{width:100%;border-radius:3px;border:1px solid var(--line);overflow:hidden;background:var(--panel2)}
.jtd-screenshot img{width:100%;display:block;border-radius:3px}
.jtd-section-label{font-family:var(--font-mono);font-size:8px;letter-spacing:2px;color:var(--muted2);text-transform:uppercase;margin-bottom:10px}
.jtd-two-col{display:grid;grid-template-columns:1fr 1fr;gap:16px}
.jtd-kv-grid{display:grid;grid-template-columns:1fr 1fr;gap:8px}
.jtd-kv{display:flex;flex-direction:column;gap:3px}
.jtd-kv-lab{font-family:var(--font-mono);font-size:8px;color:var(--muted2);letter-spacing:1px;text-transform:uppercase}
.jtd-kv-val{font-size:13px;font-weight:600;color:var(--text)}
.jtd-gate{display:flex;align-items:center;gap:6px;padding:5px 0;border-bottom:1px solid var(--line2)}
.jtd-gate:last-child{border-bottom:none}
.jtd-gate-dot{width:7px;height:7px;border-radius:50%;flex-shrink:0}
.jtd-gate-name{font-family:var(--font-mono);font-size:9px;color:var(--muted);text-transform:uppercase;flex:1}
.jtd-gate-val{font-family:var(--font-mono);font-size:9px;font-weight:700}
/* reasoning timeline */
.jtd-timeline{display:flex;flex-direction:column;gap:0}
.jtd-tl-item{display:flex;gap:12px;align-items:flex-start;padding:8px 0;border-bottom:1px solid var(--line2)}
.jtd-tl-item:last-child{border-bottom:none}
.jtd-tl-dot-col{display:flex;flex-direction:column;align-items:center;padding-top:3px;flex-shrink:0}
.jtd-tl-dot{width:9px;height:9px;border-radius:50%;border:2px solid var(--line);background:var(--panel2);flex-shrink:0}
.jtd-tl-dot.active{background:var(--gold);border-color:var(--gold)}
.jtd-tl-line{width:1px;flex:1;background:var(--line2);min-height:12px;margin-top:3px}
.jtd-tl-content{flex:1;min-width:0}
.jtd-tl-time{font-family:var(--font-mono);font-size:8px;color:var(--muted2);margin-bottom:3px}
.jtd-tl-cmd{font-family:var(--font-mono);font-size:9px;font-weight:700;color:var(--text)}
.jtd-tl-chips{display:flex;gap:6px;flex-wrap:wrap;margin-top:3px}
.jtd-tl-chip{font-family:var(--font-mono);font-size:8px;color:var(--muted2)}
.jtd-tl-chip strong{color:var(--text)}
.jtd-tl-note{font-size:10px;color:var(--muted);font-style:italic;margin-top:3px;line-height:1.4;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
.jtd-review{background:rgba(184,134,11,.04);border:1px solid rgba(184,134,11,.12);border-radius:3px;padding:14px 16px;font-size:12px;color:var(--muted);white-space:pre-wrap;line-height:1.65}
@media(max-width:640px){.jtd-two-col{grid-template-columns:1fr}.jtd-kv-grid{grid-template-columns:1fr}}

/* ── JOURNAL DATE GROUPS ── */
.j-date-group{margin-bottom:20px}
.j-date-label{font-family:var(--font-mono);font-size:9px;letter-spacing:1.5px;color:var(--gold);text-transform:uppercase;font-weight:700;padding:6px 0;border-bottom:1px solid rgba(240,180,41,.15);margin-bottom:10px}
/* ── TOGGLE BUTTONS ── */
.toggle-group{display:flex;gap:6px}
.toggle-btn{flex:1;padding:10px 6px;border-radius:3px;border:1px solid var(--line);background:var(--panel2);color:var(--muted2);font-family:var(--font-mono);font-size:10px;font-weight:700;letter-spacing:.8px;cursor:pointer;transition:all .15s;text-transform:uppercase}
.toggle-btn:hover{border-color:var(--muted2);color:var(--text)}
.toggle-btn.active-long{background:rgba(30,110,65,.1);border-color:var(--green);color:var(--green)}
.toggle-btn.active-short{background:rgba(192,57,43,.08);border-color:var(--red);color:var(--red)}
.toggle-btn.active-win{background:rgba(30,110,65,.1);border-color:var(--green);color:var(--green)}
.toggle-btn.active-loss{background:rgba(192,57,43,.08);border-color:var(--red);color:var(--red)}
.toggle-btn.active-be{background:rgba(184,134,11,.08);border-color:var(--gold);color:var(--gold)}
.toggle-btn.active-live{background:rgba(30,110,65,.1);border-color:var(--green);color:var(--green)}
.toggle-btn.active-paper{background:rgba(126,72,146,.1);border-color:var(--purple);color:var(--purple)}
.toggle-btn.active-model{background:rgba(167,139,250,.14);border-color:#a78bfa;color:#d8ccff}
.jq-chips{display:flex;gap:6px;flex-wrap:wrap}.jq-chips .toggle-btn{flex:1 1 auto;min-width:78px}.jq-chips .toggle-btn[hidden]{display:none}
.jq-hidden{position:absolute;width:1px;height:1px;opacity:0;pointer-events:none;overflow:hidden}
.jq-row{display:grid;grid-template-columns:1fr 1fr;gap:10px}.jq-row3{display:grid;grid-template-columns:1fr 1fr 1fr;gap:8px}
.jq-book-toggle{max-width:260px}.jq-book-toggle .toggle-btn{padding:6px}
.jq-amount{font-size:18px;font-weight:700}
.jq-more{border:1px solid var(--line);border-radius:4px;background:var(--panel2)}
.jq-more>summary{list-style:none;cursor:pointer;display:flex;align-items:baseline;gap:10px;padding:11px 14px;font-family:var(--font-mono);font-size:11px;letter-spacing:1.1px;text-transform:uppercase;color:var(--text)}
.jq-more>summary::-webkit-details-marker{display:none}
.jq-more>summary::before{content:'+';color:#a78bfa;font-weight:700;width:10px}
.jq-more[open]>summary::before{content:'-'}
.jq-more>summary small{font-size:10px;letter-spacing:.2px;text-transform:none;color:var(--muted2)}
.jq-more-body{display:flex;flex-direction:column;gap:12px;padding:4px 14px 14px;border-top:1px solid var(--line);padding-top:14px}

/* ── SCROLLBAR ── */
::-webkit-scrollbar{width:6px;height:6px}
::-webkit-scrollbar-track{background:transparent}
::-webkit-scrollbar-thumb{background:rgba(0,0,0,.12);border-radius:2px}
::-webkit-scrollbar-thumb:hover{background:rgba(0,0,0,.2)}

/* ── RESPONSIVE SHELL ── */
@media(max-width:1023px){
  .app-shell{flex-direction:column}
  .sidebar{
    position:sticky;top:0;left:0;right:0;height:auto;width:100%;
    flex-direction:row;align-items:center;gap:8px;
    padding:8px 12px;overflow-x:auto;overflow-y:visible;
    z-index:500;
  }
  .sidebar-brand{display:none}
  .nav{flex-direction:row;flex:1;gap:6px}
  .tab-btn{
    flex-direction:column;gap:4px;padding:8px 6px;font-size:11px;
    white-space:normal;text-align:center;flex:1;justify-content:center;
  }
  .theme-toggle{width:auto;min-width:108px;white-space:nowrap;text-align:center}
  .main-grid,.stat-grid{grid-template-columns:1fr 1fr}
  .stat-grid{grid-template-columns:repeat(2,1fr)}
}
@media(max-width:767px){
  .wrap{padding:14px 14px 88px}
  .sidebar{
    position:fixed;top:auto;bottom:0;left:0;right:0;
    height:var(--mobile-nav-h);
    border-right:none;border-top:1px solid var(--line);
    box-shadow:0 -2px 10px rgba(0,0,0,.3);
  }
  /* 11px is the meaningful-label typography floor. Navigation labels are
     meaningful labels, not optional kickers, so they may not sit at 9px.
     Letter-spacing is tightened so "NOVA Intelligence" still fits. */
  .tab-btn{font-size:11px;padding:6px 3px;letter-spacing:0;line-height:1.15}
  .tab-btn::before{width:17px;height:17px}
  /* The sidebar's connection chip is a SIDEBAR footer element. Once the
     sidebar becomes the fixed 5-item bottom bar there is no room left for a
     sixth item, and the chip was rendering 21px past the right edge of a
     390px viewport -- its label visibly cut ("Connecte"). The approved
     mobile composition shows five nav items in that bar and nothing else.
     Hidden, not removed: _ovSetConnection() still writes this element's
     class and text every cycle, and the same genuine connection state stays
     visible on Overview itself (#ovIdentityStatus) and, on every other
     page, in the shared .content-header. No state is lost, only the
     duplicate that had nowhere to fit. */
  .sidebar-status{display:none}
  .theme-toggle{width:38px;min-width:38px;padding:0;font-size:0;text-align:center}
  .theme-toggle::before{content:'◐';font-size:18px}
  .main-grid,.stat-grid,.live-strip-row{grid-template-columns:1fr}
  /* Minimum compatibility fix: Overview's Account Summary (4 equal
     columns) and Markets' index-tiles row (5 equal columns) are fixed via
     inline style/CSS and fit their former fixed-width desktop shell, but
     overflow a 390px viewport -- collapse them to 2 columns here without
     touching any page's markup, ids, or labels.

     #dbMarketBoard is deliberately NOT in this list. It is the Overview
     Market Board, whose approved mobile treatment is one full-width quote
     row per instrument (symbol / value / signed change), set further down
     with `.ov-quotes`. Forcing two columns here beat that rule on ID +
     !important and crowded each pair, so a tile's symbol collided with the
     preceding tile's percentage (`+0.95%DXY`). */
  #ovAcctSummary>div,#indexTiles{grid-template-columns:1fr 1fr!important}
  /* .donna-logo's fixed 52px size + 12px letter-spacing (NOVA Intelligence
     page heading) overflows a 390px viewport regardless of live data,
     since the heading text itself is static -- shrink it here only. */
  .donna-logo{font-size:23px;letter-spacing:2px}
}

/* ── RISK BAR PULSE ── */
@keyframes strip-pulse-red {
  0%,100% { border-color:rgba(192,57,43,.2) }
  50%      { border-color:rgba(192,57,43,.55) }
}
@keyframes strip-pulse-yellow {
  0%,100% { border-color:rgba(184,134,11,.15) }
  50%      { border-color:rgba(184,134,11,.45) }
}
.ticker-wrap.risk-high   { animation:strip-pulse-red    2s ease-in-out infinite }
.ticker-wrap.risk-medium { animation:strip-pulse-yellow 2.5s ease-in-out infinite }

@keyframes donnaFadeIn { from { opacity: 0 } to { opacity: 1 } }
body.donna-first-load { animation: donnaFadeIn .3s ease-out both; }

/* ═══════════════════════ OVERVIEW (approved composition) ═══════════════════════
   Command-center hierarchy: page identity -> flat status rail -> hero (Morning
   Brief + session structure) -> secondary band (Performance / Market Driver /
   Primary Catalyst) -> quote board. New rules only -- .panel/.card/.kicker
   above are untouched shared primitives still used by other pages. */

/* ── DESKTOP FIT (1440x1000, DPR 1) ────────────────────────────────────────
   Overview must fit the viewport without vertical scrolling. The dominant
   waste was double spacing: `.vstack` already applies `gap:16px` between its
   children, yet every Overview band ALSO carried its own margin-bottom, so
   each seam was spaced twice (~72px of pure duplication). Collapsing the
   redundant margins and letting the grid gap own the rhythm removes that
   without shrinking a single component or losing any content.
   Scoped to Overview so no other page's spacing changes. */
#page-dashboard .vstack{gap:14px}
#page-dashboard .ov-page-id,
#page-dashboard .ov-rail,
#page-dashboard .ov-hero,
#page-dashboard .ov-second,
#page-dashboard .ov-board{margin-bottom:0}
/* The shared shell reserves 40px below the footer and 24px above it, which
   is generous scroll padding -- unnecessary on a page designed to fit.
   Desktop only: below 768px the nav is FIXED to the bottom edge, and the
   mobile `.wrap` rule's 88px of bottom padding is what keeps the last row
   (Market Board's final tile) from sitting underneath it. This override is
   declared after that media block, so leaving it unscoped would win the
   cascade on mobile and re-occlude the tile by ~14px. */
@media(min-width:768px){
  .wrap:has(> #page-dashboard.active){padding-bottom:18px}
}
.wrap:has(> #page-dashboard.active) > .footer{margin-top:12px}

/* Region titles are now semantic h2/h3 rather than styled divs. Reset the
   UA's default margin/size so promoting the tag changed no visual. */
.ov-sl .name,.ov-region .rl,.ov-board .bl h2{margin:0;font-size:inherit;font-weight:inherit}
.ov-board .bl h2{font:inherit;letter-spacing:inherit;text-transform:inherit;color:inherit}

.ov-page-id{
  display:flex;align-items:flex-end;justify-content:space-between;
  gap:16px;flex-wrap:wrap;margin-bottom:12px;
}
.ov-id-right{display:flex;align-items:center;gap:12px;flex-wrap:wrap;padding-bottom:3px}
/* Genuine backend connection state, mirrored from the sidebar. */
.ov-conn{
  display:inline-flex;align-items:center;gap:7px;
  font-family:var(--font-mono);font-size:11px;font-weight:700;
  letter-spacing:1px;text-transform:uppercase;color:var(--muted2);
}
.ov-conn .d{width:7px;height:7px;border-radius:50%;background:var(--muted2);flex-shrink:0}
.ov-conn.online{color:var(--green)}.ov-conn.online .d{background:var(--green)}
.ov-conn.offline{color:var(--red)}.ov-conn.offline .d{background:var(--red)}
/* Application version -- optional uppercase kicker, so 10px is permitted. */
/* Version/build identity is meaningful metadata, not an optional kicker, so it
   sits on the 11px floor. Letter-spacing eased 1px -> .8px so the longer glyph
   run still fits beside the connection badge without wrapping the identity row. */
.ov-ver{
  font-family:var(--font-mono);font-size:11px;letter-spacing:.8px;
  color:var(--muted2);text-transform:uppercase;
}
.ov-page-id .ov-kicker{
  font-family:var(--font-mono);font-size:11px;letter-spacing:2px;
  color:var(--muted2);text-transform:uppercase;margin-bottom:7px;
}
.ov-page-id h1{
  font-size:30px;font-weight:700;letter-spacing:.2px;margin:0;
  font-family:var(--font-display);color:var(--text);
}

/* ── STATUS RAIL: flat terminal band, not KPI cards ── */
.ov-rail{
  display:grid;grid-template-columns:repeat(4,1fr);
  border-top:1px solid var(--line);border-bottom:1px solid var(--line2);
  margin-bottom:16px;
}
.ov-rail .ri{padding:12px 18px 13px}
.ov-rail .ri + .ri{border-left:1px solid var(--line2)}
.ov-rail .ri:first-child{padding-left:2px}
.ov-rail .ri .l{
  display:flex;align-items:center;gap:7px;font-size:11px;letter-spacing:1px;
  color:var(--muted2);text-transform:uppercase;margin-bottom:5px;
}
.ov-rail .ri .l .d{width:6px;height:6px;border-radius:50%;flex-shrink:0}
.ov-rail .ri .v{font-size:18px;font-weight:700;line-height:1.2;font-family:var(--font-display)}
/* The rail's supporting line is explanatory prose ("Trending higher --
   momentum environment, tech leading"), not a label or a kicker, so it takes
   the 13px reading floor rather than the 11px label floor. */
.ov-rail .ri .s{font-size:13px;color:var(--muted);margin-top:3px;line-height:1.4}

/* ── HERO: one surface, two panes -- Morning Brief (primary) + session structure ── */
.ov-hero{
  background:var(--panel);border:1px solid var(--line);border-radius:var(--radius);
  box-shadow:0 12px 32px rgba(0,0,0,.35);
  display:grid;grid-template-columns:1.5fr 1fr;
  margin-bottom:16px;overflow:hidden;
}
.ov-brief{padding:20px 26px 16px;display:flex;flex-direction:column;min-width:0}
.ov-brief .ov-sl{display:flex;align-items:baseline;gap:12px;margin-bottom:12px;flex-wrap:wrap}
.ov-brief .ov-sl .name{
  font-family:var(--font-mono);font-size:11.5px;font-weight:700;letter-spacing:1.6px;
  color:var(--gold);text-transform:uppercase;
}
.ov-brief .ov-sl .meta{font-family:var(--font-mono);font-size:11px;color:var(--muted2)}
/* Brief headline -- the engine's real `thesis`, given the approved
   editorial weight instead of being buried in a monospace block. */
.ov-mb-headline{
  font-family:var(--font-display);font-size:19px;font-weight:700;
  line-height:1.26;color:var(--text);margin:0 0 8px;letter-spacing:.2px;
}
/* Proportional body (was a monospace <pre>): real paragraphs and lists. */
.ov-brief-body{font-size:13.5px;line-height:1.6;color:var(--muted);margin:0}
.ov-brief-body p{margin:0 0 8px}
.ov-brief-body p:last-child{margin-bottom:0}
.ov-brief-body .ov-mb-list{list-style:none;margin:0 0 8px;padding:0}
.ov-brief-body .ov-mb-list li{padding:3px 0 3px 14px;position:relative}
.ov-brief-body .ov-mb-list li::before{content:'';position:absolute;left:2px;top:11px;width:5px;height:1.5px;background:var(--blue)}
/* Structured engine sections (THESIS / PARTICIPATION / MACRO). The engine
   emits these as labelled lines; rendering them as a description list makes
   the label a real label -- semantically and visually -- and lets the value
   read as proportional prose instead of a machine-style run-on. Only the
   LABEL is transformed for display (title case); the value is rendered
   exactly as the engine emitted it. */
.ov-brief-body .ov-mb-sections{
  display:grid;grid-template-columns:auto 1fr;gap:3px 14px;margin:0 0 8px;
}
.ov-brief-body .ov-mb-sections dt{
  font-family:var(--font-mono);font-size:11px;letter-spacing:.7px;
  color:var(--muted2);text-transform:uppercase;font-weight:700;
  white-space:nowrap;line-height:1.55;
}
.ov-brief-body .ov-mb-sections dd{margin:0;font-size:13.5px;line-height:1.55;color:var(--muted)}
/* Facts footer -- only fields the endpoint genuinely returned. */
/* The facts carry full sentences ("Contest resolves bullish if PDH holds and
   RVOL expands above 1.0"), so the VALUE side is reading content and takes the
   13px floor. Their `b` labels stay on the 11px label floor above. */
.ov-mb-footer{
  margin-top:9px;padding-top:8px;border-top:1px solid var(--line2);
  display:flex;flex-wrap:wrap;gap:4px 18px;font-size:13px;line-height:1.45;color:var(--muted);
}
/* Draw / Watch / Confidence each name the value beside them, so they are
   meaningful labels and take the 11px floor -- not the 10.5px they carried,
   which an element-only audit had missed because the text sits in a bare <b>. */
.ov-mb-fact b{
  font-family:var(--font-mono);font-size:11px;letter-spacing:.7px;
  color:var(--muted2);text-transform:uppercase;font-weight:700;margin-right:5px;
}
/* The provenance disclosure previously lived here as its own content line.
   It now rides the section kicker's meta span (approved treatment), so this
   rule has no element left to style and is removed rather than left dead. */
.ov-structure{
  border-left:1px solid var(--line);
  background:linear-gradient(180deg,rgba(var(--accent-rgb),.04),transparent 40%);
  padding:20px 24px 16px;display:flex;flex-direction:column;min-width:0;
}
/* Approved treatment: a mono uppercase blue kicker, matching MORNING BRIEF's
   gold one on the other side of the same surface. The Morning Brief rule is
   scoped to `.ov-brief`, so `.ov-structure`'s heading was inheriting nothing
   but the size reset and rendering as proportional sentence case. */
.ov-structure .ov-sl .name{
  font-family:var(--font-mono);font-size:11.5px;font-weight:700;letter-spacing:1.6px;
  color:var(--blue-text);text-transform:uppercase;
}
.ov-px-now{display:flex;align-items:baseline;gap:12px;margin:2px 0 4px;flex-wrap:wrap}
/* Freshness chip flush right on the price row. `margin-left:auto` only
   applies once it shares that row; if the row wraps on a narrow viewport the
   chip simply drops beneath the price rather than overlapping it. */
.ov-px-now .ov-fresh{margin-left:auto;align-self:center}
.ov-px-now .sym{font-size:12px;letter-spacing:1.5px;color:var(--muted2);font-family:var(--font-mono)}
.ov-px-now .px{font-family:var(--font-mono);font-size:28px;font-weight:700;letter-spacing:-.5px}
.ov-px-now .chg{font-family:var(--font-mono);font-size:13px;font-weight:700}
.ov-ladder{position:relative;flex:1;min-height:190px;margin:12px 0 4px}
.ov-ladder::before{content:'';position:absolute;left:7px;top:6px;bottom:6px;width:1px;background:var(--line2)}
.ov-lvl{position:absolute;left:0;right:0;display:flex;align-items:center;gap:10px;transform:translateY(-50%)}
.ov-lvl .tick{width:15px;height:1px;background:var(--line2);flex-shrink:0}
.ov-lvl .nm{font-family:var(--font-mono);font-size:11.5px;letter-spacing:.7px;color:var(--muted);width:96px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;flex-shrink:0}
.ov-lvl .pr{font-family:var(--font-mono);font-size:12.5px;color:var(--muted);flex:1}
.ov-lvl .st{font-family:var(--font-mono);font-size:11px;letter-spacing:.7px;text-transform:uppercase}
.ov-lvl.draw .nm,.ov-lvl.draw .pr{color:var(--gold);font-weight:700}
.ov-lvl.draw .st{color:var(--gold)}
.ov-lvl.swept .st{color:var(--muted2)}
.ov-lvl.untapped .st{color:var(--green)}
.ov-lvl.now .tick{width:15px;height:3px;background:var(--blue);box-shadow:0 0 8px rgba(var(--accent-rgb),.8)}
.ov-lvl.now .nm{color:var(--blue-text);font-weight:700}
.ov-lvl.now .pr{color:var(--text);font-weight:700}

/* ── SECONDARY BAND: Performance | Market Driver | Primary Catalyst ── */
.ov-second{
  background:var(--panel);border:1px solid var(--line);border-radius:var(--radius);
  display:grid;grid-template-columns:1.15fr 1fr 1fr;margin-bottom:16px;
}
.ov-region{padding:16px 22px 14px;min-width:0}
.ov-region + .ov-region{border-left:1px solid var(--line)}
.ov-region .rl{
  font-family:var(--font-mono);font-size:11px;font-weight:700;letter-spacing:1.4px;
  color:var(--muted2);text-transform:uppercase;margin-bottom:12px;
}
.ov-pnl-line{display:flex;align-items:baseline;gap:12px;margin-bottom:4px;flex-wrap:wrap}
.ov-pnl-line .big{font-family:var(--font-mono);font-size:24px;font-weight:700}
.ov-pnl-line .lab{font-size:11px;letter-spacing:.7px;color:var(--muted2);text-transform:uppercase}
.ov-perf-sub{font-size:12.5px;color:var(--muted);margin-bottom:11px}
.ov-perf-sub b{color:var(--text);font-family:var(--font-mono);font-weight:700}
.ov-act-list{border-top:1px solid var(--line2);padding-top:4px}
.ov-act-row{
  display:flex;align-items:center;gap:10px;padding:7px 0;
  border-bottom:1px solid var(--line2);font-size:13px;
}
.ov-act-row:last-child{border-bottom:none;padding-bottom:0}
.ov-act-row .sym{font-weight:700;width:30px}
.ov-act-row .dir{font-family:var(--font-mono);font-size:11px;letter-spacing:.6px;width:50px}
.ov-act-row .amt{margin-left:auto;font-family:var(--font-mono);font-size:13px;font-weight:700}
.ov-regime-line{font-size:15.5px;font-weight:700;color:var(--blue-text);margin-bottom:10px}
/* Restored approved hierarchy: driver headline above its bullets. */
.ov-drv-head{
  font-family:var(--font-display);font-size:16px;font-weight:700;
  color:var(--blue-text);line-height:1.3;margin-bottom:8px;
}
.ov-drv{list-style:none;margin:0;padding:0}
.ov-drv li{font-size:13px;color:var(--muted);line-height:1.5;padding:4px 0 4px 15px;position:relative}
.ov-drv li::before{content:'';position:absolute;left:2px;top:11px;width:5px;height:1.5px;background:var(--blue)}
/* Empty / unavailable / loading copy. 13px = the explanatory-content floor. */
.ov-drv li.ov-none::before{display:none}
.ov-none{font-size:13px;color:var(--muted2);line-height:1.5}
.ov-err{font-size:13px;color:var(--red);line-height:1.5}
.ov-cat-h{font-size:14px;font-weight:700;color:var(--text);line-height:1.38;margin-bottom:6px}
.ov-cat-p{font-size:13px;color:var(--muted);line-height:1.5;margin-bottom:10px}
.ov-senti{height:5px;border-radius:3px;background:var(--panel2);overflow:hidden;margin-bottom:6px}
.ov-senti .fill{height:100%;background:linear-gradient(90deg,var(--blue),var(--ai))}
.ov-senti-l{font-size:11px;color:var(--muted2);display:flex;justify-content:space-between}
.ov-senti-l .mid{color:var(--muted)}

/* ── QUOTE BOARD: flat rail, not cards-in-a-card ──
   Styles the EXISTING .db-market-tile/.db-tile-* hooks that renderDashboard()
   in ui/scripts.py already targets via querySelector -- no JS change needed,
   only the visual treatment of the tile the script already fills in. */
.ov-board{border-top:1px solid var(--line2);padding-top:12px;margin-bottom:12px}
.ov-board .bl{
  font-family:var(--font-mono);font-size:11px;font-weight:700;letter-spacing:1.4px;
  color:var(--muted2);text-transform:uppercase;margin-bottom:11px;
  display:flex;gap:12px;align-items:center;
}
.ov-quotes{display:grid;grid-template-columns:repeat(5,1fr)}
.ov-quotes .db-market-tile{padding:2px 22px 4px;position:relative;text-align:left}
.ov-quotes .db-market-tile + .db-market-tile{border-left:1px solid var(--line2)}
.ov-quotes .db-market-tile:first-child{padding-left:2px}
.ov-quotes .db-tile-sym{font-family:var(--font-mono);font-size:11px;letter-spacing:1.1px;color:var(--muted2);margin-bottom:6px}
.ov-quotes .db-tile-val{font-family:var(--font-mono);font-size:21px;font-weight:700;letter-spacing:-.3px;line-height:1.1}
.ov-quotes .db-tile-pct{font-family:var(--font-mono);font-size:12px;font-weight:700;margin-top:4px}

/* ── Catalyst sentiment badge: base look here, JS sets color/background per data ── */
.ov-sent-badge{
  display:inline-block;padding:3px 10px;border-radius:2px;
  font-family:var(--font-mono);font-size:11px;font-weight:700;
  background:var(--panel2);color:var(--muted2);
}

/* ── DATA-FRESHNESS TAGS: shared vocabulary for current/delayed/stale/unavailable/prototype ── */
.ov-fresh{
  font-family:var(--font-mono);font-size:11px;letter-spacing:.5px;padding:2px 8px;
  border-radius:2px;text-transform:uppercase;font-weight:700;
  display:inline-flex;align-items:center;gap:5px;
}
.ov-fresh .fd{width:5px;height:5px;border-radius:50%;flex-shrink:0}
/* Freshness states. The chip's TEXT always names the state; these colours
   are redundant reinforcement only, never the sole carrier of meaning.
   'cached', 'nofresh' and 'failure' are distinct from 'live' by design --
   cached/undetermined data must never be able to render as live. */
.ov-fresh.live{background:var(--green2);color:var(--green)}.ov-fresh.live .fd{background:var(--green)}
.ov-fresh.cached{background:rgba(var(--accent-rgb),.12);color:var(--blue)}.ov-fresh.cached .fd{background:var(--blue)}
.ov-fresh.stale{background:rgba(224,171,78,.12);color:var(--gold)}.ov-fresh.stale .fd{background:var(--gold)}
.ov-fresh.delayed{background:rgba(224,171,78,.12);color:var(--gold)}.ov-fresh.delayed .fd{background:var(--gold)}
.ov-fresh.nofresh{background:var(--panel2);color:var(--muted)}.ov-fresh.nofresh .fd{background:var(--muted)}
.ov-fresh.failure{background:var(--red2);color:var(--red)}.ov-fresh.failure .fd{background:var(--red)}
.ov-fresh.loading{background:var(--panel2);color:var(--muted2)}.ov-fresh.loading .fd{background:var(--muted2)}
.ov-fresh.unavailable{background:var(--panel2);color:var(--muted2)}.ov-fresh.unavailable .fd{background:var(--muted2)}
.ov-fresh.proto{background:var(--ai2);color:var(--ai-text)}.ov-fresh.proto .fd{background:var(--ai)}

/* Status-rail dots have no colour of their own -- renderDashboard() paints
   each from the state it represents. Neutral is the honest resting value
   before any state has arrived, and the fixed value for Session (which is
   informational, not a good/bad grade). */
.ov-rail .ri .l .d{background:var(--muted2)}
.ov-rail .ri .l .d.neutral{background:var(--blue)}
/* "derived from Regime" states where Market Tone comes from, which makes it
   source/provenance information rather than an optional kicker -- so it takes
   the 11px floor. It stays visually subordinate to the cell's own label through
   colour and weight, not through undersized type. */
.ov-rail .ri .l .drv{
  font-size:11px;letter-spacing:.3px;color:var(--muted2);
  text-transform:uppercase;font-weight:600;margin-left:6px;
}

/* ── Overview-only suppression of the legacy shell chrome ──────────────────
   `.content-header` (v5.0 // LIVE MARKET CORE + ONLINE badge) and
   `.live-strip-row` (ticker + session chip) are rendered by the shared shell
   above EVERY page, but neither appears in Overview's approved composition --
   Overview opens on its own page-identity block. They are hidden here for
   Overview only, via :has() on the active page, so they remain present and
   fully functional on Journal / Markets / NOVA Intelligence / Settings.
   Hidden rather than removed: renderDashboard() still writes to #liveStrip
   and #sessionVal, and those writes must keep succeeding. */
.wrap:has(> #page-dashboard.active) > .content-header,
.wrap:has(> #page-dashboard.active) > .live-strip-row,
.wrap:has(> #page-journal.active) > .content-header,
.wrap:has(> #page-journal.active) > .live-strip-row,
.wrap:has(> #page-news.active) > .content-header,
.wrap:has(> #page-news.active) > .live-strip-row,
.wrap:has(> #page-assistant.active) > .content-header,
.wrap:has(> #page-assistant.active) > .live-strip-row,
.wrap:has(> #page-assistant.active) > .footer{display:none}

@media(max-width:1023px){
  .ov-rail{grid-template-columns:1fr 1fr}
  .ov-rail .ri:nth-child(2n+1){padding-left:2px}
  .ov-rail .ri:nth-child(2n){border-left:1px solid var(--line2)}
  .ov-rail .ri:nth-child(1),.ov-rail .ri:nth-child(2){border-bottom:1px solid var(--line2)}
  .ov-hero{grid-template-columns:1fr}
  .ov-structure{border-left:none;border-top:1px solid var(--line)}
  .ov-second{grid-template-columns:1fr}
  .ov-region + .ov-region{border-left:none;border-top:1px solid var(--line)}
}
@media(max-width:767px){
  .ov-brief{padding:16px 18px 14px}
  .ov-structure{padding:16px 18px 14px}
  .ov-px-now .px{font-size:24px}
  /* A 390px column is too narrow for a label/value pair side by side once
     the label is "PARTICIPATION", so the sections stack: label above value.
     Neither is shrunk -- the label stays on the 11px floor and the value on
     the 13.5px reading size. */
  .ov-brief-body .ov-mb-sections{grid-template-columns:1fr;gap:0}
  .ov-brief-body .ov-mb-sections dd{margin-bottom:8px}
  .ov-brief-body .ov-mb-sections dd:last-child{margin-bottom:0}
  /* In the 2-up rail the cell is too narrow to hold "MARKET TONE" and its
     provenance on one line, so the two interleaved mid-phrase. Giving the
     provenance its own line keeps both readable without dropping the
     disclosure or shrinking it below the 11px floor.
     `.l` is a flex row, so `display:block` alone still left the provenance
     as a flex sibling that wrapped mid-phrase beside the label
     ("MARKET | DERIVED / TONE | FROM / | REGIME"). `flex:0 0 100%` on a
     wrapping row is what actually breaks it onto its own line. */
  .ov-rail .ri .l{flex-wrap:wrap}
  .ov-rail .ri .l .drv{display:block;flex:0 0 100%;margin-left:0;margin-top:2px}
  /* Approved mobile quote board: one full-width row per instrument --
     symbol rail left, value carrying the row, signed change flush right.
     Every part is nowrap and the value column is the only flexible one, so
     a long value pushes the row's own spacing rather than overrunning the
     change beside it. Touch-safe row height comes from the 10px padding. */
  .ov-quotes{grid-template-columns:1fr}
  .ov-quotes .db-market-tile{
    display:flex;align-items:baseline;gap:12px;padding:10px 2px;
    border-left:none !important;border-bottom:1px solid var(--line2);
  }
  .ov-quotes .db-market-tile:last-child{border-bottom:none}
  .ov-quotes .db-tile-sym{margin-bottom:0;width:46px;flex:none;white-space:nowrap}
  .ov-quotes .db-tile-val{font-size:19px;flex:1;min-width:0;white-space:nowrap}
  .ov-quotes .db-tile-pct{margin-top:0;flex:none;text-align:right;white-space:nowrap}
}

/* ═══════════════════════ JOURNAL (approved composition) ═══════════════════
   Mirrors artifact b22fcc6b frame 2 (desktop) and f1b6ec63 frames 4-6
   (mobile): identity row -> flat performance rail -> filter chips -> two
   balanced columns (ledger + breakdown + daily P&L on the left, sticky trade
   review on the right). New `.jn-*` rules only; the legacy `.j-*`/`.jtd-*`
   primitives are untouched because the Log Trade and Trade Detail modals
   still use them. */

.jn-sr-only{
  position:absolute;width:1px;height:1px;padding:0;margin:-1px;overflow:hidden;
  clip:rect(0 0 0 0);white-space:nowrap;border:0;
}

/* ── DESKTOP FIT (1440x1000, DPR 1) ───────────────────────────────────────
   `.vstack` already applies gap:16px between its children, so a band that
   ALSO carries its own margin-bottom is spaced twice -- the same duplication
   Overview had. Four seams were costing ~110px instead of ~56px. Collapsing
   the redundant margins and letting the grid gap own the rhythm recovers the
   difference without shrinking a single component or dropping any content.
   Scoped to Journal so no other page's spacing changes. */
#page-journal .vstack{gap:14px}
#page-journal > .vstack > .jn-page-id,
#page-journal > .vstack > .jn-rail,
#page-journal > .vstack > .jn-rail-note,
#page-journal > .vstack > .jn-filters{margin-bottom:0}
#page-journal > .vstack > .jn-rail-note{margin-top:0}
/* Journal is a scrolling page, not a fits-in-one-screen page, so it keeps the
   shared shell's scroll padding rather than Overview's tightened value. */

/* ── Identity row ── */
.jn-page-id{
  display:flex;align-items:flex-end;justify-content:space-between;
  gap:16px;flex-wrap:wrap;margin-bottom:12px;
}
.jn-page-id .jn-id-left{margin-right:auto}
.jn-kicker{
  font-family:var(--font-mono);font-size:11px;letter-spacing:2px;
  color:var(--muted2);text-transform:uppercase;margin-bottom:5px;
}
.jn-page-id h1{
  font-family:var(--font-display);font-size:38px;font-weight:500;
  letter-spacing:-.7px;margin:0;line-height:1.05;color:var(--text);
}
.jn-id-meta{display:flex;align-items:center;gap:12px;flex-wrap:wrap;padding-bottom:3px}
.jn-conn{
  display:inline-flex;align-items:center;gap:7px;
  font-family:var(--font-mono);font-size:11px;letter-spacing:1px;
  text-transform:uppercase;color:var(--muted2);
}
.jn-conn .d{width:7px;height:7px;border-radius:50%;background:var(--muted2);flex-shrink:0}
.jn-conn.online{color:var(--green)}.jn-conn.online .d{background:var(--green)}
.jn-conn.offline{color:var(--red)}.jn-conn.offline .d{background:var(--red)}
.jn-ver{
  font-family:var(--font-mono);font-size:11px;letter-spacing:1px;
  color:var(--muted2);text-transform:uppercase;
}
.jn-action{
  font-family:var(--font-mono);font-size:11.5px;font-weight:700;letter-spacing:1.2px;
  text-transform:uppercase;padding:11px 20px;min-height:44px;
  border-radius:3px;border:1px solid var(--blue);background:rgba(var(--accent-rgb),.1);
  color:var(--blue-text);cursor:pointer;transition:background .15s;
}
.jn-action:hover{background:rgba(var(--accent-rgb),.18)}

/* ── Performance rail ── */
.jn-rail{
  display:grid;grid-template-columns:repeat(5,1fr);
  border-top:1px solid var(--line2);border-bottom:1px solid var(--line2);
  margin-bottom:12px;
}
.jn-rail .ri{padding:12px 18px 13px}
.jn-rail .ri + .ri{border-left:1px solid var(--line2)}
.jn-rail .ri:first-child{padding-left:2px}
.jn-rail .ri .l{
  font-size:11px;letter-spacing:1px;color:var(--muted2);
  text-transform:uppercase;margin-bottom:5px;
}
.jn-rail .ri .v{
  font-family:var(--font-mono);font-size:21px;font-weight:700;
  line-height:1.2;letter-spacing:-.3px;color:var(--text);
}
.jn-rail .ri .v.up{color:var(--green)}
.jn-rail .ri .v.down{color:var(--red)}
.jn-rail .ri .v.flat{color:var(--muted)}
/* A small-sample reading is never given the confident treatment. */
.jn-rail .ri .v.lowsample{color:var(--muted)}
.jn-rail .ri .s{font-size:13px;color:var(--muted);margin-top:3px;line-height:1.4}
/* The caveat repeats what the rail already says, so it is a footnote hanging
   off the rail -- one line, no fill, no card. The leading marker carries the
   warning without relying on colour. */
.jn-rail-note{
  font-size:13px;color:var(--muted);line-height:1.45;margin:-6px 0 10px;
  padding:0 2px;display:flex;align-items:baseline;gap:7px;
}
.jn-rail-note::before{
  /* Literal glyph rather than a CSS hex escape: this stylesheet lives
     inside a Python string, where a backslash followed by digits is read
     as an octal escape and the marker arrives mangled. */
  content:'⚠';font-size:12px;color:var(--gold);flex-shrink:0;line-height:1;
}

/* ── Filter chips ── */
.jn-filters{display:flex;flex-wrap:wrap;gap:8px 18px;margin-bottom:14px;align-items:center}
.jn-fgroup{display:flex;flex-wrap:wrap;gap:6px;align-items:center}
.jn-fglabel{
  font-family:var(--font-mono);font-size:11px;letter-spacing:1px;
  text-transform:uppercase;color:var(--muted2);margin-right:3px;
}
/* A dimension the records cannot support is shown, disabled, with the reason
   stated -- never hidden silently and never filled with invented options. */
.jn-fgroup.is-disabled{opacity:.75}
.jn-fnone{font-size:12.5px;color:var(--muted2);font-style:italic}
.jn-chip{
  font-family:var(--font-mono);font-size:11px;letter-spacing:.8px;
  padding:8px 14px;min-height:36px;border-radius:2px;
  border:1px solid var(--line);background:var(--panel2);color:var(--muted);
  cursor:pointer;transition:all .15s;
}
.jn-chip:hover{border-color:var(--muted2);color:var(--text)}
.jn-chip.active{background:rgba(var(--accent-rgb),.14);border-color:var(--gold);color:var(--gold);font-weight:700}

/* ── Two-column body ── */
.jn-main{display:grid;grid-template-columns:minmax(0,1.48fr) minmax(380px,1fr);gap:16px;align-items:start}
.jn-left,.jn-right{display:flex;flex-direction:column;gap:16px;min-width:0}

/* ── Ledger ── */
.jn-ledger-wrap{
  background:var(--panel);border:1px solid var(--line);border-radius:2px;
  padding:6px 0 0;overflow:hidden;
}
.jn-ledger-scroll{overflow-x:auto}
.jn-ledger{width:100%;border-collapse:collapse;font-size:13px;min-width:0}
.jn-ledger thead th{
  font-family:var(--font-mono);font-size:11px;letter-spacing:1px;
  text-transform:uppercase;color:var(--muted2);font-weight:700;text-align:left;
  padding:9px 12px;border-bottom:1px solid var(--line2);white-space:nowrap;
}
.jn-ledger th.num,.jn-ledger td.num{text-align:right}
.jn-ledger td{padding:10px 12px;border-bottom:1px solid var(--line2);vertical-align:middle}
.jn-ledger tbody tr:last-child td{border-bottom:none}
.jn-row{cursor:pointer;transition:background .12s;position:relative}
.jn-row:hover{background:var(--panel2)}
.jn-row.selected{background:rgba(var(--accent-rgb),.09)}
/* Selection is carried by a left rail AND a background, so it never depends
   on colour perception alone. */
.jn-row.selected td:first-child{box-shadow:inset 3px 0 0 var(--gold)}
.jn-row .jn-d{font-family:var(--font-mono);font-size:12.5px;color:var(--text);display:block}
.jn-row .jn-t{font-family:var(--font-mono);font-size:11px;color:var(--muted2);display:block;margin-top:2px}
.jn-instr{font-weight:700;font-size:13.5px}
.jn-dir{
  font-family:var(--font-mono);font-size:11px;font-weight:700;letter-spacing:.8px;
  padding:2px 7px;border-radius:2px;
}
.jn-dir.long{background:var(--green2);color:var(--green)}
.jn-dir.short{background:var(--red2);color:var(--red)}
.jn-res{font-family:var(--font-mono);font-size:13px;font-weight:700;white-space:nowrap}
.jn-res.up,.up{color:var(--green)}
.jn-res.down,.down{color:var(--red)}
.jn-res.flat,.flat{color:var(--muted)}
.jn-mark{margin-right:4px;font-size:11px}
.jn-ledger td.ses{font-family:var(--font-mono);font-size:11px;color:var(--muted);text-align:right;white-space:nowrap}
.jn-th-abbr{display:none}
.jn-ledger td.jn-setup{font-family:var(--font-mono);font-size:11px;letter-spacing:.4px;color:var(--text);white-space:nowrap}
.jn-untagged{color:var(--gold);opacity:.85}
.jn-ledger td.note{max-width:190px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;color:var(--muted);font-size:12px}
.jn-ledger th.note{text-align:left}
.jn-rv-block .jn-empty-box{border:none;background:none;padding:2px 0;text-align:left;font-size:12px;color:var(--muted2)}
.jn-rv-block .jn-empty-box span{display:none}
.jn-missing{margin:10px 0 2px;font-family:var(--font-mono);font-size:10.5px;letter-spacing:.2px;color:var(--muted2)}
.jq-more>summary span{white-space:nowrap}
.jn-dim{color:var(--muted2)}
.jn-none{font-size:13px;color:var(--muted2);line-height:1.5;padding:18px 12px;text-align:center}
.jn-err{font-size:13px;color:var(--red);line-height:1.5;padding:18px 12px;text-align:center}
.jn-ledger-foot{
  font-size:12.5px;color:var(--muted);padding:10px 12px;
  border-top:1px solid var(--line2);
}
.jn-ledger-foot b{font-family:var(--font-mono)}

/* ── Breakdown ── */
.jn-breakdown,.jn-daily{
  background:var(--panel);border:1px solid var(--line);border-radius:2px;
  padding:14px 18px 16px;
}
.jn-sec-head{
  display:flex;align-items:baseline;justify-content:space-between;gap:12px;
  flex-wrap:wrap;margin-bottom:12px;padding-bottom:8px;border-bottom:1px solid var(--line2);
}
.jn-sec-head h2{
  font-family:var(--font-mono);font-size:11.5px;font-weight:700;letter-spacing:1.6px;
  color:var(--gold);text-transform:uppercase;margin:0;
}
.jn-sec-head .meta{font-family:var(--font-mono);font-size:11px;color:var(--muted2)}
.jn-bd-grid{display:grid;grid-template-columns:1fr 1fr;gap:16px 22px}
.jn-bd-block h3{
  font-family:var(--font-mono);font-size:11px;letter-spacing:1px;
  text-transform:uppercase;color:var(--muted2);margin:0 0 8px;font-weight:700;
}
.jn-bars{display:flex;flex-direction:column;gap:6px}
.jn-bar-row{display:grid;grid-template-columns:minmax(60px,auto) 1fr auto;gap:10px;align-items:center}
.jn-bar-lab{font-size:13px;color:var(--muted);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.jn-bar-lab.jn-absent{font-style:italic;color:var(--muted2)}
.jn-bar-track{height:6px;border-radius:3px;background:var(--panel2);overflow:hidden}
.jn-bar-fill{height:100%;background:var(--gold);border-radius:3px}
.jn-bar-fill.up{background:var(--green)}
.jn-bar-fill.down{background:var(--red)}
.jn-bar-val{font-family:var(--font-mono);font-size:12.5px;font-weight:700;white-space:nowrap;color:var(--text)}
.jn-n{font-size:11px;color:var(--muted2);font-weight:400;margin-left:3px}
.jn-bd-note{font-size:13px;color:var(--muted2);line-height:1.5;margin-top:8px}

/* ── Daily P&L ── */
/* ── Daily Net P&L ──────────────────────────────────────────────────────
   A plotting surface rather than a row of bars: gridlines on the quarters, a
   heavier zero line, axis values only where the scale actually reaches, and
   dates along the bottom. The aggregation behind it is unchanged -- the chart
   draws the sessions that exist and leaves the rest of the timeline alone. */
.jn-daily-chart{
  display:grid;grid-template-columns:minmax(0,1fr);
  grid-template-rows:auto auto;
}
.jn-daily-chart.is-empty{display:block}

/* Y axis */
.jn-dp-yax{grid-column:1;grid-row:1;padding:20px 0;display:flex;align-items:stretch;z-index:3;pointer-events:none}
.jn-dp-yin{position:relative;width:100%;height:var(--plot-h,168px)}
.jn-dp-yin span{
  position:absolute;left:10px;transform:translateY(-50%);
  font-family:var(--font-mono);font-size:11px;color:var(--muted2);
  white-space:nowrap;letter-spacing:.2px;
}

/* The surface itself: seated slightly below the card, not floating on it. */
.jn-dp-surface{
  grid-column:1;grid-row:1;position:relative;padding:20px 12px 20px 58px;
  border:1px solid var(--line2);border-radius:3px;
  background:
    linear-gradient(180deg, rgba(255,255,255,.022), rgba(255,255,255,0) 42%),
    var(--panel2);
  box-shadow:inset 0 1px 0 rgba(255,255,255,.035);
}
.jn-dp-inner{position:relative;height:var(--plot-h,168px)}
.jn-dp-gl{position:absolute;left:0;right:0;height:1px;background:var(--line2);opacity:.55}
/* The baseline is the one line that carries meaning, so it outweighs the grid. */
.jn-zero{position:absolute;left:0;right:0;top:var(--pos,100%);height:1px;background:var(--muted2);z-index:2}

/* Bars. Sparse histories use a compact centred track instead of stretching
   two consecutive dates across the whole card. The track grows by session
   and naturally reaches the full plot width as history fills in. */
.jn-dp-bars{
  position:absolute;top:0;bottom:0;left:50%;width:min(100%,var(--track-w,96px));
  transform:translateX(-50%);display:grid;
  grid-template-columns:repeat(var(--n,1),minmax(0,1fr));z-index:1;
}
.jn-dp-bar{
  grid-column:var(--i);position:relative;display:block;
  background:none;border:0;padding:0;margin:0 auto;width:100%;max-width:78px;
  cursor:pointer;font:inherit;color:inherit;
}
.jn-dp-bar .jn-col-plot{
  display:grid;grid-template-rows:var(--pos,100%) var(--neg,0%);height:100%;
  padding:0 12px;
}
.jn-col-pos{position:relative;display:flex;align-items:flex-end;justify-content:center}
.jn-col-neg{position:relative;display:flex;align-items:flex-start;justify-content:center}
.jn-dbar{
  width:100%;display:block;
  transition:filter .15s, transform .15s;
}
.jn-dbar.up{
  height:var(--mag);min-height:3px;border-radius:4px 4px 0 0;
  background:linear-gradient(180deg, var(--green), color-mix(in srgb, var(--green) 68%, #111111));
}
.jn-dbar.down{
  height:var(--mag);min-height:3px;border-radius:0 0 4px 4px;
  background:linear-gradient(0deg, var(--red), color-mix(in srgb, var(--red) 68%, #111111));
}
/* Breakeven is a real session with no magnitude: a flat neutral tick, never a
   bar with invented height. */
.jn-dbar.flat{height:3px;background:var(--muted2);border-radius:2px;opacity:.9}

/* Per-bar value follows the endpoint of its own bar, rather than sitting at
   the maximum scale position shared by the tallest session. */
.jn-dp-v{
  position:absolute;left:-6px;right:-6px;bottom:var(--mag,0%);margin-bottom:5px;
  font-family:var(--font-mono);font-size:11px;font-weight:700;
  text-align:center;white-space:nowrap;
}
.jn-col-neg .jn-dp-v{bottom:auto;top:var(--mag,0%);margin:5px 0 0}
.jn-dp-v.up{color:var(--green)}
.jn-dp-v.down{color:var(--red)}
.jn-dp-v.flat{color:var(--muted2)}
.jn-dp-vm,.jn-dp-d{display:none}

/* X axis */
.jn-dp-xax{
  grid-column:1;grid-row:2;display:grid;width:min(calc(100% - 70px),var(--track-w,96px));
  grid-template-columns:repeat(var(--n,1),minmax(0,1fr));justify-self:center;
  transform:translateX(23px);padding-top:8px;
}
.jn-dp-xax span{
  grid-column:var(--i);text-align:center;
  font-family:var(--font-mono);font-size:11px;color:var(--muted2);white-space:nowrap;
}

/* Hover / focus */
.jn-dp-bar:hover .jn-dbar{filter:brightness(1.14)}
.jn-dp-bar:focus-visible{outline:none}
.jn-dp-bar:focus-visible .jn-col-plot{
  outline:2px solid var(--blue);outline-offset:1px;border-radius:2px;
}
.jn-dp-tip{
  position:absolute;left:50%;bottom:calc(100% + 10px);transform:translateX(-50%);
  display:none;flex-direction:column;gap:2px;z-index:5;
  background:var(--panel);border:1px solid var(--line);border-radius:2px;
  padding:8px 11px;box-shadow:0 8px 22px -10px rgba(0,0,0,.75);
  font-family:var(--font-mono);font-size:11px;color:var(--muted);
  white-space:nowrap;pointer-events:none;
}
.jn-dp-tip b{color:var(--text);font-size:11px}
.jn-dp-tip .up{color:var(--green)}
.jn-dp-tip .down{color:var(--red)}
.jn-dp-tip .flat{color:var(--muted2)}
.jn-dp-bar:hover .jn-dp-tip,.jn-dp-bar:focus-visible .jn-dp-tip{display:flex}

/* Compact computed context under the heading -- four figures, no second rail. */
.jn-dp-ctx{
  display:flex;flex-wrap:wrap;gap:6px 26px;margin:-2px 0 14px;
}
.jn-dp-ci{display:flex;align-items:baseline;gap:7px}
.jn-dp-ci .k{
  font-family:var(--font-mono);font-size:11px;letter-spacing:.6px;
  text-transform:uppercase;color:var(--muted2);
}
.jn-dp-ci .v{
  font-family:var(--font-mono);font-size:13px;font-weight:700;color:var(--text);
  display:flex;align-items:baseline;gap:5px;
}
.jn-dp-ci .v.up{color:var(--green)}
.jn-dp-ci .v.down{color:var(--red)}
.jn-dp-ci .v i{font-style:normal;font-size:11px;font-weight:400;color:var(--muted2)}

/* ── Review panel ── */
.jn-review{
  background:var(--panel);border:1px solid var(--line);border-radius:2px;
  padding:16px 20px 18px;position:relative;min-width:0;
}
.jn-review::before,.jn-ledger-wrap::before,.jn-breakdown::before,.jn-daily::before{
  content:'';display:block;height:2px;background:var(--wine-text);opacity:.75;
}
.jn-review::before{margin:-16px -20px 16px}
.jn-ledger-wrap::before{margin:-6px 0 5px}
.jn-breakdown::before,.jn-daily::before{margin:-14px -18px 13px}
.jn-review-empty{padding:44px 12px}
.jn-rv-head{display:flex;align-items:baseline;justify-content:space-between;gap:12px;flex-wrap:wrap}
.jn-rv-title{font-family:var(--font-display);font-size:23px;font-weight:700;letter-spacing:.5px;display:flex;align-items:center;gap:9px}
.jn-rv-pnl{font-family:var(--font-mono);font-size:21px;font-weight:700;white-space:nowrap}
.jn-rv-sub{font-family:var(--font-mono);font-size:11px;color:var(--muted2);margin-top:3px}
.jn-mode{font-weight:700;letter-spacing:.8px}.jn-mode.live{color:var(--green)}.jn-mode.paper{color:var(--purple)}
.jn-kv-grid{
  display:grid;grid-template-columns:1fr 1fr;gap:11px 18px;
  margin:14px 0 4px;padding-top:13px;border-top:1px solid var(--line2);
}
.jn-kv .k{
  font-family:var(--font-mono);font-size:11px;letter-spacing:.8px;
  text-transform:uppercase;color:var(--muted2);margin-bottom:2px;
}
.jn-kv .v{font-size:13.5px;color:var(--text);font-weight:600;word-break:break-word}
.jn-rv-block{margin-top:16px}
.jn-rv-block h3{
  font-family:var(--font-mono);font-size:11px;letter-spacing:1px;
  text-transform:uppercase;color:var(--muted2);margin:0 0 8px;font-weight:700;
}
.jn-rv-block p{font-size:13px;color:var(--muted);line-height:1.55;margin:0}
.jn-tl{list-style:none;margin:0;padding:0;display:flex;flex-direction:column;gap:9px}
.jn-tl li{position:relative;padding-left:15px}
.jn-tl li::before{content:'';position:absolute;left:0;top:6px;width:6px;height:6px;border-radius:50%;background:var(--gold)}
.jn-tl-t{display:block;font-family:var(--font-mono);font-size:11px;color:var(--muted2)}
.jn-tl-c{display:block;font-size:13px;color:var(--muted);line-height:1.5;margin-top:2px}
.jn-quote{
  margin:0;padding:11px 14px;border-left:2px solid var(--blue);
  background:rgba(var(--accent-rgb),.06);border-radius:0 7px 7px 0;
  font-size:13px;color:var(--muted);line-height:1.55;
}
/* Approved explicit unavailable state -- a stated absence, not a blank. */
.jn-empty-box{
  border:1px dashed var(--line2);border-radius:3px;padding:16px 14px;text-align:center;
  font-size:13px;color:var(--muted);line-height:1.5;
}
.jn-empty-box span{display:block;font-size:11px;color:var(--muted2);margin-top:5px}
.jn-shot{width:100%;height:auto;border-radius:2px;border:1px solid var(--line2);display:block}
.jn-shot-actions{display:flex;align-items:center;gap:10px;flex-wrap:wrap;margin-top:10px}
.jn-shot-btn{
  min-height:40px;padding:9px 13px;border:1px solid var(--line);border-radius:3px;
  background:transparent;color:var(--text);font-family:var(--font-mono);
  font-size:11px;letter-spacing:.6px;text-transform:uppercase;cursor:pointer;
}
.jn-shot-btn:hover{border-color:var(--gold);color:var(--gold)}
.jn-shot-btn:focus-visible,.jn-upload-field:focus-within{outline:2px solid var(--gold);outline-offset:2px}
.jn-shot-status{font-size:12px;color:var(--muted2);line-height:1.4}
.jn-rv-actions{display:flex;align-items:center;justify-content:space-between;gap:12px;margin-top:18px;padding-top:14px;border-top:1px solid var(--line2)}
.jn-rv-actions>span{font-size:11px;color:var(--muted2);line-height:1.45}
.jn-delete-btn{min-height:40px;padding:9px 13px;border:1px solid var(--red);border-radius:3px;background:transparent;color:var(--red);font-family:var(--font-mono);font-size:11px;letter-spacing:.6px;text-transform:uppercase;white-space:nowrap;cursor:pointer}
.jn-delete-btn:hover{background:var(--red2)}
.jn-delete-btn:focus-visible{outline:2px solid var(--red);outline-offset:2px}
.jn-file-input{position:absolute;width:1px;height:1px;overflow:hidden;opacity:0;pointer-events:none}
.jn-upload-field{
  display:flex;flex-direction:column;gap:4px;padding:13px 14px;border:1px dashed var(--line);
  border-radius:2px;background:var(--panel2);cursor:pointer;transition:border-color .15s;
}
.jn-upload-field:hover{border-color:var(--gold)}
.jn-upload-title{font-size:13px;font-weight:650;color:var(--text)}
.jn-upload-copy{font-size:11px;color:var(--muted2)}
.jn-optional{font-size:11px;color:var(--muted2);font-weight:400;letter-spacing:.3px;text-transform:none}

/* Journal operating system */
.jn-work-tabs{display:flex;align-items:center;gap:3px;border-bottom:1px solid var(--line);overflow-x:auto;scrollbar-width:thin}
.jn-work-tabs button{min-height:44px;padding:11px 12px;border:0;border-bottom:2px solid transparent;background:transparent;color:var(--muted);font-family:var(--font-display);font-size:14px;font-weight:650;white-space:nowrap;cursor:pointer}
.jn-work-tabs button:hover{color:var(--text)}
.jn-work-tabs button.active{color:var(--text);border-bottom-color:var(--gold)}
.jn-work-tabs button:focus-visible{outline:2px solid var(--gold);outline-offset:-3px}
.jn-work-view{display:none}.jn-work-view.active{display:block}
.jn-dashboard-toolbar{display:flex;align-items:center;justify-content:space-between;gap:10px;flex-wrap:wrap;margin:14px 0}
.jn-dash-controls{display:flex;align-items:center;gap:6px;flex-wrap:wrap}
.jn-reset-wrap{display:flex;align-items:center;gap:9px;margin-left:auto}.jn-reset-trades{min-height:36px;padding:8px 11px;border:1px solid rgba(255,107,107,.55);border-radius:3px;background:rgba(255,107,107,.07);color:var(--red-text);font-family:var(--font-mono);font-size:11px;letter-spacing:.45px;text-transform:uppercase;cursor:pointer}.jn-reset-trades:hover{background:rgba(255,107,107,.14);border-color:var(--red)}.jn-reset-trades:focus-visible{outline:2px solid var(--red);outline-offset:2px}.jn-reset-trades:disabled{opacity:.42;cursor:not-allowed}.jn-reset-status{font-family:var(--font-mono);font-size:11px;color:var(--muted2)}.jn-reset-status.down{color:var(--red-text)}
.jn-dash-label{font-family:var(--font-mono);font-size:11px;letter-spacing:1px;text-transform:uppercase;color:var(--muted2);margin-right:2px}
.jn-dash-sep{width:1px;height:24px;background:var(--line);margin:0 5px}
.jn-dashboard-grid{display:grid;grid-template-columns:minmax(0,1.65fr) minmax(360px,.95fr);gap:14px;margin-top:14px;align-items:stretch}
.jn-dash-panel{background:var(--panel);border:1px solid var(--line);padding:14px 16px 16px;min-width:0}
.jn-equity-panel{grid-column:1}
.jn-dashboard-grid>.jn-dash-panel:nth-child(2){grid-column:2}
.jn-calendar-panel{grid-column:1/3;display:flex;flex-direction:column;min-width:0}
.jn-dashboard-side{grid-column:1/3;display:grid;grid-template-columns:1fr 1fr;gap:14px;align-items:stretch;min-width:0}
.jn-dashboard-side>.jn-dash-panel{height:100%}
.jn-equity{min-height:226px;margin-top:10px;position:relative}
.jn-equity svg{display:block;width:100%;height:220px;overflow:visible}
.jn-eq-grid{stroke:var(--line2);stroke-width:1}
/* Glow + drawdown shading (UI pass, 2026-11-30). The line still passes
   through the exact same real points the existing x()/y() functions
   compute -- only the rendering got smoother (quadratic-through-midpoints
   in scripts.py) and the area now shades genuine running-peak drawdown
   instead of a flat fill to zero. color-mix keeps the glow tied to the
   real --green/--red tokens so it still respects the light theme. */
.jn-eq-line{fill:none;stroke-width:2.25;stroke-linejoin:round;stroke-linecap:round}
.jn-eq-line.up{stroke:var(--green);filter:drop-shadow(0 0 5px color-mix(in srgb, var(--green) 65%, transparent))}
.jn-eq-line.down{stroke:var(--red);filter:drop-shadow(0 0 5px color-mix(in srgb, var(--red) 65%, transparent))}
.jn-eq-line.flat{stroke:var(--muted2)}
.jn-eq-area{fill:color-mix(in srgb, var(--red) 16%, transparent)}
.jn-eq-dot{fill:var(--green);cursor:crosshair;transition:r .12s,stroke-width .12s}.jn-eq-dot.is-active{r:5;stroke:var(--panel);stroke-width:2}.jn-eq-dot:focus-visible{outline:none;stroke:var(--gold);stroke-width:3}
.jn-eq-guide{stroke:var(--muted2);stroke-width:1;stroke-dasharray:3 3;pointer-events:none}
.jn-eq-hit{fill:transparent;cursor:crosshair}
.jn-eq-tooltip{position:absolute;z-index:3;min-width:190px;padding:10px 12px;border:1px solid var(--line);background:var(--bg);box-shadow:0 10px 24px rgba(0,0,0,.38);pointer-events:none;transform:translate(-50%,calc(-100% - 12px));font-family:var(--font-mono);font-size:11px;line-height:1.5;font-variant-numeric:tabular-nums}
.jn-eq-tooltip.is-below{transform:translate(-50%,12px)}
.jn-eq-tooltip-date{display:block;color:var(--gold);font-weight:700;margin-bottom:5px}.jn-eq-tooltip-row{display:flex;justify-content:space-between;gap:16px;color:var(--muted2)}.jn-eq-tooltip-row b{color:var(--text);font-weight:700}.jn-eq-tooltip-row b.up{color:var(--green)}.jn-eq-tooltip-row b.down{color:var(--red)}
.jn-eq-axis{fill:var(--muted2);font-family:var(--font-mono);font-size:11px}
.jn-dash-daily{min-height:226px;margin-top:8px;display:flex;align-items:center;justify-content:center;overflow:hidden}
.jn-dash-chart{display:block;width:100%;height:228px;overflow:visible}
.jn-dash-grid{stroke:var(--line2);stroke-width:1;opacity:.68}
.jn-dash-zero{stroke:var(--muted2);stroke-width:1.25}
.jn-dash-axis,.jn-dash-date,.jn-dash-val{font-family:var(--font-mono);font-size:11px;font-variant-numeric:tabular-nums}
.jn-dash-axis,.jn-dash-date{fill:var(--muted2)}
.jn-dash-date{text-anchor:middle}
.jn-dash-val{text-anchor:middle;font-weight:700;fill:var(--muted)}
.jn-dash-val.up{fill:var(--green)}.jn-dash-val.down{fill:var(--red)}.jn-dash-val.flat{fill:var(--gold)}
.jn-calendar-summary{display:grid;grid-template-columns:repeat(4,1fr);border-bottom:1px solid var(--line);margin:0 -16px}
.jn-cal-stat{padding:11px 12px;text-align:center;border-left:1px solid var(--line2)}.jn-cal-stat:first-child{border-left:0}
.jn-cal-stat b{display:block;font-family:var(--font-mono);font-size:15px}.jn-cal-stat span{font-size:11px;color:var(--muted2);text-transform:uppercase;letter-spacing:.7px}
.jn-calendar{display:grid;grid-template-columns:repeat(7,1fr);grid-template-rows:auto;grid-auto-rows:minmax(86px,1fr);flex:1;margin:0 -16px -16px;min-width:620px}
.jn-calendar-scroll{overflow-x:auto}
.jn-cal-dow{padding:8px;text-align:center;font-family:var(--font-mono);font-size:11px;color:var(--muted2);border-bottom:1px solid var(--line2)}
.jn-cal-day{min-height:86px;padding:9px;border-right:1px solid var(--line2);border-bottom:1px solid var(--line2);font-family:var(--font-mono);font-size:11px;color:var(--muted2)}
.jn-cal-day:nth-child(7n){border-right:0}.jn-cal-day b{display:block;margin-top:9px;font-size:12px}.jn-cal-day.up{background:var(--green2)}.jn-cal-day.down{background:var(--red2)}.jn-cal-day.flat{background:rgba(var(--accent-rgb),.08)}
.jn-cal-day.outside{background:rgba(255,255,255,.012);color:#555b66}
.jn-weekly,.jn-models{display:flex;flex-direction:column}
.jn-week-row,.jn-model-row{padding:11px 0;border-bottom:1px solid var(--line2)}.jn-week-row:last-child,.jn-model-row:last-child{border-bottom:0}
.jn-week-row span,.jn-model-row span{font-size:11px;color:var(--muted2)}.jn-week-row b,.jn-model-row b{display:block;font-family:var(--font-mono);font-size:13px;margin-top:3px}
.jn-week-track,.jn-model-track{height:5px;background:var(--panel2);margin-top:7px}.jn-week-fill,.jn-model-fill{height:100%;background:var(--green)}.jn-week-fill.down{background:var(--red)}.jn-model-fill{background:var(--gold)}
.jn-system-edit-btn{min-height:34px;padding:7px 11px;border:1px solid var(--gold);border-radius:3px;background:transparent;color:var(--gold);font-family:var(--font-mono);font-size:11px;letter-spacing:.6px;text-transform:uppercase;cursor:pointer}.jn-system-edit-btn:hover{background:rgba(var(--accent-rgb),.09)}.jn-system-edit-btn:focus-visible{outline:2px solid var(--gold);outline-offset:2px}
.jn-system-form{display:flex;flex-direction:column;gap:14px;margin-top:14px}.jn-system-fieldset{border:0;display:flex;flex-direction:column;gap:7px}.jn-system-fieldset legend,.jn-system-field>span{font-family:var(--font-mono);font-size:11px;letter-spacing:.7px;text-transform:uppercase;color:var(--muted2);margin-bottom:7px}.jn-system-checks{display:flex;gap:8px;flex-wrap:wrap}.jn-system-check{display:flex;align-items:center;gap:7px;min-height:36px;padding:7px 10px;border:1px solid var(--line);background:var(--panel2);font-size:13px;color:var(--text);cursor:pointer}.jn-system-check input{accent-color:var(--gold)}
.jn-system-numbers{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:9px}.jn-system-field{display:flex;flex-direction:column}.jn-system-field input,.jn-system-field textarea{width:100%;border:1px solid var(--line);border-radius:3px;background:var(--panel2);color:var(--text);padding:10px 11px;font:13px var(--font-display)}.jn-system-field textarea{min-height:108px;resize:vertical;line-height:1.45}.jn-system-field input:focus,.jn-system-field textarea:focus{outline:2px solid var(--gold);outline-offset:1px}.jn-system-actions{display:flex;gap:9px;align-items:center}.jn-system-actions .jn-action{margin:0}.jn-system-cancel{min-height:40px;padding:9px 13px;border:1px solid var(--line);border-radius:3px;background:transparent;color:var(--muted);font-family:var(--font-mono);font-size:11px;text-transform:uppercase;cursor:pointer}
@media(max-width:700px){.jn-system-numbers{grid-template-columns:1fr}.jn-system-check{flex:1 1 calc(50% - 8px)}}
.jn-workspace-head{display:flex;justify-content:space-between;align-items:flex-end;gap:16px;padding:18px 0 12px;border-bottom:1px solid var(--line)}
.jn-workspace-head h2{font-family:var(--font-display);font-size:24px;margin:2px 0 0}.jn-workspace-head>span{font-family:var(--font-mono);font-size:11px;color:var(--muted2)}
.jn-entry-form{display:grid;gap:12px;padding:16px;background:var(--panel);border:1px solid var(--line);margin-top:14px}
.jn-entry-form>label,.jn-form-grid>label{display:flex;flex-direction:column;gap:6px;font-family:var(--font-mono);font-size:11px;letter-spacing:.8px;text-transform:uppercase;color:var(--muted2)}
.jn-entry-form input,.jn-entry-form select,.jn-entry-form textarea{width:100%;border:1px solid var(--line);border-radius:3px;background:var(--panel2);color:var(--text);padding:10px 11px;font-family:var(--font-display);font-size:14px;text-transform:none;letter-spacing:0;min-height:42px}
.jn-entry-form textarea{min-height:74px;resize:vertical;line-height:1.45}.jn-entry-form input:focus-visible,.jn-entry-form select:focus-visible,.jn-entry-form textarea:focus-visible{outline:2px solid var(--gold);outline-offset:1px}
.jn-entry-form .jn-action{justify-self:start}.jn-form-grid{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:10px}
.jn-form-status{font-size:12px;color:var(--muted);min-height:18px}
.jn-record-list{display:grid;gap:10px;margin-top:14px}
.jn-record{background:var(--panel);border:1px solid var(--line);padding:14px 16px}.jn-record-head{display:flex;align-items:flex-start;justify-content:space-between;gap:14px}.jn-record h3{font-family:var(--font-display);font-size:18px;margin:0}.jn-record-meta{font-family:var(--font-mono);font-size:11px;color:var(--muted2);margin-top:3px}.jn-record p{font-size:13px;color:var(--muted);line-height:1.5;margin:10px 0 0;white-space:pre-wrap}.jn-record-actions{display:flex;gap:7px;flex-wrap:wrap}.jn-record-actions button{padding:7px 9px;border:1px solid var(--line);background:transparent;color:var(--muted);font-family:var(--font-mono);font-size:11px;text-transform:uppercase;cursor:pointer}.jn-record-actions button:hover{color:var(--text)}.jn-record-actions button.danger{border-color:var(--red);color:var(--red)}
.jn-record-shot{display:block;max-width:100%;max-height:360px;margin-top:12px;border:1px solid var(--line)}
.jn-empty-records{padding:28px;border:1px dashed var(--line);text-align:center;color:var(--muted);font-size:13px}
.jn-goals-grid{display:grid;grid-template-columns:minmax(0,1fr) minmax(320px,.8fr);gap:14px;align-items:stretch}.jn-system-card{background:var(--panel);border:1px solid var(--line);padding:14px 16px;margin-top:14px}.jn-system-list{display:grid;gap:10px;margin-top:12px}.jn-system-row{padding-bottom:9px;border-bottom:1px solid var(--line2)}.jn-system-row:last-child{border-bottom:0}.jn-system-row span{display:block;font-family:var(--font-mono);font-size:11px;color:var(--muted2);text-transform:uppercase}.jn-system-row b{display:block;font-size:13px;margin-top:3px}

/* ── Tablet ── */
@media(max-width:1023px){
  .jn-dashboard-grid{grid-template-columns:1fr}
  .jn-equity-panel,.jn-dashboard-grid>.jn-dash-panel:nth-child(2),.jn-calendar-panel,.jn-dashboard-side{grid-column:1}
  .jn-dashboard-side{grid-template-columns:1fr 1fr}
  .jn-calendar-panel{overflow-x:auto}
  .jn-form-grid{grid-template-columns:1fr 1fr}
  .jn-goals-grid{grid-template-columns:1fr}
  .jn-main{display:flex;flex-direction:column}
  .jn-left,.jn-right{display:contents}
  .jn-ledger-wrap{order:1}.jn-review{order:2}.jn-daily{order:3}.jn-breakdown{order:4}
  .jn-rail{grid-template-columns:repeat(3,1fr)}
  .jn-rail .ri:nth-child(3n+1){padding-left:2px;border-left:none}
  .jn-rail .ri:nth-child(n+4){border-top:1px solid var(--line2)}
}

/* ── Mobile: the approved compact treatment (frames 4-6) ── */
@media(max-width:767px){
  .jn-work-tabs{margin-left:-2px;margin-right:-2px}
  .jn-dashboard-toolbar{align-items:flex-start}
  .jn-dash-sep{display:none}
  .jn-dashboard-grid{display:flex;flex-direction:column}
  .jn-dashboard-side{display:grid;grid-template-columns:1fr}
  .jn-form-grid{grid-template-columns:1fr}
  .jn-workspace-head{align-items:flex-start;flex-direction:column}
  .jn-calendar-summary{min-width:620px}
  .jn-equity svg{height:190px}
  .jn-dash-daily{overflow-x:auto;justify-content:flex-start}.jn-dash-chart{min-width:620px}
  /* The approved mobile reference has no full-width action band. Log Trade
     becomes a compact action beside the title; the connection/version meta
     drops to its own line beneath. Touch target stays at 44px. */
  .jn-page-id{
    display:grid;grid-template-columns:1fr auto;align-items:center;
    grid-template-areas:'title action' 'meta meta';gap:6px 12px;
  }
  .jn-page-id h1{font-size:27px}
  .jn-id-left{grid-area:title;margin-right:0}
  .jn-action{grid-area:action;width:auto;padding:11px 14px;min-height:44px;font-size:11px;letter-spacing:.8px}
  .jn-id-meta{grid-area:meta;padding-bottom:0;gap:9px}
  .jn-filters{gap:8px 12px}
  .jn-fglabel{font-size:11px}
  .jn-rail-note{font-size:13px;margin:-4px 0 8px}
  .jn-rail{grid-template-columns:1fr 1fr}
  .jn-rail .ri{padding:11px 14px}
  .jn-rail .ri:nth-child(2n+1){padding-left:2px;border-left:none}
  .jn-rail .ri:nth-child(n+3){border-top:1px solid var(--line2)}
  .jn-rail .ri .v{font-size:19px}
  /* Entry and Exit are dropped so the remaining columns stay legible at
     390px -- both values are still shown in full in the review panel. */
  .jn-ledger th:nth-child(6),.jn-ledger td:nth-child(6){display:none}
  /* Five columns need 368.8px of min-content in the 360px the card offers,
     so the table was spilling ~9px past its own card and relying on the
     scroll wrapper to hide it. Tighter gutters make it fit outright. */
  .jn-ledger td{padding:12px 7px}
  .jn-row{min-height:44px}
  /* Session/Regime is the widest column; letting it -- and its header --
     wrap is what keeps the whole ledger inside 390px instead of pushing
     the table into a horizontal scroll. */
  .jn-ledger th.ses,.jn-ledger td.ses{white-space:normal;text-align:right;font-size:11px}
  .jn-th-full{display:none}
  .jn-th-abbr{display:inline}
  .jn-ledger thead th{padding:9px 6px}
  .jn-chip{min-height:44px;padding:11px 16px}
  .jn-bd-grid{grid-template-columns:1fr;gap:16px}
  .jn-breakdown,.jn-daily,.jn-review{padding:14px 16px 16px}
  /* At 390px ten labelled columns cannot carry a signed dollar value at 11px,
     so the module turns on its side: date, structured track, value. Same
     surface, same semantics, same zero origin -- read left to right. */
  .jn-daily-chart{grid-template-columns:minmax(0,1fr);row-gap:0}
  .jn-dp-yax,.jn-dp-xax{display:none}
  .jn-dp-surface{grid-column:1;padding:12px 13px}
  .jn-dp-inner{height:auto}
  .jn-dp-gl{display:none}
  .jn-dp-bars{position:static;display:flex;flex-direction:column;gap:2px}
  .jn-dp-bar{
    display:grid;grid-template-columns:38px minmax(0,1fr) auto;
    align-items:center;gap:10px;max-width:none;
    /* Each row is a real button, so it carries a real touch target. The track
       stays 14px; the rest of the 44px is hit area around it. */
    min-height:44px;
  }
  .jn-dp-d{
    display:block;font-family:var(--font-mono);font-size:11px;
    color:var(--muted2);text-align:left;
  }
  /* The track is drawn, not implied -- the bar extends inside a visible rail
     from a zero origin that stays put whatever the data does. */
  .jn-dp-bar .jn-col-plot{
    position:relative;padding:0;height:14px;
    grid-template-rows:none;grid-template-columns:var(--neg,0%) var(--pos,100%);
    background:var(--panel);border:1px solid var(--line2);border-radius:2px;
  }
  .jn-col-neg{grid-column:1;align-items:center;justify-content:flex-end}
  .jn-col-pos{grid-column:2;align-items:center;justify-content:flex-start}
  .jn-dbar{height:8px}
  .jn-dbar.up{width:var(--mag);height:8px;min-width:3px;border-radius:0 3px 3px 0;
    background:linear-gradient(90deg, color-mix(in srgb, var(--green) 74%, #111111), var(--green))}
  .jn-dbar.down{width:var(--mag);height:8px;min-width:3px;border-radius:3px 0 0 3px;
    background:linear-gradient(270deg, color-mix(in srgb, var(--red) 74%, #111111), var(--red))}
  .jn-dbar.flat{width:3px;height:8px}
  .jn-dp-v{display:none}
  .jn-dp-vm{
    display:block;font-family:var(--font-mono);font-size:11px;font-weight:700;
    text-align:right;white-space:nowrap;min-width:62px;
  }
  .jn-dp-vm.up{color:var(--green)}
  .jn-dp-vm.down{color:var(--red)}
  .jn-dp-vm.flat{color:var(--muted2)}
  .jn-zero{left:var(--neg,0%);right:auto;top:0;bottom:0;width:1px;height:auto;z-index:2}
  .jn-dp-bar:focus-visible .jn-col-plot{outline:2px solid var(--gold);outline-offset:2px}
  .jn-dp-tip{display:none!important}
  .jn-dp-ctx{gap:5px 18px;margin-bottom:12px}
  .jn-dp-ci .v{font-size:12.5px}
  .jn-kv-grid{grid-template-columns:1fr 1fr;gap:10px 14px}
  /* Three stacked unavailable sections should not read as three empty cards.
     They stay explicit -- name, message and reason -- but compact. */
  .jn-rv-block{margin-top:13px}
  .jn-empty-box{
    padding:9px 11px;text-align:left;border-radius:2px;
    font-size:12.5px;line-height:1.45;
  }
  .jn-empty-box span{font-size:11px;margin-top:2px}
  .jn-rv-title{font-size:21px}
  .jn-rv-pnl{font-size:19px}
}

/* ── FOCUS STATE (kept last so it wins over any earlier outline:none) ── */
:focus-visible{outline:2px solid var(--blue);outline-offset:2px}

/* ── REDUCED MOTION ────────────────────────────────────────────────────────
   The interface runs several INFINITE animations (the status-dot `pulse`,
   the `tickerMove` marquees, `_mrePulse`, `blink`). Continuous motion that
   never stops is exactly what prefers-reduced-motion exists to suppress, and
   the stylesheet previously honoured that preference nowhere.

   This block has zero effect for anyone who has not asked their OS for
   reduced motion, so it changes no approved visual. Transitions are reduced
   to a near-zero duration rather than removed outright, so state changes
   still land instantly instead of appearing broken; infinite animations are
   stopped on their first frame. */
@media (prefers-reduced-motion: reduce){
  *,*::before,*::after{
    animation-duration:.001ms !important;
    animation-iteration-count:1 !important;
    transition-duration:.001ms !important;
    scroll-behavior:auto !important;
  }
  /* The marquees translate as their whole reason for existing -- pin them to
     their start position so the text stays readable and still. */
  .ticker-track,.news-ticker-track{animation:none !important;transform:none !important}
}

/* ═══════════════════════ MARKETS (approved composition) ═══════════════════
   Artifact 55c387a4 — screenshot #1 live, #3 cached. One analytical grid:
   Cross-Asset Pulse spans both right-hand rows, Market Structure spans the
   full width beneath, and whichever upper card is shorter stretches its
   surface so the two columns always terminate on the same line.

   Typography note: this page uses the same 'Space Mono' / 'Rajdhani'
   declarations the rest of the app already carries. NOVA ships no font link,
   so both fall back — deliberately not changed here, because adding a font
   CDN would alter Overview and Journal too. */

#page-news .mk-wrap{max-width:none;width:100%}

/* ── identity ── */
.mk-id{display:flex;align-items:flex-end;justify-content:space-between;gap:18px;margin-bottom:12px}
.mk-kicker{
  font-family:var(--font-mono);font-size:11px;letter-spacing:2px;
  color:var(--muted2);text-transform:uppercase;margin-bottom:5px;
}
.mk-title{
  font-family:var(--font-display);font-size:38px;font-weight:500;
  letter-spacing:-.45px;margin:0;line-height:1;color:var(--text);
}
.mk-id-meta{display:flex;align-items:center;gap:12px;flex-wrap:wrap;padding-bottom:3px}
.mk-clock{font-family:var(--font-mono);font-size:11px;color:var(--muted2)}
/* One freshness vocabulary for the whole page. */
.mk-fresh{
  display:inline-flex;align-items:center;gap:6px;font-family:var(--font-mono);
  font-size:11px;padding:4px 9px;border-radius:999px;
  border:1px solid var(--line);background:var(--panel2);color:var(--muted);
}
.mk-fresh::before{content:'';width:6px;height:6px;border-radius:50%;background:var(--muted2)}
.mk-fresh.live{color:var(--green-text);border-color:rgba(61,220,151,.32);background:rgba(61,220,151,.10)}
.mk-fresh.live::before{background:var(--green)}
.mk-fresh.stale{color:var(--amber-text);border-color:rgba(251,191,36,.32);background:rgba(251,191,36,.10)}
.mk-fresh.stale::before{background:var(--yellow)}
.mk-fresh.down{color:var(--red-text);border-color:rgba(255,107,107,.34);background:rgba(255,107,107,.10)}
.mk-fresh.down::before{background:var(--red)}
.mk-fresh.loading::before,.mk-fresh.connecting::before{animation:mkPulse 1.4s ease-in-out infinite}
@keyframes mkPulse{0%,100%{opacity:.35}50%{opacity:1}}
.mk-action{
  font-family:var(--font-mono);font-size:11px;letter-spacing:.8px;
  padding:9px 14px;min-height:36px;border-radius:2px;cursor:pointer;
  border:1px solid rgba(var(--ai-rgb),.36);background:var(--ai2);color:var(--ai-text);
}
.mk-action:hover{border-color:var(--ai);color:var(--ai-text)}
.mk-action:focus-visible{outline:2px solid var(--blue);outline-offset:1px}

/* on-demand summary — hidden until asked for, so it never disturbs the grid */
.mk-summary{
  background:var(--panel);border:1px solid rgba(var(--ai-rgb),.28);
  border-radius:var(--radius2);padding:14px 16px;margin-bottom:12px;
}
.mk-sum-head{
  font-family:var(--font-mono);font-size:11px;letter-spacing:1.8px;
  text-transform:uppercase;color:var(--ai-text);margin-bottom:9px;
}
#novaMarketSummaryLoading{font-size:13px;color:var(--muted)}
#novaMarketSummaryText{font-size:13px;color:var(--text);line-height:1.6}
/* Empty and error are different outcomes and must not share a treatment: a
   summary the model declined to produce is not a failed request. */
/* var(--red), not a hard-coded hex: this carries forward the intent of the
   uncommitted working-tree edit, whose literal line no longer exists because
   the summary markup was rewritten. 6.54:1 on --panel. */
#novaMarketSummaryError.mk-sum-err{font-size:13px;color:var(--red)}
#novaMarketSummaryError.mk-sum-empty{font-size:13px;color:var(--muted)}
.mk-action[aria-expanded="true"]{background:rgba(var(--ai-rgb),.22);color:var(--ai-text)}

/* ── the grid ── */
.mk-grid{
  display:grid;
  grid-template-columns:minmax(0,2fr) minmax(300px,1fr);
  grid-template-areas:
    "rail       rail"
    "news       news"
    "pulse      pulse"
    "structure  volatility"
    "prov       prov";
  gap:12px;align-items:start;
}
.mk-rail{grid-area:rail}
.mk-left,.mk-side{display:contents}
.mk-pulse{grid-area:pulse;align-self:start;display:flex;flex-direction:column}
.mk-struct{grid-area:structure}
.mk-vol{grid-area:volatility;align-self:stretch}
.mk-news{grid-area:news;align-self:start}
.mk-prov{grid-area:prov}

.mk-panel{
  background:var(--panel);border:1px solid var(--line);
  border-radius:var(--radius2);padding:14px 16px 15px;min-width:0;
}
.mk-pulse{padding:14px 0 0}
.mk-pulse .mk-ph{padding:0 16px}
.mk-pulse-body{min-width:0}
.mk-ph{display:flex;align-items:baseline;justify-content:space-between;gap:12px;margin-bottom:11px}
.mk-ph h2{
  font-family:var(--font-mono);font-size:11px;letter-spacing:1.8px;
  text-transform:uppercase;color:var(--blue-text);margin:0;font-weight:700;
}
.mk-sub{font-family:var(--font-mono);font-size:11px;color:var(--muted2)}
.mk-foot{
  margin-top:auto;padding:9px 16px 12px;border-top:1px solid var(--line2);
  font-family:var(--font-mono);font-size:11px;color:var(--muted2);line-height:1.5;
}
.mk-foot code,.mk-lad-note code,.mk-vnote code,.mk-prov code{
  font-family:var(--font-mono);font-size:11px;color:var(--muted);
}

/* ── session + risk rail ── */
.mk-rail{
  display:grid;grid-template-columns:200px repeat(3,minmax(0,1fr)) 226px;
  background:var(--panel);border:1px solid var(--line);
  border-radius:var(--radius2);overflow:hidden;
}
.mk-cell{padding:11px 15px;border-right:1px solid var(--line2);min-width:0}
.mk-cell:last-child{border-right:0}
.mk-ck{
  font-family:var(--font-mono);font-size:11px;letter-spacing:1.6px;
  text-transform:uppercase;color:var(--muted2);margin-bottom:5px;
}
.mk-cv{font-family:var(--font-display);font-size:19px;font-weight:700;line-height:1.05;letter-spacing:.5px;color:var(--text)}
.mk-cv-sm{font-size:17px}
.mk-cv small{
  font-family:var(--font-mono);font-size:11px;font-weight:400;
  color:var(--muted);letter-spacing:0;display:block;margin-top:4px;
}
.mk-badge{
  display:inline-block;font-family:var(--font-mono);font-size:11px;
  font-weight:700;letter-spacing:1px;padding:3px 9px;border-radius:2px;text-transform:uppercase;
}
.mk-badge.low{color:var(--green-text);background:rgba(61,220,151,.13);box-shadow:inset 0 0 0 1px rgba(61,220,151,.3)}
.mk-badge.medium{color:var(--amber-text);background:rgba(251,191,36,.13);box-shadow:inset 0 0 0 1px rgba(251,191,36,.3)}
.mk-badge.high{color:var(--red-text);background:rgba(255,107,107,.13);box-shadow:inset 0 0 0 1px rgba(255,107,107,.32)}
.mk-badge.none{color:var(--muted);background:var(--panel2);box-shadow:inset 0 0 0 1px var(--line)}

/* ── cross-asset table ── */
table.mk-xa{width:100%;border-collapse:collapse;font-size:13px}
table.mk-xa thead th{
  font-family:var(--font-mono);font-size:11px;letter-spacing:1.2px;
  text-transform:uppercase;color:var(--muted2);font-weight:700;text-align:left;
  padding:8px 10px;border-bottom:1px solid var(--line);background:var(--panel2);
}
table.mk-xa th.n,table.mk-xa td.n{text-align:right}
table.mk-xa th.mvc,table.mk-xa td.mvc{width:120px;padding-left:14px}
table.mk-xa td{padding:7px 10px;border-bottom:1px solid var(--line2);vertical-align:middle}
table.mk-xa tbody tr:last-child td{border-bottom:0}
.mk-row{transition:background .12s;cursor:pointer}
.mk-row:hover{background:rgba(var(--accent-rgb),.055)}
.mk-row.is-sel{background:rgba(var(--accent-rgb),.11);box-shadow:inset 2px 0 0 var(--blue)}
.mk-row:focus-visible{outline:2px solid var(--blue);outline-offset:-2px}
.mk-row.mk-muted .mk-last,.mk-row.mk-muted .mk-pct{color:var(--muted)}
.mk-row.mk-muted .mk-mv i{opacity:.45}
.mk-sym{font-family:var(--font-mono);font-size:12.5px;font-weight:700;letter-spacing:.6px;color:var(--text)}
.mk-grp{font-family:var(--font-mono);font-size:11px;letter-spacing:1.4px;text-transform:uppercase;color:var(--muted2)}
.mk-last{font-family:var(--font-mono);font-size:13px;font-weight:700;font-variant-numeric:tabular-nums;color:var(--text)}
.mk-pct{font-family:var(--font-mono);font-size:12.5px;font-weight:700;font-variant-numeric:tabular-nums}
.mk-last.up,.mk-pct.up{color:var(--green)}
.mk-last.dn,.mk-pct.dn{color:var(--red)}
.mk-last.flat,.mk-pct.flat{color:var(--muted2)}
/* magnitude only — a restatement of the percentage in the same row */
.mk-mv{
  display:inline-block;position:relative;height:9px;width:104px;
  background:#0b0b0b;border:1px solid var(--line2);border-radius:3px;overflow:hidden;
}
.mk-mv::after{content:'';position:absolute;left:50%;top:0;bottom:0;width:1px;background:var(--muted2);opacity:.55}
.mk-mv i{position:absolute;top:0;bottom:0;left:50%;display:block}
.mk-mv i.up{background:linear-gradient(90deg,rgba(61,220,151,.55),var(--green));border-radius:0 3px 3px 0}
.mk-mv i.dn{background:linear-gradient(270deg,rgba(255,107,107,.55),var(--red));border-radius:3px 0 0 3px}

/* ── volatility & direction ── */
.mk-vrow{display:flex;align-items:baseline;justify-content:space-between;gap:10px;padding:9px 0;border-bottom:1px solid var(--line2)}
.mk-vrow:last-child{border-bottom:0}
.mk-vrow-block{display:block}
.mk-vhead{display:flex;align-items:baseline;justify-content:space-between;gap:10px}
.mk-vk{font-size:13px;color:var(--muted)}
.mk-vv{font-family:var(--font-mono);font-size:13.5px;font-weight:700;font-variant-numeric:tabular-nums;color:var(--text)}
.mk-vv.up{color:var(--green)} .mk-vv.dn{color:var(--red)}
.mk-vsub{color:var(--muted2);font-weight:400}
.mk-na{color:var(--muted2);font-weight:400;font-size:13px}
.mk-breadth{display:flex;gap:3px;margin-top:9px}
.mk-breadth i{height:7px;flex:1;border-radius:2px;background:var(--line)}
.mk-breadth i.up{background:var(--green)} .mk-breadth i.dn{background:var(--red)}
.mk-vnote{font-family:var(--font-mono);font-size:11px;color:var(--muted2);margin-top:7px;line-height:1.5}

/* ── editorial financial newsroom ── */
.mk-news{
  padding:0 22px 22px;border:0;border-top:3px solid #8f213b;border-radius:0;
  background:transparent;box-shadow:none;
}
.mk-breaking-wire{
  display:grid;grid-template-columns:110px minmax(0,1fr);align-items:stretch;
  margin:0 -22px 22px;background:#8f213b;color:#fff;min-height:48px;
}
.mk-breaking-wire>span{
  display:flex;align-items:center;justify-content:center;padding:10px 14px;
  font-family:var(--font-mono);font-size:11px;letter-spacing:1.4px;
  font-weight:700;text-transform:uppercase;background:#681426;
}
.mk-breaking-wire>strong{display:flex;align-items:center;gap:12px;padding:10px 16px;font-size:13.5px;line-height:1.35}
.mk-breaking-wire a{color:#fff;text-decoration:none}.mk-breaking-wire a:hover{text-decoration:underline}
.mk-breaking-wire small{font-family:var(--font-mono);font-size:11px;font-weight:400;opacity:.8;white-space:nowrap}
.mk-news>.mk-ph{align-items:flex-end;border-bottom:1px solid var(--line);padding-bottom:13px;margin-bottom:0}
.mk-live-kicker{
  display:flex;align-items:center;gap:7px;font-family:var(--font-mono);font-size:10px;
  letter-spacing:1.4px;text-transform:uppercase;color:var(--red-text);margin-bottom:6px;
}
.mk-live-kicker span{width:7px;height:7px;border-radius:50%;background:var(--red);box-shadow:0 0 0 4px rgba(255,107,107,.11)}
.mk-news-desk{display:grid;grid-template-columns:minmax(0,1.35fr) minmax(360px,.85fr);border-bottom:1px solid var(--line)}
.mk-news-lead{padding:28px 34px 26px 0;min-width:0}
.mk-news-lead-meta{display:flex;align-items:center;gap:9px;flex-wrap:wrap;margin-bottom:11px}
.mk-breaking{
  font-family:var(--font-mono);font-size:10px;letter-spacing:1.1px;text-transform:uppercase;
  color:#fff;background:var(--red);padding:4px 8px;border-radius:2px;font-weight:700;
}
.mk-breaking.medium{color:#241c05;background:var(--yellow)}
.mk-news-stamp{font-family:var(--font-mono);font-size:11px;color:var(--muted2)}
.mk-news-lead h3{
  font-family:var(--font-display);font-size:42px;font-weight:500;
  line-height:1.04;letter-spacing:-.65px;margin:0 0 15px;max-width:27ch;
}
.mk-news-lead h3 a{color:var(--text);text-decoration:none}
.mk-news-lead h3 a:hover{text-decoration:underline;text-decoration-color:#8f213b;text-underline-offset:5px}
.mk-news-lead h3 a:focus-visible,.mk-news-row a:focus-visible{outline:2px solid var(--gold);outline-offset:3px;border-radius:2px}
.mk-news-summary{font-family:var(--font-display);font-size:16px;line-height:1.58;color:var(--muted);max-width:68ch;margin:0 0 17px}
.mk-news-open{font-family:var(--font-mono);font-size:11px;color:var(--gold);text-decoration:none;text-transform:uppercase;letter-spacing:.7px}
.mk-news-open:hover{text-decoration:underline;text-underline-offset:3px}
.mk-news-rapid{padding:24px 0 22px 28px;border-left:1px solid var(--line);min-width:0}
.mk-news-label{font-family:var(--font-mono);font-size:11px;letter-spacing:1.2px;text-transform:uppercase;color:var(--muted);margin-bottom:5px}
.mk-news-row{display:grid;grid-template-columns:112px 8px minmax(0,1fr);gap:10px;padding:11px 0;border-bottom:1px solid var(--line2);align-items:start}
.mk-news-row:last-child{border-bottom:0}
.mk-news-row .mk-cat-t{width:auto;flex:auto}
.mk-news-row a{font-family:var(--font-display);font-size:14px;line-height:1.38;color:var(--text);text-decoration:none}
.mk-news-row a:hover{text-decoration:underline;text-underline-offset:2px}
.mk-news-row small{display:block;font-family:var(--font-mono);font-size:11px;color:var(--muted2);margin-top:3px}
.mk-news-lower{display:grid;grid-template-columns:minmax(0,.9fr) minmax(0,1.1fr);gap:0;border-top:1px solid var(--line)}
.mk-news-section{padding:22px 24px 4px 0;min-width:0}
.mk-news-section+.mk-news-section{border-left:1px solid var(--line);padding-left:24px}
.mk-news-lower>.mk-news-section:first-child{display:grid;grid-template-rows:auto minmax(0,1fr) auto minmax(0,1fr);align-items:stretch}
.mk-driver-box{background:rgba(var(--wine-rgb),.08);border:1px solid rgba(var(--wine-rgb),.28);border-radius:2px;padding:15px 16px;margin-top:10px}
.mk-news-lower>.mk-news-section:first-child .mk-driver-box{height:calc(100% - 10px)}
.mk-driver-move{font-family:var(--font-display);font-size:22px;font-weight:700;color:var(--text);margin-bottom:5px}
.mk-driver-move.up{color:var(--green)}.mk-driver-move.dn{color:var(--red)}
.mk-driver-note{font-size:12.5px;line-height:1.48;color:var(--muted)}
.mk-driver-list{margin:10px 0 0;padding:0;list-style:none}
.mk-driver-list li{font-size:13px;line-height:1.4;color:var(--text);padding:8px 0;border-top:1px solid var(--line2)}
.mk-driver-list a{color:inherit;text-decoration:none}.mk-driver-list a:hover{text-decoration:underline}
.mk-driver-subhead{font-family:var(--font-mono);font-size:11px;letter-spacing:1.2px;text-transform:uppercase;color:var(--muted);margin-top:18px}
.mk-all-news{max-height:430px;overflow:auto;padding-right:5px}
.mk-all-news::-webkit-scrollbar{width:6px}.mk-all-news::-webkit-scrollbar-thumb{background:var(--line);border-radius:2px}
.mk-cat{display:flex;gap:11px;padding:10px 0;border-bottom:1px solid var(--line2);align-items:flex-start}
.mk-cat:last-child{border-bottom:0}
.mk-cat-t{font-family:var(--font-mono);font-size:11px;color:var(--muted2);width:82px;flex:0 0 82px;padding-top:1px;font-variant-numeric:tabular-nums}
.mk-cat-b{min-width:0}
.mk-cat-h{font-size:13px;line-height:1.45;color:var(--text);display:block}
.mk-cat-link{color:inherit;text-decoration:none}

/* Forex Factory-style weekly macro calendar */
.mk-calendar-section{border-top:1px solid var(--line);padding-top:18px;margin-top:4px}
.mk-calendar-head{display:flex;align-items:flex-end;justify-content:space-between;gap:14px;margin-bottom:10px}
.mk-calendar-sub{font-family:var(--font-mono);font-size:10px;color:var(--muted2);line-height:1.5}
.mk-calendar-meta{display:flex;align-items:center;gap:12px;flex-wrap:wrap;justify-content:flex-end}
.mk-cal-weekflag{display:inline-flex;align-items:center;gap:6px;padding:5px 8px;border:1px solid var(--line);border-radius:3px;font-family:var(--font-mono);font-size:9px;letter-spacing:.6px;font-weight:700;white-space:nowrap}
.mk-cal-weekflag:before{content:'';display:inline-block;width:6px;height:6px;border-radius:50%}
.mk-cal-weekflag.red{color:var(--red-text);border-color:rgba(192,57,43,.35);background:rgba(192,57,43,.08)}
.mk-cal-weekflag.red:before{background:var(--red)}
.mk-cal-weekflag.unconfirmed{color:var(--muted2)}
.mk-cal-weekflag.unconfirmed:before{background:var(--muted2)}
.mk-calendar-scroll{max-height:440px;overflow:auto;border:1px solid var(--line);border-radius:2px;background:var(--bg2);overscroll-behavior:contain}
.mk-calendar-scroll:focus-visible{outline:2px solid var(--gold);outline-offset:2px}
.mk-calendar-scroll::-webkit-scrollbar{width:7px;height:7px}
.mk-calendar-scroll::-webkit-scrollbar-thumb{background:var(--line);border-radius:2px}
.mk-calendar-table{width:100%;min-width:820px;border-collapse:separate;border-spacing:0;font-size:11px;font-variant-numeric:tabular-nums}
.mk-calendar-table th,.mk-calendar-table td{padding:8px 10px;text-align:left;border-bottom:1px solid var(--line2);white-space:nowrap}
.mk-calendar-table thead th{position:sticky;top:0;z-index:2;background:var(--panel2);font-family:var(--font-mono);font-size:9px;letter-spacing:.7px;text-transform:uppercase;color:var(--muted2);border-bottom:1px solid var(--line)}
.mk-calendar-table .mk-calendar-day th{position:sticky;top:30px;z-index:1;background:var(--blue);color:#fff;font-family:var(--font-mono);font-size:10px;letter-spacing:.6px}
.mk-calendar-table .mk-calendar-event:hover{background:var(--panel2)}
.mk-calendar-table .mk-cal-time{font-family:var(--font-mono);color:var(--muted2)}
.mk-calendar-table .mk-cal-title{min-width:210px;white-space:normal;color:var(--text);font-weight:600}
.mk-calendar-table .impact-high .mk-cal-title{color:var(--text)}
.mk-cal-impact{display:inline-flex;align-items:center;gap:5px;font-family:var(--font-mono);font-size:9px;font-weight:700}
.mk-cal-impact i{display:inline-block;width:6px;height:6px;border-radius:50%;background:var(--muted2)}
.mk-cal-impact.high{color:var(--red-text)}.mk-cal-impact.high i{background:var(--red)}
.mk-cal-impact.medium{color:var(--gold)}.mk-cal-impact.medium i{background:var(--gold)}
.mk-cal-impact.low{color:var(--muted2)}
.mk-calendar-empty{padding:18px!important;color:var(--muted2);white-space:normal!important}

.mk-cat-link:hover{text-decoration:underline;text-underline-offset:2px}
.mk-cat-link:focus-visible{outline:2px solid var(--blue);outline-offset:2px;border-radius:2px}
.mk-cat-m{font-family:var(--font-mono);font-size:11px;color:var(--muted2);margin-top:3px;display:block}
.mk-imp{display:inline-block;width:6px;height:6px;border-radius:50%;margin-top:6px;flex-shrink:0;background:var(--muted2)}
.mk-imp.high{background:var(--red)} .mk-imp.medium{background:var(--yellow)}

/* ── notes / skeletons ── */
.mk-note{
  font-size:13px;color:var(--muted);line-height:1.5;padding:13px 14px;
  border:1px dashed var(--line);border-radius:2px;background:rgba(255,255,255,.012);
}
.mk-pulse .mk-note{margin:0 16px 14px}
.mk-note b{display:block;color:var(--text);font-size:13px;margin-bottom:3px}
.mk-note.err{border-color:rgba(255,107,107,.34);background:rgba(255,107,107,.06)}
.mk-note.err b{color:var(--red-text)}
.mk-skel-rows{display:flex;flex-direction:column;gap:9px;padding:2px 0 6px}
.mk-pulse .mk-skel-rows{padding:2px 16px 14px}
.mk-skel-rows i{
  display:block;height:12px;border-radius:2px;
  background:linear-gradient(90deg,var(--panel2) 25%,#25221e 50%,var(--panel2) 75%);
  background-size:200% 100%;animation:mkSk 1.3s linear infinite;
}
.mk-skel-rows i:nth-child(2){width:70%} .mk-skel-rows i:nth-child(4){width:55%}
@keyframes mkSk{0%{background-position:200% 0}100%{background-position:-200% 0}}

/* ── market structure ── */
.mk-switch{display:inline-flex;gap:5px;background:var(--panel2);padding:3px;border-radius:2px;border:1px solid var(--line2)}
.mk-switch button{
  font-family:var(--font-mono);font-size:11px;letter-spacing:1px;
  padding:6px 15px;min-height:44px;min-width:52px;border:0;border-radius:2px;
  background:none;color:var(--muted2);cursor:pointer;font-weight:700;
}
.mk-switch button:hover{color:var(--text)}
.mk-switch button[aria-pressed="true"]{background:rgba(var(--accent-rgb),.16);color:var(--blue-text);box-shadow:inset 0 0 0 1px rgba(var(--accent-rgb),.3)}
.mk-switch button:focus-visible{outline:2px solid var(--blue);outline-offset:1px}
.mk-lad{display:grid;grid-template-columns:auto minmax(0,1fr);gap:0 10px}
.mk-lad-y{position:relative;width:74px}
.mk-lad-y span{
  position:absolute;right:0;transform:translateY(-50%);
  font-family:var(--font-mono);font-size:11px;color:var(--muted2);
  white-space:nowrap;font-variant-numeric:tabular-nums;
}
.mk-lad-plot{
  position:relative;height:250px;overflow:hidden;
  border:1px solid var(--line2);border-radius:2px;
  background:linear-gradient(180deg,rgba(255,255,255,.02),rgba(255,255,255,0) 46%),var(--panel2);
  box-shadow:inset 0 1px 0 rgba(255,255,255,.035);
}
.mk-gl{position:absolute;left:0;right:0;height:1px;background:var(--line2);opacity:.6}
.mk-lvl{position:absolute;left:0;right:0;height:0;display:flex;align-items:center}
.mk-lvl-bar{position:absolute;left:0;right:0;height:1px}
.mk-lvl.untapped .mk-lvl-bar{background:repeating-linear-gradient(90deg,var(--blue) 0 6px,transparent 6px 11px);opacity:.85}
.mk-lvl.swept .mk-lvl-bar{background:var(--line);opacity:.9}
.mk-lvl.unknown .mk-lvl-bar{background:repeating-linear-gradient(90deg,var(--muted2) 0 4px,transparent 4px 9px);opacity:.6}
/* Lane placement: --lane is set per level by the renderer, and the lane width
   is a token so mobile can use a narrower one without the renderer knowing
   anything about breakpoints. */
.mk-lvl-tag{
  position:relative;z-index:2;
  margin-left:calc(9px + var(--lane,0) * var(--mk-lane-w,272px));
  font-family:var(--font-mono);font-size:11px;
  padding:2px 8px;border-radius:2px;background:var(--panel);border:1px solid var(--line);
  color:var(--muted);white-space:nowrap;
}
.mk-lvl.untapped .mk-lvl-tag{color:var(--blue-text);border-color:rgba(var(--accent-rgb),.4)}
.mk-lvl-px{
  font-variant-numeric:tabular-nums;color:var(--muted2);margin-left:10px;
  padding-left:10px;border-left:1px solid var(--line2);
}
.mk-lvl-px em{font-style:normal;color:var(--muted);margin-left:8px}
.mk-lad-now{position:absolute;left:0;right:0;height:2px;background:var(--green);z-index:3;box-shadow:0 0 0 1px rgba(61,220,151,.25)}
.mk-lad-now b{
  position:absolute;right:8px;top:-10px;font-family:var(--font-mono);font-size:11px;
  font-weight:700;color:#0b1a14;background:var(--green);padding:2px 7px;border-radius:2px;
  font-variant-numeric:tabular-nums;
}
/* A snapshot price is degraded data. It never wears the live green: the line
   and its label go amber, the same colour the freshness chip uses for cached. */
.mk-lad-now.is-fallback{background:var(--yellow);box-shadow:0 0 0 1px rgba(251,191,36,.25)}
.mk-lad-now.is-fallback b{background:var(--yellow);color:#241c05}
.mk-lg.f i{background:var(--yellow)}
.mk-lad-note.degraded{
  border-top-color:rgba(251,191,36,.34);color:var(--muted);
  background:rgba(251,191,36,.06);border-radius:0 0 8px 8px;padding:11px 12px;margin-top:11px;
}
.mk-lad-note.degraded b{color:var(--amber-text)}
.mk-lad-legend{display:flex;gap:16px;margin-top:10px;flex-wrap:wrap}
.mk-lg{display:inline-flex;align-items:center;gap:7px;font-family:var(--font-mono);font-size:11px;color:var(--muted2)}
.mk-lg i{width:16px;height:2px;display:block}
.mk-lg.u i{background:repeating-linear-gradient(90deg,var(--blue) 0 4px,transparent 4px 7px)}
.mk-lg.s i{background:var(--line)}
.mk-lg.n i{background:repeating-linear-gradient(90deg,var(--muted2) 0 4px,transparent 4px 7px)}
.mk-lg.p i{background:var(--green)}
.mk-lad-note{
  font-size:13px;color:var(--muted);line-height:1.5;margin-top:11px;
  border-top:1px solid var(--line2);padding-top:11px;
}

/* ── provenance ── */
.mk-prov{
  display:flex;flex-wrap:wrap;gap:8px 22px;font-family:var(--font-mono);
  font-size:11px;color:var(--muted2);padding:11px 16px;
  border:1px solid var(--line2);border-radius:var(--radius2);background:var(--panel);
}
.mk-prov b{color:var(--muted);font-weight:400}

html[data-theme="light"] .mk-breaking-wire{color:#fff}
html[data-theme="light"] .mk-mv{background:#f0ece5}
html[data-theme="light"] .mk-lad-plot{background:linear-gradient(180deg,rgba(var(--wine-rgb),.025),transparent 46%),#faf8f5}
html[data-theme="light"] .mk-note{background:#faf8f5}

@media(max-width:1023px){
  .mk-news-desk{grid-template-columns:minmax(0,1.2fr) minmax(300px,.8fr)}
  .mk-news-lower{grid-template-columns:minmax(0,.9fr) minmax(0,1.1fr)}
  .mk-news-lead h3{font-size:35px}
  .mk-rail{grid-template-columns:repeat(3,minmax(0,1fr))}
  .mk-cell:nth-child(3){border-right:0}.mk-cell:nth-child(n+4){border-top:1px solid var(--line2)}
}

/* ── mobile: approved order, stacked ── */
@media(max-width:767px){
  .mk-id{display:block;margin-bottom:12px}
  .mk-title{font-size:27px}
  .mk-id-meta{margin-top:9px;padding-bottom:0;gap:10px}
  .mk-action{min-height:44px;padding:12px 14px}
  /* Areas reset to one column; order pinned explicitly because desktop spans
     Market Structure across both columns, which one column cannot express
     through document order alone. */
  .mk-grid{grid-template-columns:minmax(0,1fr);grid-template-areas:none}
  .mk-grid > *{grid-area:auto;grid-column:1}
  .mk-pulse{align-self:auto;display:block;padding:14px 0 0}
  .mk-news{align-self:auto}
  .mk-news{padding:0 15px 15px}
  .mk-breaking-wire{grid-template-columns:86px minmax(0,1fr);margin:0 -15px 17px}
  .mk-breaking-wire>strong{display:block;padding:10px 12px}
  .mk-breaking-wire small{display:block;margin-top:3px;white-space:normal}
  .mk-news-desk,.mk-news-lower{display:block}
  .mk-news-lead{padding:18px 0}
  .mk-news-lead h3{font-size:29px;line-height:1.08}
  .mk-news-rapid{padding:15px 0;border-left:0;border-top:1px solid var(--line)}
  .mk-news-section{padding:15px 0}
  .mk-news-section+.mk-news-section{border-left:0;border-top:1px solid var(--line);padding-left:0}
  .mk-news-lower>.mk-news-section:first-child{display:block}
  .mk-news-lower>.mk-news-section:first-child .mk-driver-box{height:auto}
  .mk-all-news{max-height:none}
  .mk-foot{margin-top:0}
  .mk-rail{order:1} .mk-news{order:2} .mk-pulse{order:3}
  .mk-struct{order:4} .mk-vol{order:5} .mk-prov{order:6}
  .mk-rail{grid-template-columns:1fr 1fr}
  .mk-cell{border-right:1px solid var(--line2);border-bottom:1px solid var(--line2)}
  .mk-cell:nth-child(2n){border-right:0}
  .mk-cell:nth-child(1){grid-column:1/-1;border-right:0}
  .mk-cell:last-child{grid-column:1/-1;border-bottom:0}
  /* Five labelled columns need ~445px at 390px wide. Rather than scroll or
     clip, each row becomes its own small layout: instrument over asset class,
     last over change, percent held right. Only the move bar is dropped,
     because it restates the percentage beside it. */
  table.mk-xa,table.mk-xa thead,table.mk-xa tbody{display:block}
  table.mk-xa thead tr,table.mk-xa tbody tr{
    display:grid;grid-template-columns:minmax(0,1fr) auto 72px;
    column-gap:10px;align-items:center;padding:6px 10px;
  }
  table.mk-xa thead tr{grid-template-areas:'sym last pct'}
  table.mk-xa tbody tr{
    grid-template-areas:'sym last pct' 'grp chg pct';
    min-height:44px;border-bottom:1px solid var(--line2);
  }
  table.mk-xa tbody tr:last-child{border-bottom:0}
  table.mk-xa thead th,table.mk-xa tbody td{padding:0;border:0}
  table.mk-xa thead th:nth-child(1){grid-area:sym}
  table.mk-xa thead th:nth-child(3){grid-area:last;text-align:right}
  table.mk-xa thead th:nth-child(5){grid-area:pct;text-align:right}
  table.mk-xa thead th:nth-child(2),table.mk-xa thead th:nth-child(4),
  table.mk-xa thead th:nth-child(6),table.mk-xa tbody td:nth-child(6){display:none}
  table.mk-xa tbody td:nth-child(1){grid-area:sym}
  table.mk-xa tbody td:nth-child(2){grid-area:grp;font-size:11px}
  table.mk-xa tbody td:nth-child(3){grid-area:last;text-align:right}
  table.mk-xa tbody td:nth-child(4){grid-area:chg;text-align:right;font-size:11px}
  table.mk-xa tbody td:nth-child(5){grid-area:pct;text-align:right}
  .mk-lad-plot{height:210px}
  .mk-lad-y{width:58px}
  /* At 260px of plot the price and the status word cannot ride along; the
     line style and legend carry status, and the level name carries identity. */
  .mk-lvl-px,.mk-lvl-st{display:none}
  .mk-lad-plot{--mk-lane-w:62px}
  .mk-prov{gap:6px 16px}
}

/* ══════════════════════════════════════════════════════════════════════════
   NOVA INTELLIGENCE  (#page-assistant)
   Every rule below is scoped to #page-assistant, or to `.app-shell:has()` /
   `.wrap:has()` on the active page, so nothing here can reach Overview,
   Journal, Markets or Settings.
   ══════════════════════════════════════════════════════════════════════════ */

/* ── page identity ── */
#page-assistant{--gold:#d5a150;--mc-white:#f1ece2;--green:#77cb80;--red:#d0605f}
#page-assistant .ni-id{display:flex;align-items:flex-end;justify-content:space-between;gap:18px;margin-bottom:12px}
#page-assistant .ni-kicker{
  font-family:var(--font-mono);font-size:11px;letter-spacing:2px;
  color:var(--muted2);text-transform:uppercase;margin-bottom:5px;
}
#page-assistant .ni-id h1{
  font-family:var(--font-mono);font-size:31px;font-weight:300;
  letter-spacing:-.02em;margin:0;line-height:1;color:var(--mc-white);
}
#page-assistant .ni-id-meta{display:flex;align-items:center;gap:12px;flex-wrap:wrap;padding-bottom:3px}
/* one freshness vocabulary, matching Overview / Journal / Markets */
#page-assistant .ni-fresh{
  display:inline-flex;align-items:center;gap:6px;font-family:var(--font-mono);font-size:11px;
  padding:4px 9px;border-radius:999px;border:1px solid var(--line);background:var(--panel2);color:var(--muted);
}
#page-assistant .ni-fresh::before{content:'';width:6px;height:6px;border-radius:50%;background:var(--muted2)}
#page-assistant .ni-fresh.ok{color:var(--green-text);border-color:rgba(61,220,151,.32);background:rgba(61,220,151,.10)}
#page-assistant .ni-fresh.ok::before{background:var(--green)}
#page-assistant .ni-fresh.stale{color:var(--amber-text);border-color:rgba(251,191,36,.32);background:rgba(251,191,36,.10)}
#page-assistant .ni-fresh.stale::before{background:var(--yellow)}
#page-assistant .ni-fresh.down{color:var(--red-text);border-color:rgba(255,107,107,.34);background:rgba(255,107,107,.10)}
#page-assistant .ni-fresh.down::before{background:var(--red)}
#page-assistant .ni-fresh.busy::before{animation:niPulse 1.4s ease-in-out infinite}
@keyframes niPulse{0%,100%{opacity:.35}50%{opacity:1}}

/* ── grid ── */
#page-assistant .ni-grid{display:grid;grid-template-columns:minmax(0,2fr) minmax(300px,1fr);gap:12px;min-height:0}
#page-assistant .ni-thread{display:flex;flex-direction:column;min-width:0;min-height:0}
#page-assistant .ni-rail{display:flex;flex-direction:column;gap:12px;min-width:0;min-height:0}
#page-assistant .ni-panel{padding:14px 16px 15px;border-radius:var(--radius2)}
#page-assistant .ni-ph{display:flex;align-items:baseline;justify-content:space-between;gap:12px;margin-bottom:11px}
#page-assistant .ni-ph h2{
  font-family:var(--font-mono);font-size:11px;letter-spacing:1.8px;text-transform:uppercase;
  color:var(--gold);margin:0;font-weight:500;
}
#page-assistant .ni-ph h2::before{content:'■ ';font-size:8px}
#page-assistant .ni-sub{font-family:var(--font-mono);font-size:11px;color:var(--muted2)}

/* ── conversation ── */
#page-assistant .ni-log{
  flex:1;min-height:0;overflow-y:auto;padding:2px 2px 4px;font-family:var(--font-mono);
  display:flex;flex-direction:column;gap:9px;
}
#page-assistant .ni-log:focus-visible{outline:2px solid var(--blue);outline-offset:2px}
/* Answers never shrink to fit the box: the log scrolls instead (Pedro 2026-12-14: NOVA's replies were squashed to their header). */
#page-assistant .ni-log>*{flex-shrink:0}
#page-assistant .ni-turn{display:flex;flex-direction:column;gap:9px}
#page-assistant .ni-q{
  align-self:stretch;max-width:none;background:var(--panel2);border:1px solid var(--line);
  border-left:2px solid var(--gold);border-radius:2px;padding:9px 12px;font-size:12px;line-height:1.55;
}
#page-assistant .ni-q .ni-who{
  display:flex;justify-content:space-between;gap:12px;font-family:var(--font-mono);font-size:10px;letter-spacing:1px;
  color:var(--gold);margin-bottom:4px;text-transform:uppercase;
}
#page-assistant .ni-q .ni-who b{font-weight:500}
#page-assistant .ni-q .ni-who time,#page-assistant .ni-time{color:var(--muted2);font-weight:400}
#page-assistant .ni-a{
  background:var(--panel);border:1px solid var(--line);border-left:2px solid var(--mc-white);border-radius:2px;overflow:hidden;
}
#page-assistant .ni-a-head{display:flex;align-items:center;gap:9px;padding:10px 14px 0;flex-wrap:wrap}
#page-assistant .ni-a-who{
  font-family:var(--font-mono);font-size:10px;letter-spacing:1px;color:var(--mc-white);font-weight:500;
}
#page-assistant .ni-a-body{padding:7px 14px 12px;font-size:12px;line-height:1.62;color:var(--mc-white);max-width:74ch}
#page-assistant .ni-a-body p{margin:0 0 .85em}
#page-assistant .ni-a-body p:last-child{margin:0}

/* Grounding strip. Two different facts, kept apart deliberately:
   AVAILABILITY + AGE of each source is provable -- eight GET routes return the
   data and seven carry last_updated. WHETHER THE ASSISTANT INCORPORATED a
   source is NOT reported by /assistant/chat, and cannot be inferred from a
   200: summarize_system_context() wraps each optional context line in a bare
   except, so a healthy route can still be absent from the prompt. The strip
   therefore says "available", never "used". */
#page-assistant .ni-ground{border-top:1px solid var(--line2);background:var(--panel2);padding:9px 14px 10px}
#page-assistant .ni-ground-k{
  font-family:var(--font-mono);font-size:11px;letter-spacing:1.2px;text-transform:uppercase;
  color:var(--muted2);margin-bottom:6px;
}
#page-assistant .ni-chips{display:flex;flex-wrap:wrap;gap:5px}
#page-assistant .ni-chip{
  font-family:var(--font-mono);font-size:11px;padding:3px 8px;border-radius:2px;border:1px solid var(--line);
  background:var(--panel);color:var(--muted);display:inline-flex;align-items:center;gap:5px;
}
#page-assistant .ni-chip::before{content:'';width:5px;height:5px;border-radius:50%;background:var(--muted2)}
#page-assistant .ni-chip.on{color:var(--green-text);border-color:rgba(61,220,151,.30)}
#page-assistant .ni-chip.on::before{background:var(--green)}
#page-assistant .ni-chip.stale{color:var(--amber-text);border-color:rgba(251,191,36,.30)}
#page-assistant .ni-chip.stale::before{background:var(--yellow)}
#page-assistant .ni-chip.off{color:var(--muted2);border-style:dashed}
#page-assistant .ni-chip.off::before{background:transparent;box-shadow:inset 0 0 0 1px var(--muted2)}
#page-assistant .ni-ground-note{font-size:12.5px;color:var(--muted2);line-height:1.45;margin-top:8px}
#page-assistant .ni-ground-note b{color:var(--muted);font-weight:400}

/* honest classification of what a line is */
#page-assistant .ni-kind{
  font-family:var(--font-mono);font-size:11px;padding:2px 7px;border-radius:2px;letter-spacing:.6px;
}
#page-assistant .ni-kind.infer{color:var(--gold);background:var(--panel2);box-shadow:inset 0 0 0 1px var(--line2)}
#page-assistant .ni-kind.na{color:var(--muted2);background:var(--panel2);box-shadow:inset 0 0 0 1px var(--line)}
#page-assistant .ni-kind.warn{color:var(--amber-text);background:rgba(251,191,36,.12);box-shadow:inset 0 0 0 1px rgba(251,191,36,.32)}
#page-assistant .ni-kind.bad{color:var(--red-text);background:rgba(255,107,107,.12);box-shadow:inset 0 0 0 1px rgba(255,107,107,.34)}
#page-assistant .ni-a-note{
  display:flex;gap:8px;align-items:flex-start;padding:9px 14px;background:rgba(var(--ai-rgb),.06);
  border-top:1px solid rgba(var(--ai-rgb),.2);font-size:12.5px;color:var(--muted);line-height:1.45;
}

/* states inside the log */
#page-assistant .ni-state-note{
  font-size:13px;color:var(--muted);line-height:1.55;padding:14px;border:1px dashed var(--line);
  border-radius:3px;background:rgba(255,255,255,.012);
}
#page-assistant .ni-state-note b{display:block;color:var(--text);margin-bottom:4px}
#page-assistant .ni-state-note code{font-family:var(--font-mono);font-size:11px;color:var(--muted)}
#page-assistant .ni-state-note.err{border-color:rgba(255,107,107,.34);background:rgba(255,107,107,.06)}
#page-assistant .ni-state-note.err b{color:var(--red-text)}
#page-assistant .ni-state-note.warn{border-color:rgba(251,191,36,.32);background:rgba(251,191,36,.06)}
#page-assistant .ni-state-note.warn b{color:var(--amber-text)}
#page-assistant .ni-skel{display:flex;flex-direction:column;gap:8px}
#page-assistant .ni-skel i{
  display:block;height:11px;border-radius:2px;
  background:linear-gradient(90deg,var(--panel2) 25%,#25221e 50%,var(--panel2) 75%);
  background-size:200% 100%;animation:niSk 1.3s linear infinite;
}
#page-assistant .ni-skel i:nth-child(2){width:82%}
#page-assistant .ni-skel i:nth-child(3){width:58%}
@keyframes niSk{0%{background-position:200% 0}100%{background-position:-200% 0}}
#page-assistant .ni-thinking{
  display:inline-flex;align-items:center;gap:8px;font-family:var(--font-mono);font-size:11px;color:var(--muted2);
}
#page-assistant .ni-thinking i{
  width:5px;height:5px;border-radius:50%;background:var(--ai);display:inline-block;animation:niBlink 1.2s infinite;
}
#page-assistant .ni-thinking i:nth-child(2){animation-delay:.2s}
#page-assistant .ni-thinking i:nth-child(3){animation-delay:.4s}
@keyframes niBlink{0%,80%,100%{opacity:.25}40%{opacity:1}}

/* ── composer ── */
#page-assistant .ni-composer{
  margin-top:12px;background:var(--panel);border:1px solid var(--line);
  border-radius:var(--radius2);padding:11px 12px;
}
#page-assistant .ni-suggest{display:flex;flex-wrap:wrap;gap:6px;margin-bottom:9px}
#page-assistant .ni-sg{
  font-family:var(--font-mono);font-size:11px;padding:8px 12px;min-height:36px;border-radius:2px;
  border:1px solid var(--line);background:var(--panel2);color:var(--muted);cursor:pointer;
}
#page-assistant .ni-sg:hover{border-color:var(--muted2);color:var(--text)}
#page-assistant .ni-sg:focus-visible{outline:2px solid var(--blue);outline-offset:1px}
#page-assistant .ni-sg[disabled]{opacity:.5;cursor:default}
#page-assistant .ni-crow{display:flex;gap:9px;align-items:flex-end}
#page-assistant .ni-cfield{flex:1;min-width:0;display:flex;flex-direction:column;gap:4px}
#page-assistant .ni-cfield label{
  font-family:var(--font-mono);font-size:11px;letter-spacing:1px;text-transform:uppercase;color:var(--muted2);
}
#page-assistant .ni-cinput{
  width:100%;background:var(--panel2);border:1px solid var(--line);border-radius:2px;
  padding:11px 12px;font-size:13px;color:var(--text);min-height:44px;line-height:1.5;
}
#page-assistant .ni-cinput::placeholder{color:var(--muted2)}
/* A real outline, not a box-shadow standing in for one: outline survives
   forced-colors mode and is what an audit can actually measure. */
#page-assistant .ni-cinput:focus-visible{outline:2px solid var(--blue);outline-offset:1px;border-color:var(--blue)}
#page-assistant .ni-cinput:focus{border-color:var(--blue)}
#page-assistant .ni-ask{
  font-family:var(--font-mono);font-size:11px;letter-spacing:1px;padding:12px 18px;min-height:44px;
  border-radius:2px;cursor:pointer;background:rgba(var(--ai-rgb),.16);color:var(--ai-text);
  border:1px solid rgba(var(--ai-rgb),.34);font-weight:700;
}
#page-assistant .ni-ask:hover{background:rgba(var(--ai-rgb),.24)}
#page-assistant .ni-ask:focus-visible{outline:2px solid var(--blue);outline-offset:1px}
#page-assistant .ni-ask[disabled]{opacity:.55;cursor:default}
#page-assistant .ni-chint{font-family:var(--font-mono);font-size:11px;color:var(--muted2);margin-top:7px}

/* ── rail ── */
#page-assistant .ni-srow{
  display:flex;align-items:center;justify-content:space-between;gap:10px;
  padding:8px 0;border-bottom:1px solid var(--line2);
}
#page-assistant .ni-srow:last-child{border-bottom:0}
#page-assistant .ni-sk{font-size:13px;color:var(--muted)}
#page-assistant .ni-sv{font-family:var(--font-mono);font-size:12px;color:var(--muted2);white-space:nowrap}
#page-assistant .ni-sv.on{color:var(--green-text)}
#page-assistant .ni-sv.stale{color:var(--amber-text)}
#page-assistant .ni-sv.off{color:var(--muted2)}
#page-assistant .ni-rail-note{
  font-family:var(--font-mono);font-size:11px;color:var(--muted2);line-height:1.5;margin-top:9px;
  padding-top:9px;border-top:1px solid var(--line2);
}
#page-assistant .ni-rail-note b{color:var(--muted);font-weight:400}
#page-assistant .ni-rail-note code{font-size:11px}
#page-assistant .ni-rail-empty{font-size:13px;color:var(--muted2)}
#page-assistant .ni-task{
  display:flex;gap:8px;align-items:flex-start;padding:7px 0;border-bottom:1px solid var(--line2);
  font-size:13px;color:var(--muted);
}
#page-assistant .ni-task:last-child{border-bottom:0}
#page-assistant .ni-task::before{
  content:'';width:5px;height:5px;border-radius:50%;background:var(--muted2);margin-top:7px;flex-shrink:0;
}
#page-assistant .ni-focus-line{font-size:13px;color:var(--text);line-height:1.5}
#page-assistant .ni-lim{font-size:12.5px;color:var(--muted2);line-height:1.5}
#page-assistant .ni-lim b{color:var(--muted);font-weight:400}
#page-assistant .ni-lim-open{color:var(--amber-text)}
#page-assistant .ni-sr{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap}

/* ── desktop workspace ──────────────────────────────────────────────────────
   The composer must be reachable without scrolling the page, so on desktop the
   shell becomes a fixed-height workspace and the two columns scroll inside
   themselves. Deliberately inside min-width:768px: an unscoped fit rule placed
   after the mobile media block wins on mobile too and collapses the page. */
@media(min-width:768px){
  .app-shell:has(> .main-content #page-assistant.active){height:100vh;min-height:100vh;overflow:hidden}
  .app-shell:has(> .main-content #page-assistant.active) .main-content{
    min-height:0;display:flex;flex-direction:column;overflow:hidden;
  }
  .app-shell:has(> .main-content #page-assistant.active) > .main-content > .wrap{
    flex:1;min-height:0;display:flex;flex-direction:column;overflow:hidden;padding-bottom:20px;
  }
  #page-assistant.active{flex:1;min-height:0;display:flex;flex-direction:column}
  #page-assistant .ni-grid{flex:1;min-height:0}
  #page-assistant .ni-rail{overflow-y:auto}
}

/* ── mobile ── */
@media(max-width:767px){
  #page-assistant .ni-id{display:block;margin-bottom:12px}
  #page-assistant .ni-id h1{font-size:27px}
  #page-assistant .ni-id-meta{margin-top:9px;padding-bottom:0}
  /* Single column, and the context rail moves BELOW the conversation: the
     answer is the reason the page exists, so it leads. */
  #page-assistant .ni-grid{grid-template-columns:minmax(0,1fr);gap:12px}
  #page-assistant .ni-log{overflow:visible}
  #page-assistant .ni-q{max-width:88%}
  #page-assistant .ni-a-body{max-width:none}
  /* 44px floor for every touch target on the page. */
  #page-assistant .ni-sg{min-height:44px;padding:12px 14px}
  #page-assistant .ni-crow{flex-direction:column;align-items:stretch;gap:9px}
  #page-assistant .ni-ask{width:100%;padding:12px 16px}
}

/* ══════════════════════════════════════════════════════════════════════════
   SETTINGS  (#page-settings)
   Every selector below is scoped to #page-settings, so nothing here can
   reach Overview, Journal, Markets or NOVA Intelligence.
   ══════════════════════════════════════════════════════════════════════════ */

/* ── identity ── */
#page-settings .st-id{display:flex;align-items:flex-end;justify-content:space-between;gap:18px;margin-bottom:9px}
#page-settings .st-kicker{
  font-family:var(--font-mono);font-size:11px;letter-spacing:2px;
  color:var(--muted2);text-transform:uppercase;margin-bottom:5px;
}
#page-settings .st-id h1{
  font-family:var(--font-display);font-size:28px;font-weight:700;letter-spacing:1.5px;margin:0;line-height:1;
}
#page-settings .st-id-meta{display:flex;align-items:center;gap:10px;flex-wrap:wrap;padding-bottom:3px}
#page-settings .st-fresh{
  display:inline-flex;align-items:center;gap:6px;font-family:var(--font-mono);font-size:11px;
  padding:4px 9px;border-radius:999px;border:1px solid var(--line);background:var(--panel2);color:var(--muted);
}
#page-settings .st-fresh::before{content:'';width:6px;height:6px;border-radius:50%;background:var(--muted2)}
#page-settings .st-fresh.ok{color:var(--green-text);border-color:rgba(61,220,151,.32);background:rgba(61,220,151,.10)}
#page-settings .st-fresh.ok::before{background:var(--green)}
#page-settings .st-fresh.down{color:var(--red-text);border-color:rgba(255,107,107,.34);background:rgba(255,107,107,.10)}
#page-settings .st-fresh.down::before{background:var(--red)}
#page-settings .st-fresh.busy::before{animation:stPulse 1.4s ease-in-out infinite}
@keyframes stPulse{0%,100%{opacity:.35}50%{opacity:1}}

/* ── configuration status band ── */
#page-settings .st-band{
  display:grid;grid-template-columns:repeat(4,1fr);gap:1px;background:var(--line);
  border:1px solid var(--line);border-radius:var(--radius2);overflow:hidden;margin-bottom:9px;
}
#page-settings .st-bcell{background:var(--panel);padding:9px 14px 10px;display:flex;flex-direction:column;gap:2px;min-width:0}
#page-settings .st-bk{
  font-family:var(--font-mono);font-size:11px;letter-spacing:1.1px;text-transform:uppercase;color:var(--muted2);
}
#page-settings .st-bv{font-family:var(--font-display);font-size:20px;font-weight:700;line-height:1.05;letter-spacing:.6px}
#page-settings .st-bv.ok{color:var(--green-text)}
#page-settings .st-bv.env{color:var(--amber-text)}
#page-settings .st-bv.ro{color:var(--muted)}
#page-settings .st-bv.no{color:var(--muted2)}
#page-settings .st-bs{font-family:var(--font-mono);font-size:11px;color:var(--muted2)}

/* ── independent column stacks ──────────────────────────────────────────────
   `align-items:start`, not stretch: each column flows on its own, so the third
   left-hand section starts straight after Working Memory rather than waiting
   for the taller rail to end. */
#page-settings .st-grid{
  display:grid;grid-template-columns:minmax(0,1.42fr) minmax(310px,1fr);gap:12px;align-items:start;
}
#page-settings .st-col{display:flex;flex-direction:column;gap:12px;min-width:0}
#page-settings .st-panel{
  padding:11px 15px 12px;border-radius:var(--radius2);min-width:0;display:flex;flex-direction:column;
}
#page-settings .st-ph{display:flex;align-items:baseline;justify-content:space-between;gap:12px;margin-bottom:4px}
#page-settings .st-ph h2{
  font-family:var(--font-mono);font-size:11px;letter-spacing:1.8px;text-transform:uppercase;
  color:var(--ai-text);margin:0;font-weight:700;
}
#page-settings .st-pdesc{font-size:12.5px;color:var(--muted2);line-height:1.45;margin:0 0 9px}
#page-settings .st-pdesc b{color:var(--muted);font-weight:400}

/* scope badges: where a value actually lives */
#page-settings .st-tag{
  font-family:var(--font-mono);font-size:11px;padding:2px 7px;border-radius:2px;letter-spacing:.5px;white-space:nowrap;
}
#page-settings .st-tag.env{color:var(--amber-text);background:rgba(251,191,36,.12);box-shadow:inset 0 0 0 1px rgba(251,191,36,.30)}
#page-settings .st-tag.browser{color:#e5c678;background:rgba(var(--accent-rgb),.12);box-shadow:inset 0 0 0 1px rgba(var(--accent-rgb),.30)}
#page-settings .st-tag.server{color:var(--green-text);background:rgba(61,220,151,.12);box-shadow:inset 0 0 0 1px rgba(61,220,151,.28)}
#page-settings .st-tag.na{color:var(--muted2);background:var(--panel2);box-shadow:inset 0 0 0 1px var(--line)}

/* ── rows ── */
#page-settings .st-row{
  display:flex;align-items:center;justify-content:space-between;gap:12px;
  padding:6px 0;border-bottom:1px solid var(--line2);
}
#page-settings .st-row:last-child{border-bottom:0}
#page-settings .st-rk{font-size:13px;color:var(--muted);min-width:0}
#page-settings .st-rsub{
  display:block;font-family:var(--font-mono);font-size:11px;color:var(--muted2);margin-top:2px;
}
#page-settings .st-rv{font-family:var(--font-mono);font-size:12px;color:var(--text);text-align:right;white-space:nowrap}
#page-settings .st-rv.on{color:var(--green-text)}
#page-settings .st-rv.off{color:var(--muted2)}
#page-settings .st-rv.warn{color:var(--amber-text)}

/* ── tile picker: the one genuinely savable preference ── */
#page-settings .st-tiles{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:6px;margin:1px 0 8px}
#page-settings .st-tile{
  font-family:var(--font-mono);font-size:11px;padding:10px 8px;min-height:44px;border-radius:2px;cursor:pointer;
  border:1px solid var(--line);background:var(--panel2);color:var(--muted);
  display:inline-flex;align-items:center;justify-content:center;gap:6px;
}
#page-settings .st-tile:hover{border-color:var(--muted2);color:var(--text)}
#page-settings .st-tile:focus-visible{outline:2px solid var(--blue);outline-offset:1px}
#page-settings .st-tile[aria-pressed="true"]{
  color:var(--ai-text);background:rgba(var(--ai-rgb),.14);border-color:rgba(var(--ai-rgb),.34);font-weight:700;
}
/* Literal glyphs, not CSS backslash escapes: this stylesheet lives inside a
   Python string, where a CSS \2713 is read as the octal escape \271 plus '3'
   and renders as garbage. Same for \26A0. */
#page-settings .st-tile[aria-pressed="true"]::before{content:'✓';font-size:11px}
#page-settings .st-count{font-family:var(--font-mono);font-size:11px;color:var(--muted2)}
#page-settings .st-count.bad{color:var(--red-text)}

/* ── save bar ── */
#page-settings .st-savebar{
  display:flex;align-items:center;gap:9px;flex-wrap:wrap;margin-top:8px;padding-top:8px;border-top:1px solid var(--line2);
}
#page-settings .st-btn{
  font-family:var(--font-mono);font-size:11px;letter-spacing:.8px;padding:11px 16px;min-height:44px;
  border-radius:2px;cursor:pointer;border:1px solid var(--line);background:var(--panel2);color:var(--muted);font-weight:700;
}
#page-settings .st-btn:hover{border-color:var(--muted2);color:var(--text)}
#page-settings .st-btn:focus-visible{outline:2px solid var(--blue);outline-offset:1px}
#page-settings .st-btn.primary{background:rgba(var(--ai-rgb),.16);color:var(--ai-text);border-color:rgba(var(--ai-rgb),.34)}
#page-settings .st-btn.primary:hover{background:rgba(var(--ai-rgb),.24)}
#page-settings .st-btn.danger{background:rgba(255,107,107,.10);color:var(--red-text);border-color:rgba(255,107,107,.32)}
#page-settings .st-btn.danger:hover{background:rgba(255,107,107,.18)}
#page-settings .st-btn[disabled]{opacity:.5;cursor:default}
#page-settings .st-btn[disabled]:hover{border-color:var(--line);color:var(--muted)}
#page-settings .st-savemsg{font-family:var(--font-mono);font-size:11px;display:inline-flex;align-items:center;gap:6px}
#page-settings .st-savemsg.idle{color:var(--muted2)}
#page-settings .st-savemsg.dirty{color:var(--amber-text)}
#page-settings .st-savemsg.saving{color:var(--muted)}
#page-settings .st-savemsg.ok{color:var(--green-text)}
#page-settings .st-savemsg.err{color:var(--red-text)}
#page-settings .st-sp{
  width:9px;height:9px;border-radius:50%;border:2px solid rgba(167,177,194,.3);border-top-color:var(--muted);
  display:inline-block;animation:stSpin .7s linear infinite;
}
@keyframes stSpin{to{transform:rotate(360deg)}}
#page-settings .st-fielderr{
  font-size:12.5px;color:var(--red-text);line-height:1.45;margin-top:9px;display:flex;gap:7px;align-items:flex-start;
}
#page-settings .st-fielderr[hidden]{display:none}
#page-settings .st-fielderr::before{content:'⚠';flex-shrink:0}

/* ── notes and callouts ── */
#page-settings .st-note{
  font-size:12.5px;color:var(--muted2);line-height:1.4;margin-top:8px;padding-top:8px;border-top:1px solid var(--line2);
}
#page-settings .st-note[hidden]{display:none}
#page-settings .st-note b{color:var(--muted);font-weight:400}
#page-settings .st-note code{font-family:var(--font-mono);font-size:11px}
#page-settings .st-callout{border-radius:2px;padding:9px 11px;font-size:12.5px;line-height:1.4;margin-top:9px}
#page-settings .st-callout code{font-family:var(--font-mono);font-size:11px}
#page-settings .st-callout.warn{color:var(--amber-text);background:rgba(251,191,36,.08);border:1px solid rgba(251,191,36,.26)}
#page-settings .st-callout.warn b{color:var(--amber-text);font-weight:700}
#page-settings .st-callout.err{
  color:var(--red-text);background:rgba(255,107,107,.07);border:1px solid rgba(255,107,107,.28);margin:0 0 12px;
}
#page-settings .st-callout.err b{color:var(--red-text);font-weight:700}

/* Confirmation stays the size of the action it governs — it never grows to
   fill the page. */
#page-settings .st-confirm{
  margin-top:9px;border:1px solid rgba(255,107,107,.32);background:rgba(255,107,107,.06);
  border-radius:2px;padding:12px 13px;max-width:560px;
}
#page-settings .st-confirm h3{
  font-family:var(--font-mono);font-size:11px;letter-spacing:1.2px;text-transform:uppercase;
  color:var(--red-text);margin:0 0 6px;font-weight:700;
}
#page-settings .st-confirm p{font-size:12.5px;color:var(--muted);line-height:1.5;margin:0 0 10px}
#page-settings .st-confirm code{font-family:var(--font-mono);font-size:11px}
#page-settings .st-confirm .st-cbtns{display:flex;gap:8px;flex-wrap:wrap}

/* ── boundaries list ── */
#page-settings .st-bgrid{display:flex;flex-direction:column;gap:0}
#page-settings .st-bitem{padding:5px 0;border-bottom:1px solid var(--line2);min-width:0}
#page-settings .st-bitem:last-child{border-bottom:0}
#page-settings .st-bitem h3{
  font-family:var(--font-mono);font-size:11px;letter-spacing:1px;text-transform:uppercase;
  color:var(--muted);margin:0 0 3px;font-weight:700;
}
#page-settings .st-bitem p{font-size:12.5px;color:var(--muted2);line-height:1.4;margin:0}
#page-settings .st-bitem p b{color:var(--muted);font-weight:400}
#page-settings .st-bitem code{font-family:var(--font-mono);font-size:11px}

/* ── loading / unavailable, sized to the content they stand in for ── */
#page-settings .st-skel{display:flex;flex-direction:column;gap:9px}
#page-settings .st-skel i{
  display:block;height:12px;border-radius:2px;
  background:linear-gradient(90deg,var(--panel2) 25%,#25221e 50%,var(--panel2) 75%);
  background-size:200% 100%;animation:stSk 1.3s linear infinite;
}
#page-settings .st-skel.rows i{height:34px}
#page-settings .st-skel.st-tiles-sk{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:6px}
#page-settings .st-skel.st-tiles-sk i{height:44px}
#page-settings .st-skel i:nth-child(even){opacity:.75}
@keyframes stSk{0%{background-position:200% 0}100%{background-position:-200% 0}}
#page-settings .st-unavail{
  display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center;gap:8px;
  min-height:150px;border:1px dashed rgba(255,107,107,.30);border-radius:2px;
  background:rgba(255,107,107,.04);padding:20px 18px;
}
#page-settings .st-unavail .u1{
  font-family:var(--font-mono);font-size:11px;letter-spacing:1.2px;text-transform:uppercase;
  color:var(--red-text);font-weight:700;
}
#page-settings .st-unavail .u2{font-size:12.5px;color:var(--muted2);line-height:1.5;max-width:34ch}
#page-settings .st-unavail code{font-family:var(--font-mono);font-size:11px}
#page-settings .st-sr{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap}

/* ── state driving ──────────────────────────────────────────────────────────
   `display:revert` reverts to the USER-AGENT value (block for a div), not to
   the value this stylesheet set, so revealing a grid or flex container that
   way silently turns it into a block. Each element declares its intrinsic
   display in --st-d and the reveal rule restores that. */
#page-settings [data-when]{--st-d:block}
#page-settings .st-band[data-when],#page-settings .st-tiles[data-when],
#page-settings .st-skel.st-tiles-sk[data-when]{--st-d:grid}
#page-settings .st-skel[data-when],#page-settings .st-unavail[data-when],
#page-settings .st-savebar[data-when],#page-settings .st-fielderr[data-when]{--st-d:flex}
/* The doubled [data-when] raises this to specificity (1,2,0) so it outranks
   two-class component rules such as `.st-skel.st-tiles-sk{display:grid}`.
   Without it the loading skeleton kept rendering underneath the loaded tiles
   — 144px of duplicate content that the state attribute appeared to hide. */
#page-settings [data-when][data-when]{display:none}
#page-settings[data-st-state="loaded"]  [data-when~="loaded"][data-when],
#page-settings[data-st-state="loading"] [data-when~="loading"][data-when],
#page-settings[data-st-state="error"]   [data-when~="error"][data-when]{display:var(--st-d)}
#page-settings[data-st-state="loaded"] .st-fielderr[hidden],
#page-settings[data-st-state="loaded"] .st-note[hidden]{display:none}

/* ── desktop: the legacy shell chrome is suppressed for this page too ── */
.wrap:has(> #page-settings.active) > .content-header,
.wrap:has(> #page-settings.active) > .live-strip-row,
.wrap:has(> #page-settings.active) > .footer{display:none}
/* Settings is composed to fit 1440x1000; the shared wrap padding is trimmed
   for this page only so the clean state needs no desktop scrolling. */
.wrap:has(> #page-settings.active){padding-top:12px;padding-bottom:8px}

/* ── mobile ── */
@media(max-width:767px){
  #page-settings .st-id{display:block}
  #page-settings .st-id h1{font-size:27px}
  #page-settings .st-id-meta{margin-top:9px;padding-bottom:0}
  #page-settings .st-band{grid-template-columns:repeat(2,1fr)}
  #page-settings .st-grid{grid-template-columns:minmax(0,1fr)}
  #page-settings .st-row{flex-direction:column;align-items:flex-start;gap:4px}
  #page-settings .st-rv{text-align:left}
  #page-settings .st-tiles,#page-settings .st-skel.st-tiles-sk{grid-template-columns:repeat(3,minmax(0,1fr));gap:7px}
  /* 44px floor for every touch target on the page. */
  #page-settings .st-btn{width:100%;justify-content:center;text-align:center}
  #page-settings .st-savebar{flex-direction:column;align-items:stretch}
  #page-settings .st-savemsg{justify-content:center;padding:4px 0}
  #page-settings .st-confirm{max-width:none}
  #page-settings .st-confirm .st-cbtns{flex-direction:column}
}

/* 
   MISSION CONTROL THEME (approved by Pedro 2026-11-30)
   Spec: NOVA-Work-Progress/NOVA_DESIGN_SYSTEM_MISSION_CONTROL.md
   Dark-terminal look: hairline panels, small uppercase mono labels,
   thin mono numbers, glow only where data earns it. Light theme keeps
   its own tokens. No external font request (house rule): the font
   stacks use locally-installed faces only.
    */
:root{
  --font-mono:'JetBrains Mono',ui-monospace,'Cascadia Mono','Cascadia Code','SF Mono',Menlo,Consolas,monospace;
  --font-ui:'Inter',system-ui,-apple-system,'Segoe UI Variable Text','Segoe UI',Roboto,sans-serif;
  --font-display:'Inter',system-ui,-apple-system,'Segoe UI Variable Display','Segoe UI',Roboto,sans-serif;
}
:root,html[data-theme="dark"]{
  --bg:#080c12;--bg2:#0a0f16;--panel:#0b1018;--panel2:#0f151e;
  --line:#18212b;--line2:#222d39;
  --text:#e6e9ec;--muted:#8a949f;--muted2:#737d88;
  --blue:#d5a150;--blue2:#b8873e;--blue-text:#e2b871;
  --green:#77cb80;--green-text:#9bd9a2;--green2:rgba(119,203,128,.09);
  --yellow:#d5a150;--amber-text:#e2b871;--gold:#d5a150;
  --red:#d0605f;--red-text:#e58b8a;--red2:rgba(208,96,95,.09);
  --shadow:none;--shadow2:none;
  --mc-white:#f1ece2;--mc-grid:#141c25;
  --mc-glow-green:0 0 7px rgba(119,203,128,.55);
  --mc-glow-red:0 0 7px rgba(208,96,95,.55);
}
html[data-theme="light"]{--mc-white:#171513;--mc-grid:#ebe6df;--mc-glow-green:none;--mc-glow-red:none}

/* Panels: flat, hairline, square-ish. */
.panel,.card{border-radius:2px;box-shadow:none}
.kicker{
  font-family:var(--font-mono);font-size:10px;letter-spacing:.14em;
  color:var(--text);display:flex;align-items:center;gap:8px;
}
.kicker::before{content:'';flex-shrink:0;width:4px;height:4px;background:currentColor}
.section-title{font-family:var(--font-display);font-weight:500;letter-spacing:-.01em}
th{font-family:var(--font-mono);letter-spacing:.12em;font-size:9.5px}
td{font-weight:500}
.footer{font-family:var(--font-mono);font-size:10px;letter-spacing:.08em;color:var(--muted2);border-top:1px solid var(--line)}

/* Data glow: earned by state, not decoration. */
.up{color:var(--green)}.dn{color:var(--red)}
html:not([data-theme="light"]) .risk-low{box-shadow:var(--mc-glow-green)}

/*  Top bar (content-header) + LIVE line (live-strip-row)  */
.mc-topbar{
  display:flex;align-items:center;flex-wrap:nowrap;gap:10px;margin:0;
  height:42px;padding:0 16px;border-bottom:1px solid var(--line);background:var(--bg);
  font-family:var(--font-mono);font-size:11px;
}
.mc-brand{font-family:var(--font-mono);font-size:12px;font-weight:700;letter-spacing:.16em;color:var(--mc-white);white-space:nowrap}
.mc-brand i{font-style:normal;font-weight:400;color:var(--muted2);margin:0 6px}
.mc-pill{
  display:inline-flex;align-items:center;gap:7px;white-space:nowrap;
  border:1px solid var(--line2);border-radius:3px;padding:4px 8px;
  font-family:var(--font-mono);font-size:10.5px;letter-spacing:.04em;color:var(--muted);background:transparent;
}
.mc-pill .d{width:6px;height:6px;border-radius:50%;background:var(--muted2);flex-shrink:0}
.mc-pill.online{color:var(--text)}.mc-pill.online .d{background:var(--green);box-shadow:0 0 6px var(--green)}
.mc-pill.offline{color:var(--red)}.mc-pill.offline .d{background:var(--red);box-shadow:0 0 6px var(--red)}
.mc-pill.connecting .d{background:var(--gold);box-shadow:0 0 6px var(--gold)}
.mc-pill b{font-weight:500;color:var(--text);letter-spacing:.06em}
.mc-sp{flex:1}
.mc-clock{font-family:var(--font-mono);font-size:17px;font-weight:300;color:var(--mc-white);letter-spacing:.04em;white-space:nowrap;font-variant-numeric:tabular-nums}
.mc-clock small{font-size:9px;color:var(--muted2);margin-left:4px;letter-spacing:.1em}
.mc-sync{font-family:var(--font-mono);font-size:9.5px;color:var(--muted2);white-space:nowrap}

/* Global voice uplink: one restrained command surface shared by every page. */
.voice-mic{
  display:inline-flex;align-items:center;gap:7px;height:28px;padding:0 8px;
  border:1px solid var(--line2);border-radius:2px;background:transparent;color:var(--muted);
  font:500 8.5px/1 var(--font-mono);letter-spacing:.09em;cursor:pointer;
}
.voice-mic:hover:not(:disabled),.voice-mic:focus-visible{border-color:var(--gold);color:var(--mc-white)}
.voice-mic:focus-visible,.voice-action:focus-visible,.voice-stop-speech:focus-visible,.voice-switch:focus-within{outline:2px solid var(--gold);outline-offset:2px}
.voice-mic:disabled{opacity:.42;cursor:not-allowed}
.voice-mic[aria-pressed="true"]{border-color:var(--gold);color:var(--mc-white);box-shadow:0 0 12px rgba(213,161,80,.16)}
.voice-mic-glyph{position:relative;width:10px;height:14px;border:1px solid currentColor;border-radius:5px 5px 4px 4px}
.voice-mic-glyph::before{content:'';position:absolute;left:-4px;top:5px;width:16px;height:8px;border:1px solid currentColor;border-top:0;border-radius:0 0 8px 8px}
.voice-mic-glyph::after{content:'';position:absolute;left:4px;top:13px;width:1px;height:4px;background:currentColor}
.voice-mic-glyph i{position:absolute;left:1px;right:1px;bottom:1px;height:3px;background:var(--gold);opacity:.7}

.voice-hud{
  position:fixed;z-index:600;left:calc(var(--sidebar-w) + (100vw - var(--sidebar-w))/2);bottom:22px;
  transform:translateX(-50%);width:min(760px,calc(100vw - var(--sidebar-w) - 36px));
  padding:10px 12px 9px;border:1px solid var(--line2);border-top-color:rgba(213,161,80,.65);
  border-radius:2px;background:#080c12;color:var(--text);font-family:var(--font-mono);
  box-shadow:0 0 28px rgba(8,12,18,.88),0 0 16px rgba(213,161,80,.08);overflow:hidden;
}
.voice-hud[hidden]{display:none}
/* The HUD stays a dark console in both themes; pin its palette so light-theme
   tokens (dark text) never land on the dark surface. */
html[data-theme="light"] .voice-hud{--text:#e6e9ec;--muted:#8a949f;--muted2:#737d88;--line:#18212b;--line2:#222d39;--panel:#0b1018;--mc-white:#f1ece2;--gold:#d5a150;--red:#d0605f;box-shadow:0 10px 40px rgba(15,23,42,.28)}
.voice-mic{gap:11px;padding-left:12px}
.voice-hud-scan{position:absolute;inset:0;pointer-events:none;background:linear-gradient(90deg,transparent,rgba(241,236,226,.025),transparent);transform:translateX(-100%);animation:voiceScan 2.8s linear infinite}
@keyframes voiceScan{to{transform:translateX(100%)}}
.voice-hud-head{position:relative;display:grid;grid-template-columns:1fr auto auto auto;align-items:center;gap:14px;padding-bottom:7px;border-bottom:1px solid var(--line)}
.voice-hud-kicker{font-size:9px;letter-spacing:.16em;color:var(--muted)}
.voice-hud-kicker i{display:inline-block;width:5px;height:5px;margin-right:7px;background:var(--gold);box-shadow:0 0 7px var(--gold)}
.voice-hud-state{font-size:10px;letter-spacing:.1em;text-transform:uppercase;color:var(--mc-white)}
.voice-hud-time{font-size:12px;font-weight:300;font-variant-numeric:tabular-nums;color:var(--gold)}
.voice-waveform{display:block;width:100%;height:70px;margin:7px 0 5px;border-block:1px solid var(--line);background:linear-gradient(90deg,transparent,rgba(78,122,146,.05),transparent)}
.voice-transcript{min-height:18px;font-family:var(--font-ui);font-size:12px;line-height:1.5;color:var(--mc-white)}
.voice-confirm-card{margin-top:9px;padding-top:8px;border-top:1px solid var(--line2)}
.voice-confirm-card[hidden]{display:none}
.voice-confirm-label{margin-bottom:7px;font-size:8.5px;letter-spacing:.14em;color:var(--gold)}
.voice-fields{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));border-top:1px solid var(--line);border-left:1px solid var(--line)}
.voice-field{min-width:0;padding:6px 7px;border-right:1px solid var(--line);border-bottom:1px solid var(--line)}
.voice-field b{display:block;margin-bottom:3px;font-size:8px;font-weight:500;letter-spacing:.12em;text-transform:uppercase;color:var(--muted2)}
.voice-field span{display:block;overflow-wrap:anywhere;font-size:10.5px;line-height:1.35;color:var(--text);white-space:normal}
.voice-actions{display:flex;gap:7px;margin-top:8px}
.voice-action,.voice-stop-speech{padding:6px 10px;border:1px solid var(--line2);border-radius:2px;background:transparent;color:var(--muted);font:500 9px/1 var(--font-mono);letter-spacing:.08em;text-transform:uppercase;cursor:pointer}
.voice-action:hover,.voice-stop-speech:hover:not(:disabled){border-color:var(--gold);color:var(--mc-white)}
.voice-action.primary{border-color:rgba(213,161,80,.7);color:var(--gold)}
.voice-action:disabled,.voice-stop-speech:disabled{opacity:.4;cursor:default}
.voice-hud-close{width:22px;height:22px;display:grid;place-items:center;padding:0;border:1px solid var(--line2);border-radius:2px;background:transparent;color:var(--muted);font:400 15px/1 var(--font-mono);cursor:pointer}
.voice-hud-close:hover{border-color:var(--gold);color:var(--mc-white)}
.voice-hud-close:focus-visible{outline:2px solid var(--gold);outline-offset:2px}
.voice-hud-foot{display:flex;align-items:center;gap:12px;margin-top:8px;padding-top:7px;border-top:1px solid var(--line)}
.voice-switch{display:inline-flex;align-items:center;gap:7px;min-height:24px;color:var(--muted);font-size:9px;letter-spacing:.06em;cursor:pointer}
.voice-switch input{position:absolute;opacity:0;pointer-events:none}
.voice-switch-track{position:relative;width:27px;height:13px;border:1px solid var(--line2);border-radius:3px;background:var(--panel)}
.voice-switch-track i{position:absolute;left:2px;top:2px;width:7px;height:7px;background:var(--muted2);transition:transform .14s ease,background .14s ease}
.voice-switch input:checked+.voice-switch-track{border-color:rgba(213,161,80,.7)}
.voice-switch input:checked+.voice-switch-track i{transform:translateX(14px);background:var(--gold);box-shadow:0 0 5px rgba(213,161,80,.6)}
.voice-hud-usage{font-size:9px;color:var(--muted);font-family:var(--font-mono)}
.voice-hud-hint{margin-left:auto;font-size:9px;color:var(--red)}
.voice-hud-hint[hidden]{display:none}

.mc-liveline{
  display:grid;grid-template-columns:auto minmax(0,1fr);gap:12px;align-items:center;
  height:28px;margin:0;padding:0 16px;border-bottom:1px solid var(--line);background:var(--bg);
}
.mc-liveline .live-label{
  display:flex;align-items:center;gap:6px;padding:0;border:0;border-radius:0;background:transparent;
  font-family:var(--font-mono);font-size:10px;font-weight:700;letter-spacing:.14em;color:var(--green);
}
.mc-liveline .live-label::before{content:'';width:6px;height:6px;border-radius:50%;background:var(--green);box-shadow:0 0 6px var(--green);animation:pulse 2s ease-in-out infinite}
.mc-liveline .ticker-wrap{height:28px;border:0;border-radius:0;background:transparent}
.mc-liveline .ticker-wrap::before{background:linear-gradient(to right,var(--bg),transparent)}
.mc-liveline .ticker-wrap::after{background:linear-gradient(to left,var(--bg),transparent)}
.mc-liveline .ticker-item{font-family:var(--font-mono);font-size:10.5px;color:var(--muted)}
.mc-liveline .ticker-item b{color:var(--gold);font-weight:500;letter-spacing:.06em}

/*  Sidebar (desktop only: tablet/mobile keep their responsive bars)  */
.nav-grp{display:none}
@media(min-width:1024px){
  :root{--sidebar-w:184px}
  .sidebar{gap:0;padding:4px 0 10px;background:var(--bg)}
  /* Brand lives in the top bar on desktop (+ NOVA // D.O.N.N.A). */
  .sidebar-brand{display:none}
  .sidebar-mark{width:8px;height:8px;border-radius:1px;background:var(--green);box-shadow:0 0 8px var(--green)}
  .sidebar-wordmark{font-family:var(--font-mono);font-size:13px;letter-spacing:.2em}
  .sidebar-subtitle{font-size:9px;letter-spacing:.14em}
  .nav{gap:0}
  .nav-grp{display:block;padding:14px 16px 6px;font-family:var(--font-mono);font-size:9px;letter-spacing:.18em;color:var(--muted2)}
  .tab-btn{
    font-family:var(--font-ui);font-size:13px;font-weight:500;letter-spacing:0;
    min-height:34px;padding:7px 16px;border:0;border-radius:0;gap:10px;
  }
  .tab-btn::before{width:14px;height:14px}
  .tab-btn:hover{background:var(--panel)}
  .tab-btn.active{background:var(--panel2);color:var(--mc-white);box-shadow:inset 2px 0 0 var(--gold)}
  .theme-toggle{margin:10px 16px 6px;width:auto;min-height:32px;border-radius:2px;font-size:10px;background:transparent}
  .sidebar-status{margin:0 16px;border-radius:2px;background:transparent;border:1px solid var(--line2);font-size:10px}
  .sidebar-status.online .d{box-shadow:0 0 6px var(--green)}
  .wrap{padding-top:14px}
}
@media(max-width:1023px){
  .mc-topbar{height:auto;min-height:38px;flex-wrap:wrap;padding:6px 12px}
  .mc-sync{display:none}
  .voice-hud{left:50%;width:min(760px,calc(100vw - 24px))}
}
@media(max-width:767px){
  .mc-topbar .mc-brand,.mc-topbar .mc-clock small,.mc-liveline{display:none}
  .voice-mic-key{display:none}
  .voice-hud{bottom:76px;width:calc(100vw - 16px);padding:9px}
  .voice-fields{grid-template-columns:repeat(2,minmax(0,1fr))}
  .voice-hud-foot{align-items:flex-start;flex-wrap:wrap}
  .voice-hud-hint{width:100%;margin-left:0}
}
@media(prefers-reduced-motion:reduce){
  .voice-hud-scan{display:none}.voice-switch-track i{transition:none}
}

/* -- Mission Control: page identity titles (no serif) -- */
.jn-page-id h1,.mk-title{font-family:var(--font-display);font-size:30px;font-weight:500;letter-spacing:-.02em}
.mk-news-lead h3{font-family:var(--font-display);font-weight:500;letter-spacing:-.02em}
.jn-kicker{font-size:10px;letter-spacing:.16em}

/* -- Mission Control: Journal -- */
.jn-work-tabs button{font-family:var(--font-ui);font-weight:500}
.jn-work-tabs button.active{border-bottom-color:var(--gold)}
.jn-dash-label,.jn-fglabel{font-size:9.5px;letter-spacing:.14em}
.jn-chip{background:transparent;border-color:var(--line2);font-size:10.5px;letter-spacing:.04em;min-height:30px;padding:6px 11px}
.jn-chip:hover{border-color:var(--muted2);color:var(--text)}
.jn-chip.active{background:var(--panel2);border-color:var(--muted2);color:var(--mc-white);font-weight:500}
.jn-action{background:transparent}

.jn-rail{background:var(--panel);border:1px solid var(--line)}
.jn-rail .ri:first-child{padding-left:16px}
.jn-rail .ri .l{font-family:var(--font-mono);font-size:9px;letter-spacing:.14em;color:var(--muted);display:flex;align-items:center;gap:6px}
.jn-rail .ri .l::before{content:'';width:5px;height:5px;background:var(--gold);flex-shrink:0}
.jn-rail .ri:first-child .l::before{background:var(--green)}
.jn-rail .ri .v{font-weight:300;font-size:26px;letter-spacing:-.02em;margin-top:2px}
html:not([data-theme="light"]) .jn-rail .ri .v.up{text-shadow:0 0 14px rgba(119,203,128,.35)}
html:not([data-theme="light"]) .jn-rail .ri .v.down{text-shadow:0 0 14px rgba(208,96,95,.3)}
.jn-rail .ri .s{font-size:11.5px;color:var(--muted2)}

.jn-dash-panel{padding:12px 14px 14px;border-radius:2px}
.jn-sec-head h2{font-family:var(--font-mono);font-size:10px;font-weight:500;letter-spacing:.14em;text-transform:uppercase;color:var(--text);display:flex;align-items:center;gap:8px}
.jn-sec-head h2::before{content:'';width:4px;height:4px;background:currentColor;flex-shrink:0}
.jn-sec-head .meta{font-family:var(--font-mono);font-size:10px;color:var(--muted2);letter-spacing:.02em}
.jn-dash-bar rect{rx:1px}
.jn-eq-area{fill:color-mix(in srgb, var(--red) 10%, transparent)}

.jn-underwater{margin-top:2px}
.jn-uw-head{display:flex;justify-content:space-between;align-items:baseline;font-family:var(--font-mono);font-size:9.5px;letter-spacing:.14em;text-transform:uppercase;color:var(--muted2);padding:0 2px 3px}
.jn-uw-head b{font-weight:500;letter-spacing:.04em;text-transform:none;color:var(--muted)}
.jn-uw-head b.down{color:var(--red)}
.jn-underwater svg{display:block;width:100%;height:44px}
.jn-underwater rect{fill:var(--red);opacity:.78}

.jn-mc-panel{grid-column:1/3}
.jn-mc svg{display:block;width:100%;height:auto;margin-top:6px}
.jn-mc-ghosts path,.jn-mc-fan path{fill:none;stroke-width:1}
html:not([data-theme="light"]) .jn-mc-ghosts,html:not([data-theme="light"]) .jn-mc-fan{mix-blend-mode:screen}
.jn-mc-ghosts path{stroke:var(--mc-white);stroke-opacity:.06}
.jn-mc-fan path{stroke-opacity:.13}
.jn-mc-fan .hi{stroke:var(--green)}.jn-mc-fan .mid{stroke:var(--gold)}.jn-mc-fan .lo{stroke:#8b939c}
.jn-mc-real{fill:none;stroke:var(--mc-white);stroke-width:2;stroke-linejoin:round}
html:not([data-theme="light"]) .jn-mc-real{filter:drop-shadow(0 0 5px rgba(255,255,255,.75))}
.jn-mc-now{fill:var(--mc-white)}
.jn-mc-split{stroke:var(--line2);stroke-dasharray:2 3}
.jn-mc-zone{fill:var(--muted2);font-family:var(--font-mono);font-size:9px;letter-spacing:.12em}
.jn-mc-tag{color:var(--text)}.jn-mc-tag.hi{color:var(--green)}.jn-mc-tag.lo{color:#8b939c}
.jn-mc-tag rect{fill:var(--panel);stroke:currentColor;stroke-opacity:.45}
.jn-mc-tag text{fill:currentColor;font-family:var(--font-mono);font-size:10px}
.jn-mc-legend{display:flex;flex-wrap:wrap;align-items:center;gap:8px 16px;padding:8px 2px 0;font-family:var(--font-mono);font-size:10px;color:var(--muted2)}
.jn-mc-legend span{display:inline-flex;align-items:center;gap:6px}
.jn-mc-legend span::before{content:'';width:14px;height:2px;background:#8b939c}
.jn-mc-legend .real::before{background:var(--mc-white)}.jn-mc-legend .hi::before{background:var(--green)}.jn-mc-legend .mid::before{background:var(--gold)}
.jn-mc-legend em{margin-left:auto;font-style:normal;color:var(--muted)}
.jn-mc-legend em b{font-weight:500}
.jn-mc-empty{display:grid;grid-template-columns:auto minmax(0,1fr);gap:10px 20px;align-items:center;padding:16px 4px 6px}
.jn-mc-empty-n{font-family:var(--font-mono);font-size:30px;font-weight:300;color:var(--muted2);letter-spacing:-.02em}
.jn-mc-empty-n b{font-weight:300;color:var(--mc-white)}
.jn-mc-empty-t{font-size:13px;line-height:1.5;color:var(--muted);max-width:78ch}
.jn-mc-prog{grid-column:1/-1;height:4px;background:var(--line2)}
.jn-mc-prog i{display:block;height:100%;background:var(--green);box-shadow:var(--mc-glow-green)}

.jn-heat-grid{display:grid;grid-template-columns:34px repeat(12,minmax(0,1fr)) 54px;gap:3px;align-items:center;font-family:var(--font-mono);font-size:9.5px;color:var(--muted2);margin-top:8px}
.jn-heat-grid .h{text-align:center}.jn-heat-grid .h.t{text-align:right}
.jn-heat-grid .yr{color:var(--muted)}
.jn-heat-grid .c{height:30px;display:flex;align-items:center;justify-content:center;overflow:hidden;background:var(--panel2);font-size:8.5px;color:rgba(255,255,255,.9)}
.jn-heat-grid .c.up{background:rgba(119,203,128,var(--a))}
.jn-heat-grid .c.down{background:rgba(208,96,95,var(--a))}
.jn-heat-grid .c.flat{background:rgba(213,161,80,.22)}
html[data-theme="light"] .jn-heat-grid .c{color:#111}
.jn-heat-grid .tot{text-align:right;font-size:10px}
.jn-heat-grid .tot.up{color:var(--green)}.jn-heat-grid .tot.down{color:var(--red)}
.jn-dashboard-side > .jn-dash-panel:nth-child(3){grid-column:1/-1}
.jn-dashboard-grid > .jn-dash-panel:nth-child(2){display:flex;flex-direction:column}
.jn-dashboard-grid > .jn-dash-panel:nth-child(2) .jn-dash-daily{flex:1}
@media(min-width:1024px){
  .jn-rail .ri .v{white-space:nowrap;font-size:clamp(16px,1.3vw,24px)}
  .jn-dashboard-grid > .jn-dash-panel:nth-child(2) .jn-dash-chart{height:100%;max-height:340px}
}
.jn-heat-grid .c{font-size:10px;height:32px}
@media(max-width:700px){
  .jn-mc-empty{grid-template-columns:1fr}
  .jn-mc-legend em{margin-left:0}
  .jn-heat-grid .c{font-size:0}
}

/* -- Mission Control: retire wine/purple accents (dark); light keeps its own -- */
:root{--ai-rgb:140,95,135;--wine-rgb:143,33,59;--accent-rgb:197,155,81}
:root,html[data-theme="dark"]{
  --ai:#c9d1d9;--ai-text:#e6e9ec;--ai2:rgba(232,236,239,.06);--wine-text:#d0605f;
  --ai-rgb:232,236,239;--wine-rgb:208,96,95;--accent-rgb:213,161,80;
}
@media(prefers-color-scheme:light){:root:not([data-theme]){--ai-rgb:140,95,135;--wine-rgb:143,33,59;--accent-rgb:197,155,81}}
html[data-theme="light"]{--ai-rgb:140,95,135;--wine-rgb:143,33,59;--accent-rgb:197,155,81}
html:not([data-theme="light"]) .mk-news{border-top:1px solid var(--line)}
html:not([data-theme="light"]) .mk-breaking-wire{background:rgba(208,96,95,.08);color:var(--text);border:1px solid rgba(208,96,95,.35);border-radius:2px}
html:not([data-theme="light"]) .mk-breaking-wire>span{background:transparent;color:var(--red);border-right:1px solid rgba(208,96,95,.35);font-size:10px;letter-spacing:.16em}
html:not([data-theme="light"]) .mk-breaking-wire>span::before{content:'';width:6px;height:6px;border-radius:50%;background:var(--red);box-shadow:var(--mc-glow-red);margin-right:8px}
html:not([data-theme="light"]) .mk-news-lead h3 a:hover{text-decoration-color:var(--gold)}
html:not([data-theme="light"]) .mk-driver-box{background:var(--panel2);border-color:var(--line2)}

/* -- Mission Control: self-hosted fonts (served by NOVA under /static) -- */
@font-face{font-family:'Inter';src:url('/static/fonts/InterVariable.woff2') format('woff2');font-weight:100 900;font-style:normal;font-display:swap}
@font-face{font-family:'JetBrains Mono';src:url('/static/fonts/JetBrainsMono-Light.woff2') format('woff2');font-weight:300;font-style:normal;font-display:swap}
@font-face{font-family:'JetBrains Mono';src:url('/static/fonts/JetBrainsMono-Regular.woff2') format('woff2');font-weight:400;font-style:normal;font-display:swap}
@font-face{font-family:'JetBrains Mono';src:url('/static/fonts/JetBrainsMono-Medium.woff2') format('woff2');font-weight:500;font-style:normal;font-display:swap}
@font-face{font-family:'JetBrains Mono';src:url('/static/fonts/JetBrainsMono-Bold.woff2') format('woff2');font-weight:700;font-style:normal;font-display:swap}

/* -- Mission Control: NOVA core (Overview hero) -- */
.mc-core{position:relative;margin:14px 0;padding:12px 14px 14px;background:var(--panel);border:1px solid var(--line);border-radius:2px;overflow:hidden}
html:not([data-theme="light"]) .mc-core{background:radial-gradient(ellipse 46% 60% at 50% 52%,rgba(78,122,146,.10),transparent 70%),var(--panel)}
.mc-core-head{position:relative;z-index:2;display:flex;align-items:baseline;gap:14px;flex-wrap:wrap}
.mc-core-head h2{margin:0;font-family:var(--font-mono);font-size:10px;font-weight:500;letter-spacing:.14em;text-transform:uppercase;color:var(--text);display:flex;align-items:center;gap:8px}
.mc-core-head h2::before{content:'';width:4px;height:4px;background:currentColor}
.mc-core-sub{font-family:var(--font-mono);font-size:10px;color:var(--muted2)}
.mc-core-cols{position:relative;z-index:2;display:grid;grid-template-columns:minmax(200px,250px) minmax(0,1fr) minmax(200px,250px);gap:24px;height:430px;margin-top:6px}
.mc-core-side{display:flex;flex-direction:column;justify-content:space-around;gap:8px;min-width:0}
.mc-node{position:relative;padding:8px 10px 9px;border:1px solid var(--line2);border-radius:2px;background:var(--panel);min-width:0}
html:not([data-theme="light"]) .mc-node{background:rgba(11,16,24,.86)}
.mc-node-l{display:flex;align-items:center;gap:7px;font-family:var(--font-mono);font-size:9px;letter-spacing:.12em;text-transform:uppercase;color:var(--muted)}
.mc-node-l .d{width:5px;height:5px;border-radius:50%;background:var(--muted2);flex-shrink:0}
.mc-node-l em{margin-left:auto;font-style:normal;letter-spacing:.02em;text-transform:none;color:var(--muted2)}
.mc-node-v{margin-top:4px;font-family:var(--font-mono);font-size:17px;font-weight:300;letter-spacing:-.01em;color:var(--mc-white);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.mc-node-s{margin-top:2px;font-size:11px;color:var(--muted2);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.mc-node.live .d{background:var(--green);box-shadow:var(--mc-glow-green)}
.mc-node.stale .d{background:var(--gold)}
.mc-node.live{border-color:rgba(213,161,80,.22)}
.mc-node.empty .mc-node-v,.mc-node.old .mc-node-v,.mc-node.nofresh .mc-node-v{color:var(--muted)}
.mc-node.empty{border-style:dashed}
.mc-core-globe{position:relative;min-width:0;min-height:0}
.mc-core-globe canvas{position:absolute;inset:0;width:100%;height:100%;display:block}
.mc-core-globe.no-3d::before{content:'';position:absolute;left:50%;top:46%;width:56%;aspect-ratio:1;transform:translate(-50%,-50%);border-radius:50%;border:1px dashed var(--line2)}
.mc-core-state{position:absolute;left:0;right:0;bottom:4px;text-align:center;pointer-events:none}
.mc-core-state b{display:block;font-family:var(--font-mono);font-size:20px;font-weight:300;letter-spacing:-.01em;color:var(--mc-white)}
.mc-core-state span{display:block;margin-top:2px;font-family:var(--font-mono);font-size:10px;color:var(--muted2)}
.mc-core-flows{position:absolute;inset:0;width:100%;height:100%;z-index:1;pointer-events:none}
.mc-flow{fill:none;stroke-width:1}
.mc-flow.live{stroke:rgba(213,161,80,.30)}
.mc-flow.stale{stroke:rgba(213,161,80,.28)}
.mc-flow.old,.mc-flow.nofresh,.mc-flow.empty{stroke:var(--line2);stroke-dasharray:3 4}
.mc-spark.live{fill:#f1ece2}
.mc-spark.stale{fill:#d5a150}
html:not([data-theme="light"]) .mc-spark.live{filter:drop-shadow(0 0 4px rgba(241,236,226,.9))}
@media(max-width:1100px){
  .mc-core-cols{grid-template-columns:1fr;height:auto}
  .mc-core-globe{height:300px;order:-1}
  .mc-core-side{display:grid;grid-template-columns:repeat(2,minmax(0,1fr))}
  .mc-core-flows{display:none}
}
@media(max-width:600px){.mc-core-side{grid-template-columns:1fr}}
@media(prefers-reduced-motion:reduce){.mc-spark{display:none}}
/* -- NOVA core stream: real data packets in, conclusions out -- */
.mc-stream{position:absolute;inset:0;z-index:3;pointer-events:none;overflow:hidden}
.mc-tok{position:absolute;left:0;top:0;display:flex;align-items:center;gap:6px;padding:3px 8px 3px 6px;font-family:var(--font-mono);font-size:10px;letter-spacing:.01em;white-space:nowrap;color:var(--mc-white);background:rgba(8,12,18,.84);border:1px solid rgba(213,161,80,.26);border-radius:2px;will-change:transform,opacity;opacity:0}
.mc-tok i{width:5px;height:5px;border-radius:50%;background:var(--mc-white);box-shadow:0 0 6px rgba(241,236,226,.9);flex-shrink:0}
.mc-tok b{font-weight:500;font-size:8.5px;letter-spacing:.14em;color:var(--muted)}
.mc-tok.fr{border-color:rgba(213,161,80,.75);box-shadow:0 0 16px rgba(213,161,80,.22)}
.mc-tok.fr b{color:var(--green)}
.mc-tok.out{color:#f3d9a6;border-color:rgba(213,161,80,.45)}
.mc-tok.out i{background:var(--gold);box-shadow:0 0 7px rgba(213,161,80,.95)}
.mc-tok.out b{color:var(--gold)}
html[data-theme="light"] .mc-tok{background:rgba(255,255,255,.94);color:var(--text);border-color:var(--line2)}
html[data-theme="light"] .mc-tok i{background:var(--text);box-shadow:none}
html[data-theme="light"] .mc-tok.out{color:#8a5a14}
.mc-node.emit{animation:mcEmit .8s ease-out}
.mc-node.hit{animation:mcHit 1s ease-out}
@keyframes mcEmit{from{border-color:rgba(241,236,226,.6)}}
@keyframes mcHit{from{border-color:rgba(213,161,80,.95);box-shadow:0 0 22px rgba(213,161,80,.32)}}
.mc-core-log{position:absolute;left:8%;right:8%;top:2px;z-index:2;text-align:center;font-family:var(--font-mono);font-size:10px;line-height:1.6;color:var(--muted2);pointer-events:none}
.mc-core-log .h{font-size:9px;letter-spacing:.14em;color:var(--muted);margin-bottom:1px}
.mc-core-log .h b{font-weight:500;color:var(--mc-white)}
.mc-core-log .r{white-space:nowrap;overflow:hidden;text-overflow:ellipsis;opacity:.45}
.mc-core-log .r:last-child{opacity:1;color:var(--text)}
.mc-core-log .r.nw{animation:mcLogIn .45s ease-out}
.mc-core-log em{font-style:normal;font-size:9px;letter-spacing:.12em;color:var(--muted);margin-right:8px}
.mc-core-log .r.o em{color:var(--gold)}
.mc-core-log .r.fr em{color:var(--green)}
@keyframes mcLogIn{from{opacity:0;transform:translateY(5px)}}
@media(max-width:1100px){.mc-stream{display:none}}
@media(prefers-reduced-motion:reduce){.mc-stream{display:none}.mc-node.emit,.mc-node.hit,.mc-core-log .r.nw{animation:none}}

/* -- NOVA Intelligence: NOVA's mind hero (approved mockup 2026-12-01) -- */
@media(min-width:768px){
  .app-shell:has(> .main-content #page-assistant.active){height:auto;min-height:100vh;overflow:visible}
  .app-shell:has(> .main-content #page-assistant.active) .main-content{display:block;overflow:visible}
  .app-shell:has(> .main-content #page-assistant.active) > .main-content > .wrap{display:block;overflow:visible}
  #page-assistant.active{display:block}
}
#page-assistant .ni-grid.ni-mc{display:grid;grid-template-columns:minmax(0,1fr) 430px;gap:10px;height:560px;min-height:0;flex:none}
#page-assistant .ni-mind{position:relative;padding:0;overflow:hidden;border:1px solid var(--line);border-radius:2px;min-height:0;background:radial-gradient(ellipse 50% 60% at 50% 40%,rgba(78,122,146,.11),transparent 70%),#070b11}
html[data-theme="light"] #page-assistant .ni-mind{background:radial-gradient(ellipse 50% 60% at 50% 40%,rgba(78,122,146,.10),transparent 70%),var(--panel)}
#page-assistant .ni-mind-head{position:absolute;left:12px;right:12px;top:10px;z-index:2;margin:0;justify-content:flex-start;pointer-events:none}
#page-assistant .ni-mind-head .ni-sub{font-size:10px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
#page-assistant .ni-mind-canvas{position:absolute;inset:0;width:100%;height:100%;display:block}
#page-assistant .ni-core{position:absolute;left:50%;top:37%;transform:translate(-50%,-50%);z-index:2;text-align:center;pointer-events:none}
#page-assistant .ni-core .s{font-family:var(--font-mono);font-size:9px;letter-spacing:.18em;color:var(--muted)}
#page-assistant .ni-core .t{margin-top:2px;font-family:var(--font-mono);font-size:26px;font-weight:300;letter-spacing:.04em;text-transform:uppercase;color:var(--mc-white);text-shadow:0 0 18px rgba(213,161,80,.35)}
html[data-theme="light"] #page-assistant .ni-core .t{color:var(--text);text-shadow:none;font-weight:400}
html[data-theme="light"] #page-assistant .ni-id h1{color:var(--text)}
#page-assistant .ni-core .c{margin-top:3px;font-family:var(--font-mono);font-size:10px;color:var(--gold)}
#page-assistant .ni-case{position:absolute;bottom:34px;width:31%;z-index:2}
#page-assistant .ni-case.bull{left:16px}
#page-assistant .ni-case.bear{right:16px;text-align:right}
#page-assistant .ni-case h3{margin:0 0 8px;font-family:var(--font-mono);font-size:9.5px;font-weight:500;letter-spacing:.16em}
#page-assistant .ni-case.bull h3{color:var(--green)}
#page-assistant .ni-case.bear h3{color:var(--red)}
#page-assistant .ni-case h3 b{margin-left:8px;font-size:22px;font-weight:300;letter-spacing:0;vertical-align:-3px}
#page-assistant .ni-ev{margin-bottom:6px;padding:7px 9px;border:1px solid var(--line2);background:rgba(8,12,18,.75);font-size:11.5px;line-height:1.4;color:var(--text)}
html[data-theme="light"] #page-assistant .ni-ev{background:rgba(255,255,255,.85)}
#page-assistant .ni-case.bull .ni-ev{border-left:2px solid var(--green)}
#page-assistant .ni-case.bear .ni-ev{border-right:2px solid var(--red)}
#page-assistant .ni-ev.none{color:var(--muted2)}
#page-assistant .ni-fact{display:flex;justify-content:space-between;gap:10px;padding:3px 0;font-family:var(--font-mono);font-size:10px;color:var(--muted)}
#page-assistant .ni-case.bear .ni-fact{flex-direction:row-reverse}
#page-assistant .ni-fact b{font-weight:500;color:var(--muted2);white-space:nowrap}
#page-assistant .ni-fact b.up{color:var(--green)}
#page-assistant .ni-fact b.dn{color:var(--red)}
#page-assistant .ni-cond{position:absolute;left:50%;bottom:44px;transform:translateX(-50%);width:33%;z-index:2;text-align:center;font-size:12px;line-height:1.5;color:var(--muted)}
#page-assistant .ni-cond b{display:block;margin-bottom:3px;font-family:var(--font-mono);font-size:9px;font-weight:500;letter-spacing:.16em;color:var(--gold)}
#page-assistant .ni-mind-legend{position:absolute;left:12px;right:12px;bottom:9px;z-index:2;display:flex;gap:16px;white-space:nowrap;overflow:hidden;font-family:var(--font-mono);font-size:9.5px;color:var(--muted2);pointer-events:none}
#page-assistant .ni-mind-legend i{display:inline-block;width:6px;height:6px;border-radius:50%;margin-right:6px;vertical-align:1px;background:#5a6673}
#page-assistant .ni-mind-legend i.on{background:var(--green)}
#page-assistant .ni-mind-legend i.stale{background:var(--gold)}
#page-assistant .ni-mc>.ni-thread{min-height:0;padding:10px 12px;border:1px solid var(--line);border-radius:2px;background:var(--panel)}
#page-assistant .ni-mc .ni-log{flex:1;min-height:0;overflow-y:auto}
#page-assistant .ni-mc .ni-suggest{display:grid;grid-template-columns:1fr 1fr;gap:6px}
#page-assistant .ni-mc .ni-sg{text-align:left;padding:9px 11px;border-radius:2px;font-family:var(--font-ui);font-size:12px;color:var(--text);background:var(--bg2)}
#page-assistant .ni-mc .ni-sg:hover{border-color:rgba(213,161,80,.6)}
#page-assistant .ni-low{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:10px;margin-top:10px;overflow:visible}
#page-assistant .ni-low>.ni-panel{padding:10px 12px;border-radius:2px;min-width:0}
#page-assistant .ni-limits{margin-top:10px}
#page-assistant .ni-limits>.ni-panel{padding:10px 12px;border-radius:2px}
#page-assistant .ni-score{display:flex;align-items:baseline;gap:10px;margin-bottom:6px}
#page-assistant .ni-score b{font-family:var(--font-mono);font-size:24px;font-weight:300;color:var(--mc-white)}
#page-assistant .ni-score b.up{color:var(--green)}
#page-assistant .ni-score b.dn{color:var(--red)}
#page-assistant .ni-score span{font-family:var(--font-mono);font-size:10px;color:var(--muted)}
#page-assistant .ni-lv{display:grid;grid-template-columns:86px minmax(0,1fr) 78px;gap:10px;align-items:center;padding:3px 0;font-family:var(--font-mono);font-size:10px}
#page-assistant .ni-lv .n{color:var(--muted)}
#page-assistant .ni-lv .px{text-align:right;color:var(--text);font-variant-numeric:tabular-nums}
#page-assistant .ni-lv .tr{position:relative;height:9px}
#page-assistant .ni-lv .tr::before{content:'';position:absolute;left:0;right:0;top:4px;height:1px;background:var(--line2)}
#page-assistant .ni-lv .tr i{position:absolute;top:0;width:2px;height:9px;background:var(--gold)}
#page-assistant .ni-lv .tr b{position:absolute;top:-2px;width:2px;height:13px;background:var(--mc-white);box-shadow:0 0 8px rgba(241,236,226,.8)}
html[data-theme="light"] #page-assistant .ni-lv .tr b{background:var(--text);box-shadow:none}
#page-assistant .ni-lv.now .n,#page-assistant .ni-lv.now .px{color:var(--mc-white)}
@media(max-width:1100px){
  #page-assistant .ni-grid.ni-mc{grid-template-columns:minmax(0,1fr);height:auto}
  #page-assistant .ni-mind{height:520px}
  #page-assistant .ni-mc>.ni-thread{min-height:420px}
  #page-assistant .ni-low{grid-template-columns:minmax(0,1fr)}
}
@media(max-width:700px){
  #page-assistant .ni-mind{height:auto;min-height:640px}
  #page-assistant .ni-mind-head .ni-sub{display:none}
  #page-assistant .ni-case{position:relative;left:auto!important;right:auto!important;bottom:auto;width:auto;margin:0 12px 10px;text-align:left!important}
  #page-assistant .ni-cond{position:relative;left:auto;bottom:auto;transform:none;width:auto;margin:0 12px 34px}
  #page-assistant .ni-case.bear .ni-fact{flex-direction:row}
  #page-assistant .ni-mind-canvas{height:300px;bottom:auto}
  #page-assistant .ni-core{top:150px}
  #page-assistant .ni-mind>.ni-case.bull{margin-top:310px}
}

/* -- Settings: machine room hero -- */
#page-settings .st-room{position:relative;height:400px;margin:0 0 12px;padding:0;overflow:hidden;border:1px solid var(--line);border-radius:2px;background:radial-gradient(ellipse 50% 60% at 50% 50%,rgba(78,122,146,.10),transparent 70%),#070b11}
html[data-theme="light"] #page-settings .st-room{background:radial-gradient(ellipse 50% 60% at 50% 50%,rgba(78,122,146,.10),transparent 70%),var(--panel)}
#page-settings .st-room .st-ph{position:absolute;left:12px;right:12px;top:10px;z-index:2;margin:0;pointer-events:none}
#page-settings .st-room .st-ph{display:flex;align-items:baseline;gap:12px;justify-content:flex-start}
#page-settings .st-room .st-sub{font-family:var(--font-mono);font-size:10px;color:var(--muted2);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
#page-settings .st-room-canvas{position:absolute;inset:0;width:100%;height:100%;display:block}
#page-settings .st-room-legend{position:absolute;left:12px;right:12px;bottom:9px;z-index:2;display:flex;gap:16px;white-space:nowrap;overflow:hidden;font-family:var(--font-mono);font-size:9.5px;color:var(--muted2);pointer-events:none}
#page-settings .st-room-legend i{display:inline-block;width:6px;height:6px;border-radius:50%;margin-right:6px;vertical-align:1px;background:#5a6673}
#page-settings .st-room-legend i.on{background:var(--green)}
#page-settings .st-room-legend i.local{background:var(--gold)}
#page-settings .st-room-legend .w{margin-left:auto;color:var(--gold)}
#page-settings[data-st-state="loading"] .st-room,#page-settings[data-st-state="error"] .st-room{display:none}
@media(max-width:900px){#page-settings .st-room{height:460px}#page-settings .st-room-legend span:nth-child(4){display:none}}

/* -- phone fixes from the mobile QA pass (2026-12-01) -- */
@media(max-width:767px){
  .jn-chip{min-height:44px;padding:11px 16px}
  .jn-calendar-panel{overflow-x:auto}
  #page-settings .st-room{display:none}
  #page-news .mk-gx-meta,#page-news .mk-gx-legend span:nth-child(n+4){display:none}
  #page-assistant .ni-core .t{font-size:19px}
  #page-assistant .ni-core .c{font-size:9px;max-width:240px;margin-left:auto;margin-right:auto}
  #page-assistant .ni-mind-legend span:nth-child(4){display:none}
}

/* -- Mission Control: Overview section labels + title -- */
#page-dashboard .ov-sl .name{color:var(--text)}
.ov-page-id h1{font-weight:500;letter-spacing:-.02em}

/* ================================================================
   DECISION PIPELINE — read-only deterministic gate audit
   ================================================================ */
.tab-btn[data-page="pipeline"]{--icon:url('data:image/svg+xml,%3Csvg xmlns=%22http://www.w3.org/2000/svg%22 viewBox=%220 0 24 24%22 fill=%22none%22 stroke=%22%23000%22 stroke-width=%222%22 stroke-linecap=%22round%22 stroke-linejoin=%22round%22%3E%3Ccircle cx=%224%22 cy=%2212%22 r=%222%22/%3E%3Ccircle cx=%2212%22 cy=%2212%22 r=%222%22/%3E%3Ccircle cx=%2220%22 cy=%2212%22 r=%222%22/%3E%3Cpath d=%22M6 12h4M14 12h4%22/%3E%3C/svg%3E')}
#page-pipeline{
  --mc-bg:#080c12;--mc-panel:#0b1018;--mc-panel2:#0f151e;--mc-line:#18212b;
  --mc-line2:#222d39;--mc-text:#e6e9ec;--mc-muted:#7d8792;--mc-muted2:#4d5660;
  --mc-green:#77cb80;--mc-amber:#d5a150;--mc-red:#d0605f;--mc-white:#f1ece2;
  --mc-mono:'JetBrains Mono','Space Mono',ui-monospace,SFMono-Regular,Consolas,monospace;
  --mc-ui:Inter,system-ui,-apple-system,'Segoe UI',sans-serif;
  min-height:calc(100vh - 24px);padding:0 2px 12px;background:var(--mc-bg);color:var(--mc-text);
  font-family:var(--mc-ui);font-variant-numeric:tabular-nums;
}
html[data-theme="light"] #page-pipeline{
  --mc-bg:var(--bg);--mc-panel:var(--panel);--mc-panel2:var(--panel2);--mc-line:var(--line);
  --mc-line2:var(--line2);--mc-text:var(--text);--mc-muted:var(--muted);--mc-muted2:var(--muted2);
  --mc-green:var(--green);--mc-amber:var(--gold);--mc-red:var(--red);--mc-white:var(--text);
}
#page-pipeline .pl-stack{display:flex;flex-direction:column;gap:10px}
#page-pipeline .pl-identity{
  display:flex;justify-content:space-between;align-items:flex-end;gap:20px;padding:6px 2px 10px;
  border-bottom:1px solid var(--mc-line);
}
#page-pipeline .pl-kicker{
  color:var(--mc-green);font:500 10px/1.2 var(--mc-mono);letter-spacing:.12em;text-transform:uppercase;
}
#page-pipeline .pl-identity h1{
  margin:4px 0 2px;color:var(--mc-white);font:300 26px/1.1 var(--mc-mono);letter-spacing:-.02em;
}
#page-pipeline .pl-identity p{max-width:72ch;color:var(--mc-muted);font-size:11px;line-height:1.5}
#page-pipeline .pl-status,#page-pipeline .pl-count{
  flex-shrink:0;padding:5px 8px;border:1px solid var(--mc-line2);border-radius:2px;background:transparent;
  color:var(--mc-muted);font:500 10px/1.2 var(--mc-mono);letter-spacing:.06em;text-transform:uppercase;
}
#page-pipeline .pl-status.ok{color:var(--mc-green);border-color:var(--mc-muted2)}
#page-pipeline .pl-status.error{color:var(--mc-red);border-color:var(--mc-red)}
#page-pipeline .pl-analytics{display:grid;grid-template-columns:minmax(280px,.9fr) minmax(420px,1.1fr);gap:10px}
#page-pipeline .pl-panel,#page-pipeline .pl-stage,#page-pipeline .pl-ledger{
  min-width:0;border:1px solid var(--mc-line);border-radius:2px;background:var(--mc-panel);box-shadow:none;
}
#page-pipeline .pl-section-head{
  display:flex;align-items:center;justify-content:space-between;gap:12px;min-height:40px;padding:8px 12px;
  border-bottom:1px solid var(--mc-line);
}
#page-pipeline .pl-section-head h2{
  margin:0;color:var(--mc-text);font:500 10px/1.4 var(--mc-mono);letter-spacing:.12em;text-transform:uppercase;
}
#page-pipeline .pl-section-head h2>span{
  display:inline-block;width:4px;height:4px;margin:0 8px 2px 0;background:var(--mc-white);vertical-align:middle;
}
#page-pipeline .pl-section-head h2 small{
  color:var(--mc-muted2);font:400 11px/1.4 var(--mc-mono);letter-spacing:0;text-transform:lowercase;
}
#page-pipeline .pl-section-head h2 small::before{content:' · '}
#page-pipeline .pl-meta{color:var(--mc-muted);font:400 11px/1.4 var(--mc-mono);text-align:right}
#page-pipeline .pl-funnel{min-height:155px;padding:12px}
#page-pipeline .pl-funnel-kpis{display:grid;grid-template-columns:repeat(3,1fr);gap:1px;margin-bottom:14px;background:var(--mc-line)}
#page-pipeline .pl-funnel-kpis>div{display:flex;flex-direction:column;gap:4px;padding:8px 10px;background:var(--mc-panel)}
#page-pipeline .pl-funnel-kpis span{color:var(--mc-muted2);font:500 9px/1.2 var(--mc-mono);letter-spacing:.14em;text-transform:uppercase}
#page-pipeline .pl-funnel-kpis strong{color:var(--mc-text);font:300 24px/1 var(--mc-mono);letter-spacing:-.02em}
#page-pipeline .pl-funnel-kpis strong.accepted{color:var(--mc-green);text-shadow:0 0 8px rgba(119,203,128,.28)}
#page-pipeline .pl-funnel-track{display:flex;height:7px;overflow:hidden;background:var(--mc-line2)}
#page-pipeline .pl-funnel-track span{display:block;height:100%}
#page-pipeline .pl-funnel-track .rejected{background:var(--mc-muted)}
#page-pipeline .pl-funnel-track .accepted{background:var(--mc-green);box-shadow:0 0 8px rgba(119,203,128,.38)}
#page-pipeline .pl-funnel-legend{display:flex;justify-content:space-between;gap:12px;margin-top:7px;font:400 10px/1.3 var(--mc-mono)}
#page-pipeline .pl-funnel-legend .rejected{color:var(--mc-muted)}
#page-pipeline .pl-funnel-legend .accepted{color:var(--mc-green)}
#page-pipeline .pl-splits{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:14px;margin-top:12px;padding-top:10px;border-top:1px solid var(--mc-line)}
#page-pipeline .pl-split{display:flex;min-width:0;flex-direction:column;gap:5px}
#page-pipeline .pl-split>strong{color:var(--mc-muted2);font:500 9px/1.2 var(--mc-mono);letter-spacing:.12em;text-transform:uppercase}
#page-pipeline .pl-split-row{display:grid;grid-template-columns:minmax(26px,auto) minmax(24px,1fr) auto;gap:6px;align-items:center;min-width:0}
#page-pipeline .pl-split-label{max-width:54px;overflow:hidden;color:var(--mc-text);font:500 10px/1.2 var(--mc-mono);text-overflow:ellipsis;white-space:nowrap}
#page-pipeline .pl-split-track{display:flex;height:5px;overflow:hidden;background:var(--mc-line2)}
#page-pipeline .pl-split-track i{display:block;height:100%}
#page-pipeline .pl-split-track .accepted{background:var(--mc-green);box-shadow:0 0 6px rgba(119,203,128,.38)}
#page-pipeline .pl-split-track .rejected{background:var(--mc-muted)}
#page-pipeline .pl-split-count{color:var(--mc-muted);font:400 9px/1.2 var(--mc-mono);white-space:nowrap}
#page-pipeline .pl-split-count b{color:var(--mc-green);font-weight:500}
#page-pipeline .pl-reasons{min-height:155px;padding:8px 12px}
#page-pipeline .pl-reason-row{display:grid;grid-template-columns:minmax(120px,.9fr) minmax(110px,1.1fr) 32px 34px;gap:10px;align-items:center;padding:5px 0}
#page-pipeline .pl-reason-copy{display:flex;min-width:0;flex-direction:column;gap:1px}
#page-pipeline .pl-reason-copy strong{overflow:hidden;color:var(--mc-text);font:500 11px/1.25 var(--mc-mono);text-overflow:ellipsis;white-space:nowrap}
#page-pipeline .pl-reason-copy span{overflow:hidden;color:var(--mc-muted2);font-size:11px;line-height:1.25;text-overflow:ellipsis;white-space:nowrap}
#page-pipeline .pl-reason-track{height:5px;background:var(--mc-line2)}
#page-pipeline .pl-reason-track span{display:block;height:100%;background:var(--mc-muted)}
#page-pipeline .pl-reason-row.top .pl-reason-track span{background:var(--mc-amber)}
#page-pipeline .pl-reason-count,#page-pipeline .pl-reason-pct{font:400 11px/1 var(--mc-mono);text-align:right}
#page-pipeline .pl-reason-count{color:var(--mc-text)}
#page-pipeline .pl-reason-pct{color:var(--mc-muted2)}
#page-pipeline .pl-strip-frame{position:relative;min-width:0;overflow:hidden}
#page-pipeline .pl-strip{
  display:flex;align-items:stretch;gap:6px;min-height:112px;padding:12px;overflow-x:auto;
  overscroll-behavior-inline:contain;scrollbar-color:var(--mc-line2) transparent;
}
#page-pipeline .pl-node{
  position:relative;display:flex;flex:0 0 96px;min-width:96px;flex-direction:column;gap:6px;min-height:88px;padding:8px;
  border:1px solid var(--mc-line2);border-radius:2px;background:var(--mc-panel2);box-shadow:none;
}
#page-pipeline .pl-node+.pl-node::before{content:'';position:absolute;left:-7px;top:50%;width:6px;height:1px;background:var(--mc-line2)}
#page-pipeline .pl-node.signal{flex-basis:104px;min-width:104px}
#page-pipeline .pl-node.final{flex-basis:112px;min-width:112px}
#page-pipeline .pl-node.pass,#page-pipeline .pl-node.accepted{border-color:color-mix(in srgb,#77cb80 45%,transparent);box-shadow:none}
#page-pipeline .pl-node.fail{z-index:1;border-color:var(--mc-red);box-shadow:0 0 12px rgba(208,96,95,.38)}
#page-pipeline .pl-node.rejected{border-color:var(--mc-red);box-shadow:0 0 6px rgba(208,96,95,.12)}
#page-pipeline .pl-node.skip{border-color:var(--mc-line);opacity:.56;box-shadow:none}
#page-pipeline .pl-node-meta{display:flex;min-width:0;align-items:center;justify-content:space-between;gap:4px}
#page-pipeline .pl-node-layer{color:var(--mc-muted2);font:500 9px/1.2 var(--mc-mono);letter-spacing:.12em;text-transform:uppercase}
#page-pipeline .pl-node-title{overflow:hidden;color:var(--mc-text);font:500 10px/1.3 var(--mc-mono);text-overflow:ellipsis;white-space:nowrap}
#page-pipeline .pl-node-result{flex-shrink:0;padding:1px 3px;border:1px solid currentColor;border-radius:2px;font:500 8px/1.2 var(--mc-mono);letter-spacing:.04em}
#page-pipeline .pass .pl-node-result,#page-pipeline .accepted .pl-node-result{color:var(--mc-green);text-shadow:0 0 7px rgba(119,203,128,.42)}
#page-pipeline .fail .pl-node-result,#page-pipeline .rejected .pl-node-result{color:var(--mc-red);text-shadow:0 0 7px rgba(208,96,95,.32)}
#page-pipeline .skip .pl-node-result,#page-pipeline .signal .pl-node-result{color:var(--mc-muted)}
#page-pipeline .pl-node-reason{margin-top:auto;overflow:hidden;color:var(--mc-muted);font-size:10px;line-height:1.3;text-overflow:ellipsis;white-space:nowrap}
#page-pipeline .pl-rejection{margin:0 12px 12px;padding:7px 9px;border-left:2px solid var(--mc-red);background:var(--mc-panel2);color:var(--mc-red);font-size:11px;line-height:1.45}
#page-pipeline .pl-rejection[hidden]{display:none}
#page-pipeline .pl-list{max-height:390px;overflow-y:auto;scrollbar-color:var(--mc-line2) transparent}
#page-pipeline .pl-entry{
  width:100%;display:grid;grid-template-columns:76px 54px 66px 42px minmax(92px,1fr) minmax(160px,.9fr);
  gap:10px;align-items:center;min-height:43px;padding:7px 12px;border:0;border-bottom:1px solid var(--mc-line);
  border-radius:0;background:transparent;color:var(--mc-text);text-align:left;cursor:pointer;
}
#page-pipeline .pl-entry:last-child{border-bottom:0}
#page-pipeline .pl-entry:hover{background:var(--mc-panel2)}
#page-pipeline .pl-entry[aria-pressed="true"]{background:var(--mc-panel2);box-shadow:inset 2px 0 var(--mc-green)}
#page-pipeline .pl-entry:focus-visible{outline:1px solid var(--mc-amber);outline-offset:-2px}
#page-pipeline .pl-entry-time,#page-pipeline .pl-entry-symbol,#page-pipeline .pl-entry-direction,#page-pipeline .pl-entry-grade{font:400 11px/1.2 var(--mc-mono)}
#page-pipeline .pl-entry-time{color:var(--mc-muted2)}
#page-pipeline .pl-entry-symbol{color:var(--mc-text);font-weight:500}
#page-pipeline .pl-entry-direction{color:var(--mc-muted)}
#page-pipeline .pl-entry-direction.long{color:var(--mc-green)}
#page-pipeline .pl-entry-direction.short{color:var(--mc-red)}
#page-pipeline .pl-entry-grade{justify-self:start;min-width:23px;padding:2px 4px;border:1px solid var(--mc-line2);border-radius:2px;color:var(--mc-muted);text-align:center}
#page-pipeline .pl-gate-chips{display:flex;min-width:0;flex-wrap:wrap;gap:3px}
#page-pipeline .pl-gate-chips i{display:block;width:7px;height:7px;background:var(--mc-line2)}
#page-pipeline .pl-gate-chips i.pass{background:var(--mc-green);box-shadow:0 0 6px var(--mc-green)}
#page-pipeline .pl-gate-chips i.fail{background:var(--mc-red);box-shadow:0 0 6px var(--mc-red)}
#page-pipeline .pl-gate-chips i.skip{background:var(--mc-line2);box-shadow:none}
#page-pipeline .pl-gate-none{color:var(--mc-muted2);font:400 10px/1.2 var(--mc-mono)}
#page-pipeline .pl-entry-decision{display:flex;min-width:0;justify-self:end;flex-direction:column;align-items:flex-end;gap:2px;font-family:var(--mc-mono)}
#page-pipeline .pl-entry-decision strong{font-size:10px;line-height:1.1;letter-spacing:.08em}
#page-pipeline .pl-entry-decision small{max-width:100%;overflow:hidden;color:var(--mc-muted2);font-size:9px;line-height:1.1;text-overflow:ellipsis;white-space:nowrap}
#page-pipeline .pl-entry-decision.accepted strong{color:var(--mc-green);text-shadow:0 0 7px rgba(119,203,128,.42)}
#page-pipeline .pl-entry-decision.rejected strong{color:var(--mc-red)}
#page-pipeline .pl-empty,#page-pipeline .pl-loading{display:flex;align-items:center;justify-content:center;width:100%;min-height:104px;flex-direction:column;gap:5px;padding:18px;text-align:center}
#page-pipeline .pl-empty strong{color:var(--mc-text);font:500 11px/1.4 var(--mc-mono)}
#page-pipeline .pl-empty span,#page-pipeline .pl-loading{color:var(--mc-muted);font-size:11px;line-height:1.45}
#page-pipeline .pl-loading.error{color:var(--mc-red)}
.wrap:has(> #page-pipeline.active) > .content-header,
.wrap:has(> #page-pipeline.active) > .live-strip-row,
.wrap:has(> #page-pipeline.active) > .footer{display:none}
.wrap:has(> #page-pipeline.active){padding-top:12px;padding-bottom:12px}
@media(min-width:1200px){
  #page-pipeline .pl-node,#page-pipeline .pl-node.signal,#page-pipeline .pl-node.final{flex:1 1 0;min-width:0}
}
@media(max-width:1199px){
  #page-pipeline .pl-strip-frame::after{
    content:'';position:absolute;z-index:2;top:0;right:0;bottom:0;width:28px;pointer-events:none;
    background:linear-gradient(90deg,transparent,var(--mc-panel));
  }
}
@media(max-width:767px){
  #page-pipeline{padding-inline:0}
  #page-pipeline .pl-identity{align-items:flex-start;flex-direction:column;gap:8px}
  #page-pipeline .pl-identity h1{font-size:23px}
  #page-pipeline .pl-status{align-self:flex-start}
  #page-pipeline .pl-analytics{grid-template-columns:1fr}
  #page-pipeline .pl-section-head{align-items:flex-start;flex-direction:column;gap:5px}
  #page-pipeline .pl-meta{text-align:left}
  #page-pipeline .pl-reason-row{grid-template-columns:minmax(112px,1fr) minmax(90px,1fr) 26px 32px;gap:7px}
  #page-pipeline .pl-splits{grid-template-columns:1fr}
  #page-pipeline .pl-strip{padding:10px}
  #page-pipeline .pl-entry{grid-template-columns:68px 46px 58px 34px 1fr;gap:7px;padding:8px 10px}
  #page-pipeline .pl-gate-chips{grid-column:2/5}
  #page-pipeline .pl-entry-decision{grid-column:5;grid-row:1/3;align-self:center}
  .sidebar .nav{gap:2px}
}

/* -- Mission Control: Journal one-screen layout (matches approved mockup) -- */
.jn-page-id h1{font-size:24px}
.jn-page-id{margin-bottom:6px}
.jn-dashboard-toolbar{margin:10px 0}
@media(min-width:1024px){.jn-rail{grid-template-columns:repeat(7,minmax(0,1fr))}}
.jn-rail .ri.dd .l::before{background:var(--red)}
.jn-mcs{display:grid;grid-template-columns:repeat(12,minmax(0,1fr));gap:10px;margin-top:10px}
.jn-mcs > .jn-dash-panel{min-width:0}
.jn-mcs > .jn-mc-panel{grid-column:1/9}
.jn-mcs > .jn-dec-panel{grid-column:9/13}
.jn-mcs > .jn-equity-panel{grid-column:1/6}
.jn-mcs > [aria-labelledby="jnHeatTitle"]{grid-column:6/9}
.jn-mcs > .jn-recent-panel{grid-column:9/13}
.jn-mcs .jn-equity{min-height:0;margin-top:4px}
.jn-mcs .jn-equity svg{height:172px}
.jn-mcs .jn-underwater svg{height:34px}
.jn-more{margin-top:10px}
.jn-heat{container-type:inline-size}
@container (max-width:640px){.jn-heat-grid .c{font-size:0}.jn-heat-grid{grid-template-columns:30px repeat(12,minmax(0,1fr)) 50px}}

.jn-dec-kpis{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:8px;margin-top:8px}
.jn-dec-k span{display:block;font-family:var(--font-mono);font-size:9px;letter-spacing:.14em;text-transform:uppercase;color:var(--muted)}
.jn-dec-k b{display:block;margin-top:3px;font-family:var(--font-mono);font-size:22px;font-weight:300;color:var(--mc-white)}
.jn-dec-k b.up{color:var(--green)}
.jn-dec > .jn-dec-k{margin-top:8px}
.jn-dec-track{display:flex;height:7px;margin-top:10px;background:var(--line2)}
.jn-dec-track i{display:block;height:100%}
.jn-dec-track i.rej{background:#5b636c}
.jn-dec-track i.acc{background:var(--green);box-shadow:var(--mc-glow-green)}
.jn-dec-track.empty{background:repeating-linear-gradient(90deg,var(--line2) 0 6px,transparent 6px 10px)}
.jn-dec-sub{display:flex;justify-content:space-between;gap:8px;margin-top:5px;font-family:var(--font-mono);font-size:10px;color:var(--muted2)}
.jn-dec-sub .up{color:var(--green)}
.jn-dec-why{margin-top:12px;padding-top:8px;border-top:1px solid var(--line)}
.jn-dec-wh{display:flex;align-items:center;gap:8px;margin-bottom:4px;font-family:var(--font-mono);font-size:9.5px;letter-spacing:.14em;text-transform:uppercase;color:var(--text)}
.jn-dec-wh::before{content:'';width:4px;height:4px;background:currentColor}
.jn-dec-r{display:grid;grid-template-columns:minmax(0,1.15fr) minmax(0,1fr) 28px 32px;gap:8px;align-items:center;padding:4px 0}
.jn-dec-r .n b{display:block;font-family:var(--font-mono);font-size:10.5px;font-weight:500;color:var(--text);overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.jn-dec-r .n span{display:block;font-size:10px;color:var(--muted2);overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.jn-dec-r .tb{height:5px;background:var(--line2)}
.jn-dec-r .tb i{display:block;height:100%;background:#8b939c}
.jn-dec-r.top .tb i{background:var(--gold)}
.jn-dec-r em{font-style:normal;text-align:right;font-family:var(--font-mono);font-size:10px;color:var(--text)}
.jn-dec-r em.p{color:var(--muted2)}
.jn-dec-empty{margin-top:10px;font-size:12px;line-height:1.55;color:var(--muted);max-width:60ch}

.jn-recent{margin-top:4px}
.jn-rd{display:grid;grid-template-columns:36px 26px 40px 18px auto minmax(0,1fr);gap:8px;align-items:center;padding:6px 0;border-top:1px solid var(--line);font-family:var(--font-mono);font-size:10px;color:var(--muted)}
.jn-rd:first-child{border-top:0}
.jn-rd .sym{color:var(--mc-white)}
.jn-rd .dir.up{color:var(--green)}.jn-rd .dir.down{color:var(--red)}
.jn-rd .gr{border:1px solid var(--line2);text-align:center;font-size:9px;color:var(--text)}
.jn-rd .pl-gate-chips{display:flex;gap:2px}
.jn-rd .pl-gate-chips i{display:block;width:7px;height:7px;background:var(--line2)}
.jn-rd .pl-gate-chips i.pass{background:var(--green);box-shadow:0 0 5px rgba(119,203,128,.6)}
.jn-rd .pl-gate-chips i.fail{background:var(--red);box-shadow:0 0 5px rgba(208,96,95,.6)}
.jn-rd .res{justify-self:end;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;max-width:100%;font-size:9px;letter-spacing:.08em}
.jn-rd .res.acc{color:var(--green)}
html:not([data-theme="light"]) .jn-rd .res.acc{text-shadow:0 0 8px rgba(119,203,128,.5)}
.jn-rd .res i{font-style:normal;margin-left:6px;letter-spacing:0;color:var(--muted2)}
@media(max-width:1100px){
  .jn-mcs > .jn-dash-panel{grid-column:1/-1 !important}
}
.jn-rail .ri .v{overflow:hidden;text-overflow:ellipsis}
.jn-mcs .jn-mc-panel{display:flex;flex-direction:column}
.jn-mcs .jn-mc{flex:1;display:flex;flex-direction:column;justify-content:center}

/* -- Mission Control: Journal lower grid (no dead space) -- */
.jn-dashboard-grid.jn-more{display:grid;grid-template-columns:repeat(12,minmax(0,1fr));gap:10px;align-items:stretch;margin-top:10px}
.jn-more .jn-dashboard-side{display:contents}
.jn-more > [aria-labelledby="jnDashDailyTitle"]{grid-column:1/9;grid-row:1;display:flex;flex-direction:column}
.jn-more [aria-labelledby="jnWeeklyTitle"]{grid-column:9/13;grid-row:1}
.jn-more > .jn-calendar-panel.jn-dash-panel{grid-column:1/9;grid-row:2}
.jn-more [aria-labelledby="jnModelsTitle"]{grid-column:9/13;grid-row:2}
.jn-more .jn-dash-daily{flex:1;min-height:0}
.jn-more .jn-dash-chart{height:auto;max-height:300px}
.jn-more .jn-calendar-summary{margin:0 -14px}
.jn-more .jn-calendar{margin:0 -14px -14px;grid-auto-rows:minmax(54px,1fr)}
.jn-more .jn-cal-day{min-height:54px;padding:7px 8px}
.jn-more .jn-cal-day b{margin-top:5px}
.jn-more .jn-week-row,.jn-more .jn-model-row{padding:8px 0}
.jn-splits{display:grid;grid-template-columns:1fr 1fr;gap:12px;margin-top:10px;padding-top:8px;border-top:1px solid var(--line)}
.jn-split-h{font-family:var(--font-mono);font-size:9.5px;letter-spacing:.14em;text-transform:uppercase;color:var(--text);margin-bottom:4px}
.jn-split-r{padding:5px 0}
.jn-split-r span{font-size:11px;color:var(--muted2)}
.jn-split-r b{display:block;font-family:var(--font-mono);font-size:12px;font-weight:400;margin-top:2px}
@media(max-width:1100px){
  .jn-more > .jn-dash-panel,.jn-more .jn-dash-panel{grid-column:1/-1 !important;grid-row:auto !important}
}

/* -- Journal heatmap: stats under the grid so a short history still fills the panel -- */
.jn-heat-grid.tall .c{height:46px}
.jn-heat-stats{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));margin-top:12px;border-top:1px solid var(--line)}
.jn-heat-s{padding:10px 8px 2px;border-left:1px solid var(--line)}
.jn-heat-s:first-child{border-left:0;padding-left:0}
.jn-heat-s span{display:flex;align-items:center;gap:6px;font-family:var(--font-mono);font-size:9px;letter-spacing:.14em;text-transform:uppercase;color:var(--muted)}
.jn-heat-s span i{width:5px;height:5px;background:var(--gold)}
.jn-heat-s span i.up{background:var(--green)}.jn-heat-s span i.down{background:var(--red)}
.jn-heat-s b{display:block;margin-top:4px;font-family:var(--font-mono);font-size:16px;font-weight:300;color:var(--mc-white);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.jn-heat-s b.up{color:var(--green)}.jn-heat-s b.down{color:var(--red)}
.jn-heat-s em{display:block;margin-top:2px;font-style:normal;font-size:10.5px;color:var(--muted2);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}

/* -- Mission Control: Market News -- */
.mk-title{font-size:24px}
.mk-ph h2,.mk-tl-head h2{font-family:var(--font-mono);font-size:10px;font-weight:500;letter-spacing:.14em;text-transform:uppercase;color:var(--text);display:flex;align-items:center;gap:8px;margin:0}
.mk-ph h2::before,.mk-tl-head h2::before{content:'';width:4px;height:4px;background:currentColor;flex-shrink:0}
.mk-live-kicker{font-size:9.5px;letter-spacing:.14em}
.mk-cv{font-family:var(--font-mono);font-weight:300;font-size:18px;letter-spacing:0}
.mk-badge{font-family:var(--font-mono);border-radius:2px;letter-spacing:.1em}
html:not([data-theme="light"]) .mk-badge.low{color:var(--green);background:rgba(119,203,128,.10);box-shadow:inset 0 0 0 1px rgba(119,203,128,.32)}
html:not([data-theme="light"]) .mk-badge.medium{color:var(--gold);background:rgba(213,161,80,.10);box-shadow:inset 0 0 0 1px rgba(213,161,80,.32)}
html:not([data-theme="light"]) .mk-badge.high{color:var(--red);background:rgba(208,96,95,.10);box-shadow:inset 0 0 0 1px rgba(208,96,95,.34)}
.mk-driver-move{font-family:var(--font-mono);font-weight:300;font-size:22px;letter-spacing:-.01em}
.mk-calendar-table .mk-calendar-day th{background:var(--panel2);color:var(--gold);border-top:1px solid var(--line);font-size:9.5px;letter-spacing:.14em}
.mk-calendar-table .mk-cal-title{font-weight:500;font-size:12px}
.mk-calendar-table td{font-size:11.5px}
.mk-cal-impact i{border-radius:1px}

.mk-tl{margin:0 0 12px;padding:12px 14px 10px;background:var(--panel);border:1px solid var(--line);border-radius:2px}
.mk-tl-head{display:flex;align-items:baseline;justify-content:space-between;gap:12px;margin-bottom:10px}
.mk-tl-meta{font-family:var(--font-mono);font-size:10px;color:var(--muted2)}
.mk-tl-body{display:grid;grid-template-columns:minmax(0,1fr) 340px;gap:20px;align-items:stretch}
.mk-tl-strip{position:relative;display:grid;grid-template-columns:repeat(5,minmax(0,1fr));min-height:104px;border:1px solid var(--line2);border-radius:2px;background:var(--bg2)}
.mk-tl-day{border-left:1px solid var(--line2);padding:6px 8px}
.mk-tl-day:first-child{border-left:0}
.mk-tl-day span{font-family:var(--font-mono);font-size:9.5px;letter-spacing:.12em;text-transform:uppercase;color:var(--muted2)}
.mk-tl-day.today{background:rgba(213,161,80,.05)}
.mk-tl-day.today span{color:var(--gold)}
.mk-tl-lane{position:absolute;left:0;right:0;top:26px;bottom:10px}
.mk-tl-lane u{position:absolute;top:0;bottom:0;width:1px;background:var(--mc-grid);text-decoration:none}
.mk-tl-ev{position:absolute;bottom:0;width:3px;margin-left:-1px;border-radius:1px;background:#6b7580;height:22%}
.mk-tl-ev.medium{background:var(--gold);height:48%}
.mk-tl-ev.high{background:var(--red);height:92%}
html:not([data-theme="light"]) .mk-tl-ev.high{box-shadow:var(--mc-glow-red)}
html:not([data-theme="light"]) .mk-tl-ev.medium{box-shadow:0 0 6px rgba(213,161,80,.45)}
.mk-tl-ev.allday{background:transparent;border:1px solid #6b7580}
.mk-tl-ev.past{opacity:.35;box-shadow:none}
.mk-tl-now{position:absolute;top:-22px;bottom:-6px;width:1px;background:var(--mc-white);box-shadow:0 0 8px rgba(241,236,226,.75)}
.mk-tl-now em{position:absolute;top:-2px;left:5px;font-style:normal;font-family:var(--font-mono);font-size:9px;letter-spacing:.12em;text-transform:uppercase;color:var(--mc-white)}
.mk-tl-side{display:flex;flex-direction:column;justify-content:center;min-width:0}
.mk-tl-sh{font-family:var(--font-mono);font-size:9.5px;letter-spacing:.14em;text-transform:uppercase;color:var(--muted);margin-bottom:4px}
.mk-tl-next{display:grid;grid-template-columns:66px 8px 78px minmax(0,1fr);gap:8px;align-items:center;padding:5px 0;border-top:1px solid var(--line);font-family:var(--font-mono);font-size:10.5px;color:var(--muted)}
.mk-tl-next .c{color:var(--muted2)}
.mk-tl-next.first .c{color:var(--gold)}
.mk-tl-next .i{width:6px;height:6px;background:#6b7580}
.mk-tl-next .i.medium{background:var(--gold)}.mk-tl-next .i.high{background:var(--red)}
.mk-tl-next .n{font-family:var(--font-ui);font-size:12px;color:var(--text);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.mk-tl-legend{display:flex;gap:16px;flex-wrap:wrap;margin-top:8px;font-family:var(--font-mono);font-size:9.5px;color:var(--muted2)}
.mk-tl-legend span::before{content:'';display:inline-block;width:3px;height:9px;margin-right:6px;vertical-align:-1px;background:#6b7580}
.mk-tl-legend .high::before{background:var(--red)}.mk-tl-legend .medium::before{background:var(--gold)}
.mk-tl-legend .axis{margin-left:auto}.mk-tl-legend .axis::before{display:none}
.mk-tl-empty{font-size:12.5px;color:var(--muted);padding:6px 0}
@media(max-width:1000px){.mk-tl-body{grid-template-columns:1fr}.mk-tl-legend .axis{margin-left:0}}
@media(prefers-reduced-motion:reduce){.mk-tl-now{box-shadow:none}}

/* -- Packet H: approved Market News mission-control board -- */
#page-news .mk-wrap{width:100%;max-width:none}
#page-news .mk-id{display:flex;align-items:center;justify-content:space-between;gap:16px;margin:0 0 10px}
#page-news .mk-id-left{display:flex;align-items:center;gap:11px;min-width:0}
#page-news .mk-title{font-size:24px;line-height:1;font-weight:500;white-space:nowrap}
#page-news .mk-fresh{padding:0;border:0;background:none;font-size:10px;text-transform:lowercase}
#page-news .mk-fresh.live{background:none;border:0}
#page-news .mk-clock{font-size:10px}
#page-news .mk-action{min-height:30px;padding:7px 12px;background:transparent;border-color:rgba(213,161,80,.45);color:var(--gold);text-transform:none}
#page-news .mk-summary{margin-bottom:10px}
#page-news .mk-rail{display:grid;grid-template-columns:repeat(6,minmax(0,1fr));margin-bottom:10px;border-radius:2px}
#page-news .mk-cell{padding:9px 13px 10px;min-height:76px}
#page-news .mk-ck{display:flex;align-items:center;gap:7px;margin-bottom:4px;font-size:9px;letter-spacing:.14em}
#page-news .mk-ck i{display:block;width:5px;height:5px;background:var(--gold);flex:0 0 auto}
#page-news .mk-ck i.green{background:var(--green)}
#page-news .mk-ck i.neutral{background:var(--muted2)}
#page-news .mk-cv,#page-news .mk-badge{font-family:var(--font-mono);font-size:20px;font-weight:300;line-height:1.1;letter-spacing:0;text-transform:none;padding:0;background:none;box-shadow:none}
#page-news .mk-badge.low{color:var(--green)}
#page-news .mk-badge.medium{color:var(--gold)}
#page-news .mk-badge.high{color:var(--red)}
#page-news .mk-badge.none{color:var(--mc-white)}
#page-news .mk-kpi-note{display:block;margin-top:3px;font-size:10.5px;line-height:1.15;color:var(--muted2);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}

#page-news .mk-command-grid{display:grid;grid-template-columns:repeat(12,minmax(0,1fr));grid-template-rows:328px 286px;gap:10px;min-width:0}
#page-news .mk-panel{border-radius:2px;padding:10px 12px;background:var(--panel);overflow:hidden}
#page-news .mk-ph{margin-bottom:8px}
#page-news .mk-ph h2,#page-news .mk-tl-head h2{font-size:10px;font-weight:500;letter-spacing:.14em;color:var(--mc-white)}
#page-news .mk-sub,#page-news .mk-tl-meta{font-size:10px}
#page-news .mk-field-panel{grid-column:1/8;grid-row:1;display:flex;flex-direction:column}
#page-news .mk-tl{grid-column:8/13;grid-row:1;margin:0;padding:10px 12px;display:flex;flex-direction:column}
#page-news .mk-wire-panel{grid-column:1/5;grid-row:2;display:flex;flex-direction:column}
#page-news .mk-liq-panel{grid-column:5/10;grid-row:2;display:flex;flex-direction:column}
#page-news .mk-drivers-panel{grid-column:10/13;grid-row:2;display:flex;flex-direction:column}

#page-news .mk-focus{display:flex;align-items:center;gap:10px;min-height:35px;padding:7px 9px;margin-bottom:7px;border:1px solid rgba(213,161,80,.28);background:rgba(213,161,80,.045)}
#page-news .mk-focus .label{font-family:var(--font-mono);font-size:9px;letter-spacing:.14em;color:var(--gold)}
#page-news .mk-focus b{font-size:12.5px;font-weight:500;color:var(--text);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
#page-news .mk-focus em{margin-left:auto;font-family:var(--font-mono);font-size:9.5px;font-style:normal;color:var(--muted);white-space:nowrap;overflow:hidden;text-overflow:ellipsis;max-width:46%}
#page-news .mk-field{flex:1;display:flex;flex-direction:column;justify-content:space-between;min-height:0}
#page-news .mk-field-row{display:grid;grid-template-columns:62px minmax(0,1fr) 62px 78px;gap:10px;align-items:center;font-family:var(--font-mono);font-size:10.5px;min-height:20px}
#page-news .mk-field-row .sym{color:var(--mc-white)}
#page-news .mk-field-row.watch .sym{color:var(--gold)}
#page-news .mk-field-track{position:relative;height:12px}
#page-news .mk-field-track::before{content:'';position:absolute;left:50%;top:-3px;bottom:-3px;width:1px;background:var(--line2)}
#page-news .mk-field-bar{position:absolute;top:2px;height:7px;transition:width .7s cubic-bezier(.2,.8,.2,1)}
#page-news .mk-field-bar.up{left:50%;background:var(--green);box-shadow:var(--mc-glow-green)}
#page-news .mk-field-bar.dn{right:50%;background:var(--red);box-shadow:var(--mc-glow-red)}
#page-news .mk-field-pct,#page-news .mk-field-price{text-align:right;font-variant-numeric:tabular-nums}
#page-news .mk-field-pct.up{color:var(--green)}
#page-news .mk-field-pct.dn{color:var(--red)}
#page-news .mk-field-price{color:var(--muted2)}
#page-news .mk-field-row.sign-flip{animation:mkSignFlip .85s ease-out}
@keyframes mkSignFlip{0%{background:rgba(213,161,80,.28)}100%{background:transparent}}

#page-news .mk-tl-head{margin-bottom:8px}
#page-news .mk-tl-body{display:block;flex:1}
#page-news .mk-tl-strip{min-height:138px}
#page-news .mk-tl-side{margin-top:8px;display:block}
#page-news .mk-tl-sh,#page-news .mk-tl-legend{display:none}
#page-news .mk-tl-next{grid-template-columns:64px 7px 50px minmax(0,1fr);padding:5px 0}

#page-news .mk-wire{flex:1;overflow:hidden;font-family:var(--font-mono)}
#page-news .mk-wire-row{position:relative;display:grid;grid-template-columns:46px 42px minmax(0,1fr);gap:8px;align-items:start;padding:6px 0;border-top:1px solid var(--line);font-size:10px;overflow:hidden}
#page-news .mk-wire-row:first-child{border-top:0}
#page-news .mk-wire-time{color:var(--muted2);font-variant-numeric:tabular-nums}
#page-news .mk-wire-tag{font-size:9px;letter-spacing:.1em;color:var(--muted2)}
#page-news .mk-wire-tag.liq{color:var(--gold)}
#page-news .mk-wire-tag.risk{color:var(--red)}
#page-news .mk-wire-tag.sess{color:var(--green)}
#page-news .mk-wire-tag.cal{color:#7c9bb0}
#page-news .mk-wire-text{font-family:var(--font-ui);font-size:12px;line-height:1.35;color:var(--text)}
#page-news .mk-wire-row.is-new{animation:mkWireIn .45s ease-out}
#page-news .mk-wire-row.is-new::after{content:'';position:absolute;inset:0;pointer-events:none;background:linear-gradient(90deg,transparent,rgba(213,161,80,.24),transparent);opacity:0;animation:mkWireScan .8s ease-out both}
#page-news .mk-wire-row.is-new .mk-wire-tag{animation:mkTagPulse .8s ease-out}
#page-news .mk-wire-row.is-new .mk-wire-text{animation:mkWireType .65s steps(18,end)}
@keyframes mkWireIn{from{opacity:0;transform:translateY(-10px)}to{opacity:1;transform:none}}
@keyframes mkWireScan{from{transform:translateX(-100%);opacity:1}80%{opacity:1}to{transform:translateX(100%);opacity:0}}
@keyframes mkTagPulse{50%{text-shadow:0 0 9px currentColor}}
@keyframes mkWireType{from{clip-path:inset(0 100% 0 0)}to{clip-path:inset(0)}}

#page-news .mk-liq{flex:1;display:flex;flex-direction:column;justify-content:space-between;min-height:0}
#page-news .mk-liq-row{display:grid;grid-template-columns:70px 64px 86px minmax(0,1fr) 68px;gap:9px;align-items:center;padding:6px 0;border-top:1px solid var(--line);font-family:var(--font-mono);font-size:10px}
#page-news .mk-liq-row:first-child{border-top:0}
#page-news .mk-liq-name{color:var(--mc-white)}
#page-news .mk-liq-status{font-size:9px;letter-spacing:.1em;color:var(--muted2)}
#page-news .mk-liq-row.untapped .mk-liq-status{color:var(--gold)}
#page-news .mk-liq-price,#page-news .mk-liq-distance{text-align:right;color:var(--muted);font-variant-numeric:tabular-nums}
#page-news .mk-liq-track{height:5px;background:var(--line2)}
#page-news .mk-liq-track i{display:block;height:100%;background:#5b636c}
#page-news .mk-liq-row.untapped .mk-liq-track i{background:var(--gold)}
#page-news .mk-liq-row.now{background:linear-gradient(90deg,rgba(241,236,226,.07),transparent)}
#page-news .mk-liq-row.now .mk-liq-track{height:1px;background:var(--mc-white);box-shadow:0 0 8px rgba(241,236,226,.8)}
#page-news .mk-liq-row.now .mk-liq-name,#page-news .mk-liq-row.now .mk-liq-price{color:var(--mc-white)}
#page-news .mk-liq-row.just-swept{animation:mkLevelSweep 1s ease-out}
@keyframes mkLevelSweep{0%{background:rgba(213,161,80,.34)}100%{background:transparent}}

#page-news .mk-driver{display:grid;grid-template-columns:44px minmax(0,1fr);gap:8px;padding:7px 0;border-top:1px solid var(--line)}
#page-news .mk-driver:first-child{border-top:0}
#page-news .mk-driver b{font-family:var(--font-mono);font-size:10.5px;font-weight:500;color:var(--mc-white)}
#page-news .mk-driver span{font-size:11.5px;color:var(--text)}
#page-news .mk-driver i{margin-left:6px;font-family:var(--font-mono);font-size:8.5px;font-style:normal;letter-spacing:.1em;color:var(--gold)}
#page-news .mk-driver em{display:block;margin-top:1px;font-size:10.5px;font-style:normal;line-height:1.25;color:var(--muted2)}
#page-news .mk-driver-sub{margin:7px 0 1px;padding-top:5px;border-top:1px solid var(--line);font-family:var(--font-mono);font-size:9px;letter-spacing:.14em;text-transform:uppercase;color:var(--muted)}

#page-news .mk-below{display:grid;grid-template-columns:minmax(0,1.35fr) minmax(300px,.65fr);gap:10px;margin-top:10px}
#page-news .mk-below>*{grid-area:auto;grid-row:auto;min-width:0}
#page-news .mk-below>.mk-news,#page-news .mk-below>.mk-pulse,#page-news .mk-below>.mk-prov{grid-column:1/-1}
#page-news .mk-below>.mk-struct{grid-column:1}
#page-news .mk-below>.mk-vol{grid-column:2}
#page-news .mk-below .mk-pulse{padding:10px 0 0}
#page-news .mk-below .mk-news{padding:10px 12px}
#page-news .mk-below .mk-news>.mk-breaking-wire{margin:0 0 10px}
#page-news .mk-breaking-wire>span{white-space:nowrap}
/* fixed-height first-screen panels: fade the overflow instead of slicing a line in half */
#page-news .mk-wire,#page-news #mkDrivers{overflow:hidden;-webkit-mask-image:linear-gradient(to bottom,#000 calc(100% - 34px),transparent);mask-image:linear-gradient(to bottom,#000 calc(100% - 34px),transparent)}
#page-news .mk-drivers-panel #mkDrivers{flex:1;min-height:0}

/* -- News field: galaxy hero + Now reading + Thought stream (approved v2 mockup) -- */
#page-news .mk-gx{grid-template-rows:432px 236px}
#page-news .mk-gx>.mk-panel{grid-column:auto;grid-row:auto}
#page-news .mk-gx-field{grid-column:1/9!important;grid-row:1!important;position:relative;padding:0;background:radial-gradient(ellipse 60% 70% at 50% 52%,rgba(78,122,146,.10),transparent 70%),#070b11}
html[data-theme="light"] #page-news .mk-gx-field{background:radial-gradient(ellipse 60% 70% at 50% 52%,rgba(78,122,146,.10),transparent 70%),var(--panel)}
#page-news .mk-gx-head{position:absolute;left:12px;right:12px;top:10px;z-index:2;display:flex;align-items:baseline;gap:10px;margin:0;pointer-events:none}
#page-news .mk-gx-head .mk-sub{white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
#page-news .mk-gx-meta{margin-left:auto;flex-shrink:0}
#page-news .mk-gx-canvas{position:absolute;inset:0;width:100%;height:100%;display:block;cursor:crosshair}
#page-news .mk-gx-focus{position:absolute;left:12px;top:32px;z-index:2;max-width:58%;min-height:0;padding:4px 8px;margin:0;background:rgba(8,12,18,.72);pointer-events:none}
html[data-theme="light"] #page-news .mk-gx-focus{background:rgba(255,255,255,.85)}
#page-news .mk-gx-focus b{font-size:11.5px}
#page-news .mk-gx-focus em{display:none}
#page-news .mk-gx-empty{position:absolute;left:50%;top:50%;transform:translate(-50%,-50%);z-index:2;max-width:340px;text-align:center;font-size:12.5px;line-height:1.5;color:var(--muted)}
#page-news .mk-gx-legend{position:absolute;left:12px;right:12px;bottom:9px;z-index:2;display:flex;gap:16px;font-family:var(--font-mono);font-size:9.5px;color:var(--muted2);white-space:nowrap;overflow:hidden;pointer-events:none}
#page-news .mk-gx-legend i{display:inline-block;width:6px;height:6px;border-radius:50%;margin-right:6px;vertical-align:1px;background:var(--mc-white)}
#page-news .mk-gx-legend i.g{background:var(--gold)}#page-news .mk-gx-legend i.u{background:var(--green)}#page-news .mk-gx-legend i.d{background:var(--red)}
html[data-theme="light"] #page-news .mk-gx-legend i.c{background:var(--text)}
#page-news .mk-gx-reader{grid-column:9/13!important;grid-row:1!important;display:flex;flex-direction:column}
#page-news .mk-gx-src{margin-left:auto;font-size:9.5px;letter-spacing:.06em;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;max-width:60%}
#page-news .mk-gx-tags{display:flex;gap:6px;flex-wrap:wrap;min-height:19px;margin-bottom:7px}
#page-news .mk-gx-tags .tag{font-family:var(--font-mono);font-size:9px;letter-spacing:.1em;padding:2px 6px;border:1px solid var(--line2);color:var(--muted);text-transform:uppercase}
#page-news .mk-gx-tags .tag.c{color:var(--gold);border-color:rgba(213,161,80,.4)}
#page-news .mk-gx-tags .tag.n{color:#0b1018;background:var(--green);border-color:var(--green)}
#page-news .mk-gx-title{min-height:43px;font-size:16.5px;font-weight:500;line-height:1.3;color:var(--mc-white);display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
#page-news .mk-gx-prog{display:flex;align-items:center;gap:10px;margin:8px 0 9px;font-family:var(--font-mono);font-size:9.5px;color:var(--muted2);white-space:nowrap}
#page-news .mk-gx-prog .bar{flex:1;height:2px;background:var(--line2);position:relative;min-width:30px}
#page-news .mk-gx-prog .bar i{position:absolute;left:0;top:0;bottom:0;width:0;background:var(--gold);box-shadow:0 0 6px rgba(213,161,80,.6);transition:width .5s}
#page-news .mk-gx-body{min-height:74px;max-height:92px;overflow:hidden;font-family:var(--font-mono);font-size:11px;line-height:1.65;color:var(--muted2)}
#page-news .mk-gx-body .on{color:var(--text)}
#page-news .mk-gx-body .chip{color:#0b1018;background:var(--green);padding:0 4px;border-radius:2px;font-weight:500}
#page-news .mk-gx-body .chip.g{background:var(--gold)}
#page-news .mk-gx-feeds{display:flex;gap:6px;align-items:center;margin-top:6px;min-height:15px;font-family:var(--font-mono);font-size:9.5px;color:var(--muted2)}
#page-news .mk-gx-feeds b{color:var(--gold);font-weight:500;letter-spacing:.06em}
#page-news .mk-gx-stream{flex:1;min-height:0;display:flex;flex-direction:column;margin-top:10px;padding-top:9px;border-top:1px solid var(--line)}
#page-news .mk-gx-stream .mk-ph{margin-bottom:6px}
#page-news .mk-gx-stream .mk-ph .mk-sub{margin-left:auto}
#page-news .mk-gx-log{flex:1;min-height:0;overflow:hidden;display:flex;flex-direction:column;justify-content:flex-end;font-family:var(--font-mono);font-size:10px;line-height:1.75;-webkit-mask-image:linear-gradient(to bottom,transparent,#000 24%);mask-image:linear-gradient(to bottom,transparent,#000 24%)}
#page-news .mk-gx-log div{flex:0 0 auto;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;color:var(--muted)}
#page-news .mk-gx-log div span{color:var(--muted2);margin-right:8px;font-variant-numeric:tabular-nums}
#page-news .mk-gx-log div em{font-style:normal;margin-right:8px;color:var(--text)}
#page-news .mk-gx-log div em.l{color:var(--gold)}#page-news .mk-gx-log div em.n{color:var(--green)}
#page-news .mk-gx-log div:last-child{color:var(--text)}
#page-news .mk-gx>.mk-field-panel{grid-column:1/5!important;grid-row:2!important}
#page-news .mk-gx>.mk-tl{grid-column:5/9!important;grid-row:2!important}
#page-news .mk-gx>.mk-liq-panel{grid-column:9/13!important;grid-row:2!important}
#page-news .mk-gx .mk-field-row{min-height:15px;font-size:10px;grid-template-columns:52px minmax(0,1fr) 56px 70px;gap:9px}
#page-news .mk-gx .mk-tl-strip{min-height:80px}
#page-news .mk-gx .mk-tl-side{margin-top:6px}
#page-news .mk-gx>.mk-panel>.mk-ph,#page-news .mk-gx .mk-tl-head{display:flex;align-items:baseline;gap:10px;white-space:nowrap}
#page-news .mk-gx>.mk-panel>.mk-ph .mk-sub,#page-news .mk-gx .mk-tl-meta{margin-left:auto;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
#page-news .mk-gx .mk-tl-next{grid-template-columns:76px 7px 74px minmax(0,1fr);padding:4px 0}
#page-news .mk-gx .mk-tl-next .c{white-space:nowrap}
#page-news .mk-gx .mk-tl-next .t{white-space:nowrap}
#page-news .mk-gx .mk-tl-next .n{white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
#page-news .mk-gx .mk-liq-row{grid-template-columns:62px 52px 74px minmax(24px,1fr) 52px;gap:7px;padding:4px 0}
@media(max-width:1100px){
  #page-news .mk-gx-field{min-height:380px}
  #page-news .mk-gx-reader{min-height:420px}
  #page-news .mk-gx-legend span:last-child{display:none}
}
@media(max-width:700px){
  #page-news .mk-gx-head .mk-sub:not(.mk-gx-meta),#page-news .mk-gx-focus{display:none}
  #page-news .mk-gx-field{min-height:340px}
}

@media(max-width:1100px){
  #page-news .mk-rail{grid-template-columns:repeat(3,minmax(0,1fr))}
  #page-news .mk-cell:nth-child(n+4){border-top:1px solid var(--line2)}
  #page-news .mk-command-grid{display:flex;flex-direction:column}
  #page-news .mk-command-grid>.mk-panel{min-height:280px}
  #page-news .mk-below{grid-template-columns:1fr}
  #page-news .mk-below>*{grid-column:1!important}
}
@media(max-width:700px){
  #page-news .mk-id{align-items:flex-start}
  #page-news .mk-id-left{align-items:flex-start;flex-wrap:wrap}
  #page-news .mk-rail{grid-template-columns:1fr 1fr}
  #page-news .mk-field-row{grid-template-columns:52px minmax(0,1fr) 58px}
  #page-news .mk-field-price{display:none}
  #page-news .mk-liq-row{grid-template-columns:58px 54px 76px minmax(60px,1fr)}
  #page-news .mk-liq-distance{display:none}
}
@media(prefers-reduced-motion:reduce){
  #page-news .mk-field-bar{transition:none}
  #page-news .mk-field-row.sign-flip,#page-news .mk-wire-row.is-new,#page-news .mk-wire-row.is-new::after,#page-news .mk-wire-row.is-new .mk-wire-tag,#page-news .mk-wire-row.is-new .mk-wire-text,#page-news .mk-liq-row.just-swept{animation:none}
}

/* -- Mission Control: Settings -- */
#page-settings .st-id h1{font-family:var(--font-display);font-size:24px;font-weight:500;letter-spacing:-.02em}
#page-settings .st-bv{font-family:var(--font-mono);font-size:24px;font-weight:300;letter-spacing:-.01em}
#page-settings .st-ph h2{display:flex;align-items:center;gap:8px}
#page-settings .st-ph h2::before{content:'';width:4px;height:4px;background:currentColor;flex-shrink:0}

/* -- Mission Control: NOVA Intelligence title + labels match the other pages -- */
#page-assistant .ni-id h1{font-family:var(--font-display);font-size:24px;font-weight:500;letter-spacing:-.02em}
#page-assistant .ni-ph h2{color:var(--text);font-family:var(--font-mono);font-size:10px;font-weight:500;letter-spacing:.14em;display:flex;align-items:center;gap:8px}
#page-assistant .ni-ph h2::before{content:'';width:4px;height:4px;background:currentColor;flex-shrink:0;font-size:0}
/* ================================================================
   MOTION LAYER (desktop) -- same system as NOVA Pocket, approved by Pedro
   2026-12-03 ("this is good really good, now on the computer version").
   Floating dark rail with a gliding glowing pill, word-by-word headings
   with an italic accent, staggered blur-in panels, count-ups, chart draw-in.
   Purely presentational: no data paths, ids or fetches change.
   ================================================================ */
.accent{font-family:"Iowan Old Style","Palatino Linotype",Palatino,Georgia,serif;font-style:italic;font-weight:500;color:var(--gold);letter-spacing:0}
.mx-w{display:inline-block;will-change:transform,opacity,filter}
body.mx-boot .page.active .panel,body.mx-boot .page.active .ov-rail > .ri,body.mx-boot .page.active .jn-rail > .ri,body.mx-boot .page.active .mk-rail > .mk-cell{opacity:0}
@media(min-width:1024px){
  .sidebar{
    --text:#f1ece2;--muted:#8b95a1;--muted2:#6b7682;
    margin:14px 0 14px 14px;top:14px;height:calc(100vh - 28px);
    border-radius:26px;border:1px solid rgba(241,236,226,.07);border-right:1px solid rgba(241,236,226,.07);
    background:linear-gradient(180deg,#121a28 0%,#0a0f18 100%);
    box-shadow:0 24px 60px rgba(0,0,0,.42),inset 0 1px 0 rgba(255,255,255,.04);
  }
  .sidebar-mark{border-radius:9px}
  .sidebar .nav{position:relative}
  .sidebar .nav-ind{
    position:absolute;left:0;right:0;top:0;height:44px;border-radius:14px;z-index:0;pointer-events:none;opacity:0;
    background:radial-gradient(120% 140% at 30% 30%,#ffffff 0%,#efe8dc 55%,#d6c8ae 100%);
    box-shadow:0 0 0 3px rgba(241,236,226,.05),0 0 22px rgba(241,236,226,.28),0 0 46px rgba(213,161,80,.22);
    transition:transform .6s cubic-bezier(.3,1.32,.45,1),height .3s ease,opacity .3s ease;
  }
  .sidebar .nav-ind::after{content:'';position:absolute;right:-10px;top:50%;width:5px;height:18px;margin-top:-9px;border-radius:4px;background:var(--gold);box-shadow:0 0 10px var(--gold)}
  .sidebar .tab-btn{position:relative;z-index:1;border-radius:14px;transition:color .35s ease,background-color .2s ease,transform .18s cubic-bezier(.2,.8,.2,1)}
  .sidebar .tab-btn.active{background:transparent;border-color:transparent;color:#0b111b}
  .sidebar .tab-btn:hover:not(.active){background:rgba(241,236,226,.05);color:#f1ece2}
  .sidebar .tab-btn:active{transform:scale(.97)}
  .sidebar .nav-grp{color:#5f6a77}
  .sidebar .theme-toggle{background:rgba(255,255,255,.035);border-color:rgba(241,236,226,.1);color:#8b95a1;border-radius:12px}
  .sidebar .theme-toggle:hover{color:#f1ece2;border-color:rgba(241,236,226,.25)}
}
.page .btn,.page button{transition:transform .18s cubic-bezier(.2,.8,.2,1),background-color .2s,border-color .2s,color .2s}
.page button:active{transform:scale(.97)}
@media (prefers-reduced-motion:reduce){.sidebar .nav-ind{transition:none}body.mx-boot .page.active .panel,body.mx-boot .page.active .ri,body.mx-boot .page.active .mk-cell{opacity:1}}
@media(min-width:1024px){.sidebar .sidebar-status{border-radius:12px;border-color:rgba(241,236,226,.12);background:transparent}html[data-theme="light"] .sidebar .sidebar-status{border-color:rgba(241,236,226,.12);background:transparent}}
/* ================================================================
   GLASS LAYER -- one smooth-glass format for every surface (Pedro,
   2026-12-03, reference: frosted cards, pill buttons, soft depth).
   Panels float on a softly lit backdrop; controls are rounded glass;
   badges and chips are pills. Colours stay NOVA's. Presentation only.
   ================================================================ */
:root{--glass-r:20px;--glass-r-sm:12px;--glass-bg:linear-gradient(180deg,rgba(255,255,255,.048) 0%,rgba(255,255,255,.018) 100%);--glass-line:rgba(255,255,255,.075);--glass-hi:rgba(255,255,255,.06);--glass-shadow:0 14px 36px rgba(0,0,0,.30);--glass-ctl:rgba(255,255,255,.035);--glass-ctl-line:rgba(255,255,255,.09)}
html[data-theme="light"]{--glass-bg:linear-gradient(180deg,rgba(255,255,255,.86) 0%,rgba(255,255,255,.66) 100%);--glass-line:rgba(255,255,255,.95);--glass-hi:rgba(255,255,255,1);--glass-shadow:0 12px 32px rgba(52,60,130,.09),0 1px 2px rgba(52,60,130,.06);--glass-ctl:rgba(255,255,255,.75);--glass-ctl-line:rgba(120,130,170,.22)}
/* soft lit backdrop so the glass has something to sit on */
body{background:radial-gradient(1100px 700px at 88% -8%,rgba(110,118,255,.10),transparent 62%),radial-gradient(900px 640px at 6% 108%,rgba(213,161,80,.07),transparent 60%),var(--bg);background-attachment:fixed}
html[data-theme="light"] body{background:radial-gradient(1100px 760px at 85% -10%,rgba(124,132,255,.20),transparent 62%),radial-gradient(900px 640px at 0% 105%,rgba(176,150,255,.14),transparent 60%),linear-gradient(180deg,#eef0f8,#e8ebf5);background-attachment:fixed}
/* surfaces */
:is(#page-dashboard,#page-journal,#page-news,#page-assistant,#page-settings,#page-pipeline) .panel,.j-modal,.jtd-modal,.tile-picker,:is(#page-dashboard,#page-journal,#page-news,#page-assistant,#page-settings,#page-pipeline) .sf-card,:is(#page-dashboard,#page-journal,#page-news,#page-assistant,#page-settings,#page-pipeline) .index-tile{
  border-radius:var(--glass-r);background:var(--glass-bg);border:1px solid var(--glass-line);
  box-shadow:inset 0 1px 0 var(--glass-hi),var(--glass-shadow);
  transition:box-shadow .3s ease,border-color .3s ease,transform .3s cubic-bezier(.2,.8,.2,1)}
:is(#page-dashboard,#page-journal,#page-news,#page-assistant,#page-settings,#page-pipeline) .panel:hover{border-color:rgba(255,255,255,.12);box-shadow:inset 0 1px 0 var(--glass-hi),0 18px 44px rgba(0,0,0,.36)}
html[data-theme="light"] :is(#page-dashboard,#page-journal,#page-news,#page-assistant,#page-settings,#page-pipeline) .panel:hover{border-color:#fff;box-shadow:inset 0 1px 0 #fff,0 16px 40px rgba(52,60,130,.13)}
.j-modal,.jtd-modal,.tile-picker{backdrop-filter:blur(22px) saturate(140%);-webkit-backdrop-filter:blur(22px) saturate(140%)}
/* boxes inside panels */
:is(#page-dashboard,#page-journal,#page-news,#page-assistant,#page-settings,#page-pipeline) .panel [class*="tile"],:is(#page-dashboard,#page-journal,#page-news,#page-assistant,#page-settings,#page-pipeline) .panel [class*="card"],:is(#page-dashboard,#page-journal,#page-news,#page-assistant,#page-settings,#page-pipeline) .panel [class*="kpi"],:is(#page-dashboard,#page-journal,#page-news,#page-assistant,#page-settings,#page-pipeline) .panel [class*="-box"],:is(#page-dashboard,#page-journal,#page-news,#page-assistant,#page-settings,#page-pipeline) [class*="empty-box"],:is(#page-dashboard,#page-journal,#page-news,#page-assistant,#page-settings,#page-pipeline) .jn-entry-form,:is(#page-dashboard,#page-journal,#page-news,#page-assistant,#page-settings,#page-pipeline) .jn-system-field,:is(#page-dashboard,#page-journal,#page-news,#page-assistant,#page-settings,#page-pipeline) .obs-item,:is(#page-dashboard,#page-journal,#page-news,#page-assistant,#page-settings,#page-pipeline) .macro-radar-event,:is(#page-dashboard,#page-journal,#page-news,#page-assistant,#page-settings,#page-pipeline) .jtd-screenshot,:is(#page-dashboard,#page-journal,#page-news,#page-assistant,#page-settings,#page-pipeline) .chat-terminal{border-radius:14px}
/* controls: rounded glass */
:is(#page-dashboard,#page-journal,#page-news,#page-assistant,#page-settings,#page-pipeline) button:not(.tab-btn),:is(#page-dashboard,#page-journal,#page-news,#page-assistant,#page-settings,#page-pipeline) .btn,.j-modal button,.jtd-modal button,:is(#page-dashboard,#page-journal,#page-news,#page-assistant,#page-settings,#page-pipeline) input:not([type="checkbox"]):not([type="radio"]):not([type="range"]),:is(#page-dashboard,#page-journal,#page-news,#page-assistant,#page-settings,#page-pipeline) select,:is(#page-dashboard,#page-journal,#page-news,#page-assistant,#page-settings,#page-pipeline) textarea,.j-modal input:not([type="checkbox"]),.j-modal select,.j-modal textarea{border-radius:var(--glass-r-sm)}
:is(#page-dashboard,#page-journal,#page-news,#page-assistant,#page-settings,#page-pipeline) input:not([type="checkbox"]):not([type="radio"]):not([type="range"]),:is(#page-dashboard,#page-journal,#page-news,#page-assistant,#page-settings,#page-pipeline) select,:is(#page-dashboard,#page-journal,#page-news,#page-assistant,#page-settings,#page-pipeline) textarea,.j-modal input:not([type="checkbox"]),.j-modal select,.j-modal textarea{background-color:var(--glass-ctl);border-color:var(--glass-ctl-line);transition:border-color .2s,box-shadow .2s,background-color .2s}
:is(#page-dashboard,#page-journal,#page-news,#page-assistant,#page-settings,#page-pipeline) input:focus,:is(#page-dashboard,#page-journal,#page-news,#page-assistant,#page-settings,#page-pipeline) select:focus,:is(#page-dashboard,#page-journal,#page-news,#page-assistant,#page-settings,#page-pipeline) textarea:focus,.j-modal input:focus,.j-modal select:focus,.j-modal textarea:focus{outline:none;border-color:rgba(213,161,80,.6);box-shadow:0 0 0 4px rgba(213,161,80,.14)}
:is(#page-dashboard,#page-journal,#page-news,#page-assistant,#page-settings,#page-pipeline) button:not(.tab-btn):hover{filter:brightness(1.08)}
/* pills: badges, chips, tags, status */
:is(#page-dashboard,#page-journal,#page-news,#page-assistant,#page-settings,#page-pipeline) [class*="badge"][class*="badge"],:is(#page-dashboard,#page-journal,#page-news,#page-assistant,#page-settings,#page-pipeline) [class*="chip"][class*="chip"],:is(#page-dashboard,#page-journal,#page-news,#page-assistant,#page-settings,#page-pipeline) [class*="pill"][class*="pill"],:is(#page-dashboard,#page-journal,#page-news,#page-assistant,#page-settings,#page-pipeline) .brand-tag.brand-tag,:is(#page-dashboard,#page-journal,#page-news,#page-assistant,#page-settings,#page-pipeline) [class*="-tag"][class*="-tag"],:is(#page-dashboard,#page-journal,#page-news,#page-assistant,#page-settings,#page-pipeline) .status-badge.status-badge,:is(#page-dashboard,#page-journal,#page-news,#page-assistant,#page-settings,#page-pipeline) .risk-badge.risk-badge,:is(#page-dashboard,#page-journal,#page-news,#page-assistant,#page-settings,#page-pipeline) .mk-switch.mk-switch,:is(#page-dashboard,#page-journal,#page-news,#page-assistant,#page-settings,#page-pipeline) .ni-sg.ni-sg,:is(#page-dashboard,#page-journal,#page-news,#page-assistant,#page-settings,#page-pipeline) .toggle-btn.toggle-btn,:is(#page-dashboard,#page-journal,#page-news,#page-assistant,#page-settings,#page-pipeline) .j-filter-btn.j-filter-btn,:is(#page-dashboard,#page-journal,#page-news,#page-assistant,#page-settings,#page-pipeline) .jn-action.jn-action,:is(#page-dashboard,#page-journal,#page-news,#page-assistant,#page-settings,#page-pipeline) .mre-verdict.mre-verdict,:is(#page-dashboard,#page-journal,#page-news,#page-assistant,#page-settings,#page-pipeline) .ov-fresh.ov-fresh{border-radius:999px}
/* top bar items become glass pills like a breadcrumb bar */
.mc-topbar .mc-pill,.mc-topbar .voice-mic,.mc-topbar .mc-sync:not(:empty){border-radius:999px;background:var(--glass-ctl);border:1px solid var(--glass-ctl-line);box-shadow:inset 0 1px 0 var(--glass-hi)}
.mc-topbar .mc-pill{padding-left:11px;padding-right:11px}
/* stat strips become separate floating glass cards (Overview, Journal, Market News) */
:is(#page-dashboard,#page-journal,#page-news,#page-assistant,#page-settings,#page-pipeline) .ov-rail,:is(#page-dashboard,#page-journal,#page-news,#page-assistant,#page-settings,#page-pipeline) .jn-rail,:is(#page-dashboard,#page-journal,#page-news,#page-assistant,#page-settings,#page-pipeline) .mk-rail{gap:12px;border:0;border-radius:0;background:none;box-shadow:none}
:is(#page-dashboard,#page-journal,#page-news,#page-assistant,#page-settings,#page-pipeline) .ov-rail .ri.ri,:is(#page-dashboard,#page-journal,#page-news,#page-assistant,#page-settings,#page-pipeline) .jn-rail .ri.ri,:is(#page-dashboard,#page-journal,#page-news,#page-assistant,#page-settings,#page-pipeline) .mk-rail .mk-cell.mk-cell{
  padding:14px 16px 15px;border:1px solid var(--glass-line);border-radius:18px;background:var(--glass-bg);
  box-shadow:inset 0 1px 0 var(--glass-hi),var(--glass-shadow);min-width:0;
  transition:transform .3s cubic-bezier(.2,.8,.2,1),box-shadow .3s ease,border-color .3s ease}
:is(#page-dashboard,#page-journal,#page-news,#page-assistant,#page-settings,#page-pipeline) .ov-rail .ri.ri:hover,:is(#page-dashboard,#page-journal,#page-news,#page-assistant,#page-settings,#page-pipeline) .jn-rail .ri.ri:hover,:is(#page-dashboard,#page-journal,#page-news,#page-assistant,#page-settings,#page-pipeline) .mk-rail .mk-cell.mk-cell:hover{transform:translateY(-2px);border-color:rgba(255,255,255,.12);box-shadow:inset 0 1px 0 var(--glass-hi),0 18px 40px rgba(0,0,0,.34)}
html[data-theme="light"] :is(#page-dashboard,#page-journal,#page-news,#page-assistant,#page-settings,#page-pipeline) .ov-rail .ri.ri:hover,html[data-theme="light"] :is(#page-dashboard,#page-journal,#page-news,#page-assistant,#page-settings,#page-pipeline) .jn-rail .ri.ri:hover,html[data-theme="light"] :is(#page-dashboard,#page-journal,#page-news,#page-assistant,#page-settings,#page-pipeline) .mk-rail .mk-cell.mk-cell:hover{border-color:#fff;box-shadow:inset 0 1px 0 #fff,0 16px 36px rgba(52,60,130,.13)}
/* label markers: soft glowing dots instead of hard squares */
.jn-rail .ri .l::before,.mk-ck i,.ov-rail .ri .l .d{width:7px;height:7px;border-radius:50%;box-shadow:0 0 0 3px rgba(213,161,80,.14)}
.mk-ck i.green{box-shadow:0 0 0 3px rgba(80,200,140,.16)}
.mk-ck i.neutral{box-shadow:0 0 0 3px rgba(140,150,170,.16)}
.jn-sec-head h2::before,.mc-core-head h2::before,.jn-dec-wh::before,.mk-ph h2::before,.mk-tl-head h2::before,#page-settings .st-ph h2::before,#page-assistant .ni-ph h2::before{width:6px;height:6px;border-radius:50%}
/* journal workspace tabs: one glass segmented pill */
:is(#page-dashboard,#page-journal,#page-news,#page-assistant,#page-settings,#page-pipeline) .jn-work-tabs{display:inline-flex;width:fit-content;align-self:flex-start;max-width:100%;gap:2px;padding:4px;border:1px solid var(--glass-ctl-line);border-radius:999px;background:var(--glass-ctl);box-shadow:inset 0 1px 0 var(--glass-hi)}
:is(#page-dashboard,#page-journal,#page-news,#page-assistant,#page-settings,#page-pipeline) .jn-work-tabs button{min-height:38px;padding:8px 16px;border:0;border-radius:999px;transition:background-color .25s ease,color .25s ease,box-shadow .25s ease}
:is(#page-dashboard,#page-journal,#page-news,#page-assistant,#page-settings,#page-pipeline) .jn-work-tabs button:hover{background:rgba(255,255,255,.05)}
:is(#page-dashboard,#page-journal,#page-news,#page-assistant,#page-settings,#page-pipeline) .jn-work-tabs button.active{color:#0b111b;background:radial-gradient(120% 160% at 30% 20%,#ffffff 0%,#efe8dc 60%,#dccfb6 100%);box-shadow:0 4px 14px rgba(0,0,0,.25),0 0 18px rgba(213,161,80,.18)}
html[data-theme="light"] :is(#page-dashboard,#page-journal,#page-news,#page-assistant,#page-settings,#page-pipeline) .jn-work-tabs button:hover{background:rgba(120,130,170,.08)}
html[data-theme="light"] :is(#page-dashboard,#page-journal,#page-news,#page-assistant,#page-settings,#page-pipeline) .jn-work-tabs button.active{color:#fff;background:linear-gradient(180deg,#1a2233,#0c1220);box-shadow:0 6px 16px rgba(20,26,45,.25)}
/* page sections that are not .panel get the same glass card (page-scoped rules outranked the first pass) */
:is(#page-dashboard,#page-journal,#page-news,#page-assistant,#page-settings,#page-pipeline) .mc-core,:is(#page-dashboard,#page-journal,#page-news,#page-assistant,#page-settings,#page-pipeline) .ov-hero,:is(#page-dashboard,#page-journal,#page-news,#page-assistant,#page-settings,#page-pipeline) .ov-second,:is(#page-dashboard,#page-journal,#page-news,#page-assistant,#page-settings,#page-pipeline) .ov-board,:is(#page-dashboard,#page-journal,#page-news,#page-assistant,#page-settings,#page-pipeline) .jn-dash-panel,:is(#page-dashboard,#page-journal,#page-news,#page-assistant,#page-settings,#page-pipeline) .mk-panel,:is(#page-dashboard,#page-journal,#page-news,#page-assistant,#page-settings,#page-pipeline) .mk-prov,:is(#page-dashboard,#page-journal,#page-news,#page-assistant,#page-settings,#page-pipeline) .ni-mind.ni-mind,:is(#page-dashboard,#page-journal,#page-news,#page-assistant,#page-settings,#page-pipeline) .ni-thread.ni-thread,:is(#page-dashboard,#page-journal,#page-news,#page-assistant,#page-settings,#page-pipeline) .ni-panel.ni-panel,:is(#page-dashboard,#page-journal,#page-news,#page-assistant,#page-settings,#page-pipeline) .st-room.st-room,:is(#page-dashboard,#page-journal,#page-news,#page-assistant,#page-settings,#page-pipeline) .st-panel.st-panel{
  border-radius:var(--glass-r);background:var(--glass-bg);border:1px solid var(--glass-line);
  box-shadow:inset 0 1px 0 var(--glass-hi),var(--glass-shadow);transition:box-shadow .3s ease,border-color .3s ease}
:is(#page-dashboard,#page-journal,#page-news,#page-assistant,#page-settings,#page-pipeline) .mk-panel.mk-news{border-color:rgba(143,33,59,.55);overflow:hidden}
:is(#page-dashboard,#page-journal,#page-news,#page-assistant,#page-settings,#page-pipeline) .mk-breaking-wire{border-radius:0}
:is(#page-dashboard,#page-journal,#page-news,#page-assistant,#page-settings,#page-pipeline) .mc-core:hover,:is(#page-dashboard,#page-journal,#page-news,#page-assistant,#page-settings,#page-pipeline) .ov-hero:hover,:is(#page-dashboard,#page-journal,#page-news,#page-assistant,#page-settings,#page-pipeline) .ov-second:hover,:is(#page-dashboard,#page-journal,#page-news,#page-assistant,#page-settings,#page-pipeline) .ov-board:hover,:is(#page-dashboard,#page-journal,#page-news,#page-assistant,#page-settings,#page-pipeline) .jn-dash-panel:hover,:is(#page-dashboard,#page-journal,#page-news,#page-assistant,#page-settings,#page-pipeline) .mk-panel:hover,:is(#page-dashboard,#page-journal,#page-news,#page-assistant,#page-settings,#page-pipeline) .ni-mind.ni-mind:hover,:is(#page-dashboard,#page-journal,#page-news,#page-assistant,#page-settings,#page-pipeline) .ni-thread.ni-thread:hover,:is(#page-dashboard,#page-journal,#page-news,#page-assistant,#page-settings,#page-pipeline) .ni-panel.ni-panel:hover,:is(#page-dashboard,#page-journal,#page-news,#page-assistant,#page-settings,#page-pipeline) .st-room.st-room:hover,:is(#page-dashboard,#page-journal,#page-news,#page-assistant,#page-settings,#page-pipeline) .st-panel.st-panel:hover{border-color:rgba(255,255,255,.12);box-shadow:inset 0 1px 0 var(--glass-hi),0 18px 44px rgba(0,0,0,.36)}
html[data-theme="light"] :is(#page-dashboard,#page-journal,#page-news,#page-assistant,#page-settings,#page-pipeline) .mc-core:hover,html[data-theme="light"] :is(#page-dashboard,#page-journal,#page-news,#page-assistant,#page-settings,#page-pipeline) .ov-hero:hover,html[data-theme="light"] :is(#page-dashboard,#page-journal,#page-news,#page-assistant,#page-settings,#page-pipeline) .ov-second:hover,html[data-theme="light"] :is(#page-dashboard,#page-journal,#page-news,#page-assistant,#page-settings,#page-pipeline) .ov-board:hover,html[data-theme="light"] :is(#page-dashboard,#page-journal,#page-news,#page-assistant,#page-settings,#page-pipeline) .jn-dash-panel:hover,html[data-theme="light"] :is(#page-dashboard,#page-journal,#page-news,#page-assistant,#page-settings,#page-pipeline) .mk-panel:hover,html[data-theme="light"] :is(#page-dashboard,#page-journal,#page-news,#page-assistant,#page-settings,#page-pipeline) .ni-mind.ni-mind:hover,html[data-theme="light"] :is(#page-dashboard,#page-journal,#page-news,#page-assistant,#page-settings,#page-pipeline) .ni-thread.ni-thread:hover,html[data-theme="light"] :is(#page-dashboard,#page-journal,#page-news,#page-assistant,#page-settings,#page-pipeline) .ni-panel.ni-panel:hover,html[data-theme="light"] :is(#page-dashboard,#page-journal,#page-news,#page-assistant,#page-settings,#page-pipeline) .st-room.st-room:hover,html[data-theme="light"] :is(#page-dashboard,#page-journal,#page-news,#page-assistant,#page-settings,#page-pipeline) .st-panel.st-panel:hover{border-color:#fff;box-shadow:inset 0 1px 0 #fff,0 16px 40px rgba(52,60,130,.13)}
/* Pipeline: its own mission-control sheet becomes the same glass on the shared backdrop */
#page-pipeline.page{background:transparent}
#page-pipeline .pl-panel.pl-panel,#page-pipeline .pl-stage.pl-stage,#page-pipeline .pl-ledger.pl-ledger{border-radius:var(--glass-r);background:var(--glass-bg);border:1px solid var(--glass-line);box-shadow:inset 0 1px 0 var(--glass-hi),var(--glass-shadow);overflow:hidden}
#page-pipeline .pl-funnel-kpis.pl-funnel-kpis{gap:10px;background:none}
#page-pipeline .pl-funnel-kpis.pl-funnel-kpis>div{border:1px solid var(--glass-ctl-line);border-radius:14px;background:var(--glass-ctl)}
#page-pipeline .pl-node.pl-node{border-radius:12px}
#page-pipeline .pl-status.pl-status,#page-pipeline .pl-count.pl-count{border-radius:999px;padding-left:12px;padding-right:12px}
#page-pipeline .pl-funnel-track,#page-pipeline .pl-split-track,#page-pipeline .pl-reason-track,#page-pipeline .pl-reason-track span{border-radius:999px}
/* Journal workspaces: ledger, day panel, review, records */
:is(#page-dashboard,#page-journal,#page-news,#page-assistant,#page-settings,#page-pipeline) .jn-ledger-wrap.jn-ledger-wrap,:is(#page-dashboard,#page-journal,#page-news,#page-assistant,#page-settings,#page-pipeline) .jn-daily.jn-daily,:is(#page-dashboard,#page-journal,#page-news,#page-assistant,#page-settings,#page-pipeline) .jn-review.jn-review,:is(#page-dashboard,#page-journal,#page-news,#page-assistant,#page-settings,#page-pipeline) .jn-breakdown.jn-breakdown,:is(#page-dashboard,#page-journal,#page-news,#page-assistant,#page-settings,#page-pipeline) .jn-record.jn-record{border-radius:var(--glass-r);background:var(--glass-bg);border:1px solid var(--glass-line);box-shadow:inset 0 1px 0 var(--glass-hi),var(--glass-shadow)}
@media(min-width:1024px){:is(#page-dashboard,#page-journal,#page-news,#page-assistant,#page-settings,#page-pipeline) .jn-ledger-wrap.jn-ledger-wrap{overflow:hidden}}
:is(#page-dashboard,#page-journal,#page-news,#page-assistant,#page-settings,#page-pipeline) .jn-record.jn-record{border-radius:16px}
:is(#page-dashboard,#page-journal,#page-news,#page-assistant,#page-settings,#page-pipeline) .jn-upload-field,:is(#page-dashboard,#page-journal,#page-news,#page-assistant,#page-settings,#page-pipeline) .jn-dp-surface,:is(#page-dashboard,#page-journal,#page-news,#page-assistant,#page-settings,#page-pipeline) .jn-kv-grid{border-radius:14px}
/* Settings count strip: separate cards like the other pages */
:is(#page-dashboard,#page-journal,#page-news,#page-assistant,#page-settings,#page-pipeline) .st-band{gap:12px;background:none;border:0;border-radius:0;box-shadow:none;overflow:visible}
:is(#page-dashboard,#page-journal,#page-news,#page-assistant,#page-settings,#page-pipeline) .st-band .st-bcell{border:1px solid var(--glass-line);border-radius:18px;background:var(--glass-bg);box-shadow:inset 0 1px 0 var(--glass-hi),var(--glass-shadow)}
/* inner boxes and labels that still had square corners */
:is(#page-dashboard,#page-journal,#page-news,#page-assistant,#page-settings,#page-pipeline) .jn-dec-why,:is(#page-dashboard,#page-journal,#page-news,#page-assistant,#page-settings,#page-pipeline) .jn-splits,:is(#page-dashboard,#page-journal,#page-news,#page-assistant,#page-settings,#page-pipeline) .mk-gx-stream,:is(#page-dashboard,#page-journal,#page-news,#page-assistant,#page-settings,#page-pipeline) .mk-driver-box,:is(#page-dashboard,#page-journal,#page-news,#page-assistant,#page-settings,#page-pipeline) .mk-calendar-scroll,:is(#page-dashboard,#page-journal,#page-news,#page-assistant,#page-settings,#page-pipeline) .mk-lad-plot,:is(#page-dashboard,#page-journal,#page-news,#page-assistant,#page-settings,#page-pipeline) .ni-ev,:is(#page-dashboard,#page-journal,#page-news,#page-assistant,#page-settings,#page-pipeline) .ni-composer,:is(#page-dashboard,#page-journal,#page-news,#page-assistant,#page-settings,#page-pipeline) .st-callout,:is(#page-dashboard,#page-journal,#page-news,#page-assistant,#page-settings,#page-pipeline) .st-tile.st-tile,:is(#page-dashboard,#page-journal,#page-news,#page-assistant,#page-settings,#page-pipeline) .st-btn.st-btn,:is(#page-dashboard,#page-journal,#page-news,#page-assistant,#page-settings,#page-pipeline) .ni-ask.ni-ask{border-radius:14px}
:is(#page-dashboard,#page-journal,#page-news,#page-assistant,#page-settings,#page-pipeline) .ni-cinput.ni-cinput{border-radius:12px}
:is(#page-dashboard,#page-journal,#page-news,#page-assistant,#page-settings,#page-pipeline) .ni-state-note{border-radius:14px}
:is(#page-dashboard,#page-journal,#page-news,#page-assistant,#page-settings,#page-pipeline) .mc-node{border-radius:14px}
:is(#page-dashboard,#page-journal,#page-news,#page-assistant,#page-settings,#page-pipeline) .mc-tok,:is(#page-dashboard,#page-journal,#page-news,#page-assistant,#page-settings,#page-pipeline) .tag,:is(#page-dashboard,#page-journal,#page-news,#page-assistant,#page-settings,#page-pipeline) .mk-gx-focus{border-radius:999px}
:is(#page-dashboard,#page-journal,#page-news,#page-assistant,#page-settings,#page-pipeline) .mk-gx-focus{padding:5px 12px;backdrop-filter:blur(10px);-webkit-backdrop-filter:blur(10px)}
:is(#page-dashboard,#page-journal,#page-news,#page-assistant,#page-settings,#page-pipeline) .mk-tl-strip{border-radius:14px;overflow:hidden}
@media (prefers-reduced-motion:reduce){:is(#page-dashboard,#page-journal,#page-news,#page-assistant,#page-settings,#page-pipeline) .panel,:is(#page-dashboard,#page-journal,#page-news,#page-assistant,#page-settings,#page-pipeline) .ov-rail .ri,:is(#page-dashboard,#page-journal,#page-news,#page-assistant,#page-settings,#page-pipeline) .jn-rail .ri,:is(#page-dashboard,#page-journal,#page-news,#page-assistant,#page-settings,#page-pipeline) .mk-rail .mk-cell{transition:none}}
/* Packet Q: display-only scanner and authoritative calendar. */
.mk-packet-q{display:grid;grid-template-columns:minmax(0,1.15fr) minmax(0,1fr);gap:12px;margin:12px 0}
.mk-packet-q>.mk-panel{padding:18px;min-width:0}.mk-scanner-head,.mk-scanner-foot{display:flex;align-items:center;justify-content:space-between;gap:12px}.mk-scanner-head{margin:16px 0}.mk-scanner-head strong{font-size:16px;line-height:1.45}.mk-pq-empty,.mk-inline-status{color:var(--muted);font-size:12px}.mk-scanner-grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:10px}.mk-scanner-grid>div,.mk-calendar-lanes>section{border:1px solid var(--glass-ctl-line);border-radius:14px;background:var(--glass-ctl);padding:12px;min-width:0}.mk-scanner-grid h3,.mk-calendar-lanes h3{font-size:11px;letter-spacing:.08em;text-transform:uppercase;color:var(--muted);margin-bottom:9px}.mk-scanner-list article,.mk-calendar-lanes article{padding:8px 0;border-top:1px solid var(--glass-ctl-line);overflow-wrap:anywhere}.mk-scanner-list article:first-child,.mk-calendar-lanes article:first-child{border-top:0}.mk-scanner-list article p,.mk-calendar-lanes time{display:block;color:var(--muted);font-size:12px;line-height:1.45}.mk-scanner-list article a{display:inline-block;margin:4px 7px 0 0;font-size:11px}.mk-scanner-foot{margin-top:14px}.mk-badge{display:inline-flex;border-radius:999px;padding:4px 9px;font-size:10px;font-weight:800;letter-spacing:.08em}.mk-badge.bullish{background:rgba(65,190,125,.16);color:#72daa5}.mk-badge.bearish{background:rgba(230,85,100,.15);color:#ff8b99}.mk-badge.mixed,.mk-badge.none{background:rgba(150,155,175,.16);color:var(--muted)}.mk-source-dots{display:flex;flex-wrap:wrap;gap:6px;margin:14px 0}.mk-source-dot{display:inline-flex;align-items:center;gap:5px;border:1px solid var(--glass-ctl-line);border-radius:999px;padding:4px 8px;color:var(--muted);font-size:10px}.mk-source-dot::before{content:'';width:6px;height:6px;border-radius:50%;background:#7d8496}.mk-source-dot.ok::before{background:#56c98b}.mk-source-dot.stale::before,.mk-source-dot.via_scanner::before{background:#d8aa55}.mk-source-dot.error::before,.mk-source-dot.unavailable::before{background:#d85d70}.mk-calendar-lanes{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:10px}.mk-calendar-lanes a{color:var(--text);font-size:12px;line-height:1.4;text-decoration:none}.mk-calendar-lanes a:hover{text-decoration:underline}
@media(max-width:1050px){.mk-packet-q{grid-template-columns:1fr}.mk-scanner-grid{grid-template-columns:repeat(3,minmax(0,1fr))}}
@media(max-width:700px){.mk-scanner-grid,.mk-calendar-lanes{grid-template-columns:1fr}.mk-scanner-head,.mk-scanner-foot{align-items:flex-start;flex-direction:column}}
.mk-packet-q button:disabled{opacity:.42;cursor:not-allowed;filter:none}
/* ICON RAIL -- slim icon-only dark pill, label on hover (Pedro, 2026-12-03). Desktop only. */
@media(min-width:1024px){
  :root{--sidebar-w:72px}
  .sidebar{width:72px;padding:20px 0;gap:16px;align-items:center;overflow:visible;z-index:80;border-radius:36px}
  .sidebar-brand{display:flex;padding:0;justify-content:center}
  .sidebar-brand-text{display:none}
  .sidebar-mark{width:30px;height:30px;border-radius:10px;background:linear-gradient(135deg,#efe3c4,#c9a45c);box-shadow:0 0 18px rgba(201,164,92,.35)}
  .sidebar .nav{align-items:center;gap:10px;width:100%;margin-top:8px}
  .sidebar .nav-grp{font-size:0;height:1px;width:26px;margin:5px 0;padding:0;background:rgba(241,236,226,.12)}
  .sidebar .nav-grp:first-child{display:none}
  .sidebar .tab-btn{width:46px;height:46px;min-height:46px;padding:0;gap:0;justify-content:center;border-radius:50%;font-size:0;position:relative}
  .sidebar .tab-btn::before{width:20px;height:20px}
  .sidebar .tab-btn:focus-visible,.sidebar .theme-toggle:focus-visible{outline:2px solid var(--gold);outline-offset:3px}
  .sidebar .nav-ind{left:50%;right:auto;width:46px;margin-left:-23px;height:46px!important;border-radius:50%}
  .sidebar .nav-ind::after{display:none}
  .sidebar .theme-toggle{width:46px;height:46px;min-height:46px;padding:0;border-radius:50%;font-size:0;position:relative;display:grid;place-items:center;--ti:url('data:image/svg+xml,%3Csvg xmlns=%22http://www.w3.org/2000/svg%22 viewBox=%220 0 24 24%22 fill=%22none%22 stroke=%22%23000%22 stroke-width=%222%22 stroke-linecap=%22round%22 stroke-linejoin=%22round%22%3E%3Ccircle cx=%2212%22 cy=%2212%22 r=%229%22/%3E%3Cpath d=%22M12 3a9 9 0 0 1 0 18z%22 fill=%22%23000%22/%3E%3C/svg%3E')}
  .sidebar .theme-toggle::before{content:'';width:20px;height:20px;background-color:currentColor;-webkit-mask:var(--ti) center/contain no-repeat;mask:var(--ti) center/contain no-repeat}
  .sidebar .sidebar-status{width:46px;height:46px;margin:0;padding:0;justify-content:center;border-radius:50%;font-size:0;position:relative}
  .sidebar .sidebar-status .d{width:10px;height:10px}
  .sidebar [data-tip]{position:relative}
  .sidebar [data-tip]::after{
    content:attr(data-tip);position:absolute;left:calc(100% + 16px);top:50%;z-index:90;
    transform:translate(-6px,-50%);opacity:0;pointer-events:none;white-space:nowrap;
    font-family:var(--font-display);font-size:12.5px;font-weight:600;letter-spacing:.2px;line-height:1;
    color:#f1ece2;background:rgba(11,17,27,.97);border:1px solid rgba(241,236,226,.16);
    padding:9px 14px;border-radius:999px;box-shadow:0 10px 28px rgba(0,0,0,.45);
    transition:opacity .18s ease,transform .22s cubic-bezier(.16,1,.3,1);
  }
  .sidebar [data-tip]:hover::after,.sidebar [data-tip]:focus-visible::after{opacity:1;transform:translate(0,-50%)}
}
'''
