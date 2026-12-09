"""ui/today_assets.py -- CSS and JavaScript for the Today page (Pedro, 2026-12-08).

Kept out of styles.py / scripts.py so the two large files stay untouched
except for one concatenation each. Reads only existing endpoints:
GET /morning-brief, GET /market/calendar?days=1, GET /journal/data and
POST /journal/add. Plain string (not raw): the JavaScript below contains no
backslashes on purpose.
"""

TODAY_CSS = '''
/* ═══ TODAY PAGE ═══ */
.wrap:has(> #page-today.active) > .content-header,
.wrap:has(> #page-today.active) > .live-strip-row{display:none}
#page-today .vstack{gap:14px}
.td-id{display:flex;justify-content:space-between;align-items:flex-end;gap:12px}
.td-kicker{font-family:var(--font-mono);font-size:11px;letter-spacing:1.4px;color:var(--muted2);text-transform:uppercase}
#page-today h1{font-family:var(--font-display);font-size:30px;font-weight:700;letter-spacing:.2px;margin-top:4px}
.td-clock{font-family:var(--font-mono);font-size:26px;font-weight:700;color:var(--text)}
.td-clock small{font-size:11px;color:var(--muted2);margin-left:6px;letter-spacing:1px}
.td-card{
  border-radius:var(--glass-r,20px);padding:18px 20px;
  background:var(--glass-bg,var(--panel));border:1px solid var(--glass-line,var(--line));
  box-shadow:inset 0 1px 0 var(--glass-hi,transparent),var(--glass-shadow,none);min-width:0}
.td-muted{opacity:.8}
.td-grid{display:grid;grid-template-columns:1fr 1fr;gap:14px;align-items:start}
@media(max-width:900px){.td-grid{grid-template-columns:1fr}}
.td-label{font-family:var(--font-mono);font-size:10.5px;letter-spacing:1.3px;text-transform:uppercase;color:var(--muted2);margin-bottom:10px}
.td-gap{margin-top:18px}
.td-tag{margin-left:8px;padding:2px 8px;border-radius:999px;border:1px solid var(--line);color:var(--muted);letter-spacing:.4px;text-transform:none;font-size:10px}
.td-now-title{font-family:var(--font-display);font-size:26px;font-weight:700;color:var(--gold)}
.td-now-sub{margin-top:6px;font-size:15px;line-height:1.5;color:var(--text);max-width:68ch}
.td-now-next{margin-top:10px;font-family:var(--font-mono);font-size:11.5px;color:var(--muted)}
.td-body{font-size:13.5px;line-height:1.6;color:var(--text)}
.td-row{display:grid;grid-template-columns:96px 1fr;gap:10px;padding:5px 0;border-bottom:1px solid var(--line2)}
.td-row:last-child{border-bottom:0}
.td-row b{font-family:var(--font-mono);font-size:10.5px;letter-spacing:1px;color:var(--muted2);font-weight:600;text-transform:uppercase;padding-top:2px}
.td-ev{display:flex;gap:10px;align-items:baseline;padding:4px 0}
.td-ev time{font-family:var(--font-mono);font-size:12px;color:var(--gold);min-width:44px}
.td-ev.high span{font-weight:700}
.td-ev i{font-style:normal;font-size:10px;letter-spacing:.6px;color:var(--red-text,var(--red));border:1px solid currentColor;border-radius:999px;padding:1px 7px}
.td-dim{color:var(--muted)}
.td-daytype{margin-top:14px;padding:12px 14px;border-radius:14px;background:rgba(var(--accent-rgb),.08);border:1px solid rgba(var(--accent-rgb),.25);font-size:13px;line-height:1.55}
.td-daytype b{display:block;font-family:var(--font-mono);font-size:10.5px;letter-spacing:1px;text-transform:uppercase;color:var(--gold);margin-bottom:4px}
.td-guard-state{font-family:var(--font-display);font-size:22px;font-weight:700}
.td-guard-state.ok{color:var(--green)}.td-guard-state.warn{color:var(--gold)}.td-guard-state.stop{color:var(--red-text,var(--red))}
.td-stats{display:flex;gap:22px;margin:10px 0 14px;flex-wrap:wrap}
.td-stats div{font-family:var(--font-mono);font-size:11px;color:var(--muted)}
.td-stats b{display:block;font-size:18px;color:var(--text);margin-top:2px}
.td-limits{display:grid;grid-template-columns:repeat(3,1fr);gap:10px}
.td-limits label,.td-form label{display:grid;gap:5px;font-size:11px;color:var(--muted);letter-spacing:.3px}
.td-limits input,.td-form input,.td-form select,.td-form textarea{
  width:100%;min-height:40px;padding:8px 10px;color:var(--text);font:inherit;font-size:13px;
  background:var(--glass-ctl,var(--panel2));border:1px solid var(--glass-ctl-line,var(--line));border-radius:12px}
.td-form textarea{min-height:76px;resize:vertical}
.td-limits input:focus,.td-form input:focus,.td-form select:focus,.td-form textarea:focus{outline:none;border-color:rgba(213,161,80,.6);box-shadow:0 0 0 4px rgba(213,161,80,.14)}
.td-note{margin-top:10px;font-size:11.5px;line-height:1.5;color:var(--muted)}
.td-timeline{list-style:none;display:grid;gap:8px}
.td-timeline li{display:grid;grid-template-columns:120px 1fr;gap:14px;padding:10px 12px;border-radius:14px;border:1px solid transparent}
.td-timeline li.now{background:rgba(var(--accent-rgb),.10);border-color:rgba(var(--accent-rgb),.30)}
.td-timeline li.past{opacity:.5}
.td-timeline .tt{font-family:var(--font-mono);font-size:12px;color:var(--gold)}
.td-timeline .tt small{display:block;color:var(--muted2);font-size:10.5px;margin-top:2px}
.td-timeline .tn{font-weight:700;font-size:14px}
.td-timeline .tf{font-size:13px;line-height:1.55;color:var(--muted);margin-top:2px}
@media(max-width:600px){.td-timeline li{grid-template-columns:1fr;gap:4px}}
.td-det{border-top:1px solid var(--line2);padding:10px 0}
.td-det:first-of-type{border-top:0}
.td-det summary{cursor:pointer;font-weight:700;font-size:14px;list-style:none}
.td-det summary::-webkit-details-marker{display:none}
.td-det summary::before{content:'+';display:inline-block;width:18px;color:var(--gold);font-family:var(--font-mono)}
.td-det[open] summary::before{content:'–'}
.td-det ol{margin:10px 0 2px 36px;display:grid;gap:6px;font-size:13px;line-height:1.55;color:var(--text)}
.td-ask{margin-top:12px;padding:12px 14px;border-radius:14px;background:var(--glass-ctl,var(--panel2));border:1px solid var(--glass-ctl-line,var(--line));font-size:13px;line-height:1.55;color:var(--text)}
.td-form{display:grid;grid-template-columns:repeat(4,1fr);gap:12px}
.td-form .td-wide{grid-column:1/-1}
@media(max-width:900px){.td-form{grid-template-columns:repeat(2,1fr)}}
.td-actions{display:flex;align-items:center;gap:14px;flex-wrap:wrap}
.td-actions button{min-height:42px;padding:9px 22px;border-radius:999px;border:1px solid rgba(213,161,80,.5);background:rgba(213,161,80,.14);color:var(--text);font-weight:700;font-size:13px;cursor:pointer}
.td-actions button[disabled]{opacity:.5;cursor:default}
.td-msg{font-size:12.5px;color:var(--muted)}.td-msg.ok{color:var(--green)}.td-msg.err{color:var(--red-text,var(--red))}
.td-flash{animation:tdFlash 1.4s ease-out}
@keyframes tdFlash{0%{box-shadow:0 0 0 3px rgba(213,161,80,.55)}100%{box-shadow:0 0 0 3px rgba(213,161,80,0)}}
.td-hud{--hud-bg:#06060a;--hud-line:rgba(255,255,255,.09);--hud-text:#ebe8f4;--hud-mute:#8b879c;--hud-dim:#5b586a;--hud-core:170,120,255;--hud-gold:#d5a150;
  position:relative;border-radius:22px;padding:22px 26px 18px;color:var(--hud-text);background:radial-gradient(1200px 700px at 50% 38%,rgba(120,80,220,.10),transparent 60%),var(--hud-bg);
  border:1px solid var(--hud-line);box-shadow:0 20px 60px rgba(0,0,0,.35);overflow:hidden;min-width:0}
.td-hud *{box-sizing:border-box}
.hud-top{display:flex;justify-content:space-between;align-items:flex-start;gap:16px}
.hud-brand b{font-family:var(--font-display);font-size:26px;font-weight:700;letter-spacing:.12em}
.hud-brand small{margin-left:8px;font-family:var(--font-mono);font-size:11px;color:var(--hud-mute)}
.hud-brand span{display:block;margin-top:3px;font-family:var(--font-mono);font-size:9.5px;letter-spacing:1.6px;text-transform:uppercase;color:var(--hud-dim)}
.hud-clock{text-align:right}
.hud-clock b{font-family:var(--font-mono);font-size:30px;font-weight:300;letter-spacing:.02em}
.hud-clock b i{font-style:normal;color:rgb(var(--hud-core))}
.hud-clock span{display:block;margin-top:2px;font-family:var(--font-mono);font-size:9.5px;letter-spacing:1.4px;text-transform:uppercase;color:var(--hud-dim)}
.hud-grid{display:grid;grid-template-columns:250px minmax(0,1fr) 250px;gap:22px;margin-top:14px;min-height:640px}
.hud-col{display:grid;gap:14px;align-content:start;min-width:0}
.hud-h{font-family:var(--font-mono);font-size:9.5px;letter-spacing:1.6px;text-transform:uppercase;color:var(--hud-mute)}
.hud-h small,.hud-l small{margin-left:8px;color:var(--hud-dim);letter-spacing:.8px}
.hud-l{font-family:var(--font-mono);font-size:9.5px;letter-spacing:1.4px;text-transform:uppercase;color:var(--hud-mute);margin-bottom:4px}
.hud-vital{min-width:0}
.hud-big{font-family:var(--font-display);font-size:34px;font-weight:300;line-height:1.1;letter-spacing:.01em}
.hud-big.up{color:#7be3a4}.hud-big.down{color:#ff8b8b}
.hud-s{margin-top:4px;font-family:var(--font-mono);font-size:10.5px;line-height:1.5;color:var(--hud-mute)}
.hud-s.ok{color:#7be3a4}.hud-s.warn{color:var(--hud-gold)}.hud-s.stop{color:#ff8b8b}
.hud-spark{height:26px;margin-top:6px}
.hud-spark svg{width:100%;height:100%;display:block;overflow:visible}
.hud-spark polyline{fill:none;stroke:rgb(var(--hud-core));stroke-width:1.4;vector-effect:non-scaling-stroke}
.hud-spark line.flat{stroke:var(--hud-line);stroke-width:1;stroke-dasharray:3 3;vector-effect:non-scaling-stroke}
.hud-market{display:grid;gap:5px}
.hud-market div{display:flex;justify-content:space-between;gap:8px;font-family:var(--font-mono);font-size:11.5px;color:var(--hud-mute)}
.hud-market b{color:var(--hud-text);font-weight:500}
.hud-market em{font-style:normal}.hud-market em.up{color:#7be3a4}.hud-market em.down{color:#ff8b8b}
.hud-gauge{position:relative;padding:12px 14px 12px;border:1px solid rgba(213,161,80,.35);background:linear-gradient(180deg,rgba(213,161,80,.07),transparent);border-radius:6px}
.hud-gauge::before,.hud-gauge::after{content:'';position:absolute;width:8px;height:8px;border:1px solid var(--hud-gold)}
.hud-gauge::before{left:-1px;top:-1px;border-right:0;border-bottom:0}.hud-gauge::after{right:-1px;bottom:-1px;border-left:0;border-top:0}
.hud-gnum{display:flex;align-items:baseline;gap:8px;margin:2px 0 8px}
.hud-gnum b{font-family:var(--font-display);font-size:36px;font-weight:300;color:var(--hud-gold);line-height:1}
.hud-gnum span{font-family:var(--font-mono);font-size:10.5px;color:var(--hud-mute)}
.hud-bar{display:flex;gap:3px;height:12px}
.hud-bar i{flex:1;border-radius:1px;background:rgba(255,255,255,.07)}
.hud-bar i.on{background:var(--hud-gold)}.hud-bar i.hit{background:#ff8b8b}
.hud-dirs{display:grid;gap:8px}
.hud-dirs label{display:flex;align-items:center;gap:9px}
.hud-dirs input[type=checkbox]{width:14px;height:14px;flex:none;accent-color:rgb(var(--hud-core))}
.hud-dirs input[type=text]{flex:1;min-width:0;min-height:32px;padding:5px 8px;color:var(--hud-text);font:inherit;font-size:12px;background:transparent;border:0;border-bottom:1px solid var(--hud-line);border-radius:0}
.hud-dirs input[type=text]::placeholder{color:var(--hud-dim)}
.hud-dirs input[type=text]:focus{outline:none;border-bottom-color:rgb(var(--hud-core))}
.hud-dirs input.done{text-decoration:line-through;color:var(--hud-dim)}
.hud-stage{position:relative;display:flex;flex-direction:column;align-items:center;justify-content:flex-start;min-width:0}
.hud-status{font-family:var(--font-mono);font-size:9.5px;letter-spacing:1.5px;text-transform:uppercase;color:var(--hud-mute);text-align:center;line-height:1.7}
.hud-status b{font-weight:500;color:var(--hud-text)}
.hud-orb{position:relative;width:100%;flex:1;min-height:380px}
.hud-orb canvas{position:absolute;inset:0;width:100%;height:100%;display:block}
.hud-name{font-family:var(--font-display);font-size:38px;font-weight:300;letter-spacing:.42em;padding-left:.42em;margin-top:6px}
.hud-sub{margin-top:4px;font-family:var(--font-mono);font-size:10.5px;letter-spacing:.8px;color:var(--hud-mute);text-align:center}
.hud-chips{display:flex;gap:8px;margin-top:14px;flex-wrap:wrap;justify-content:center}
.hud-chips span{padding:5px 13px;border-radius:5px;border:1px solid var(--hud-line);font-family:var(--font-mono);font-size:10.5px;letter-spacing:.6px;color:var(--hud-dim)}
.hud-chips span.on{color:var(--hud-text);background:rgba(255,255,255,.08);border-color:rgba(255,255,255,.22)}
.hud-pause{margin-top:10px;background:none;border:0;color:var(--hud-dim);font-family:var(--font-mono);font-size:10px;letter-spacing:.8px;cursor:pointer;text-decoration:underline;text-underline-offset:3px}
.hud-skills{display:grid;grid-template-columns:1fr 1fr;gap:8px}
.hud-skills button,.hud-link,.hud-voice{min-height:44px;padding:8px 10px;border-radius:6px;border:1px solid var(--hud-line);background:rgba(255,255,255,.03);color:var(--hud-text);font:inherit;font-size:12px;font-weight:500;text-align:left;cursor:pointer;display:flex;justify-content:space-between;align-items:center;gap:6px}
.hud-skills button i,.hud-link i{font-style:normal;color:var(--hud-mute)}
.hud-skills button:hover,.hud-link:hover,.hud-voice:hover{border-color:rgba(var(--hud-core),.7);background:rgba(var(--hud-core),.10)}
.hud-link{border:0;background:none;min-height:30px;padding:2px 2px;color:var(--hud-text);font-weight:600}
.hud-voice{justify-content:center;background:rgba(var(--hud-core),.14);border-color:rgba(var(--hud-core),.55)}
.hud-voice[disabled]{opacity:.5;cursor:default}
.hud-dock{display:flex;align-items:center;gap:10px;margin-top:14px;padding:8px 12px;border:1px solid var(--hud-line);border-radius:8px;background:rgba(255,255,255,.03)}
.hud-dock span{color:var(--hud-mute);font-size:14px}
.hud-dock input{flex:1;min-width:0;min-height:34px;background:transparent;border:0;color:var(--hud-text);font:inherit;font-size:13.5px}
.hud-dock input::placeholder{color:var(--hud-dim)}
.hud-dock input:focus{outline:none}
.hud-dock:focus-within{border-color:rgba(var(--hud-core),.7)}
.hud-dock button{min-height:32px;padding:4px 16px;border-radius:6px;border:1px solid rgba(var(--hud-core),.55);background:rgba(var(--hud-core),.16);color:var(--hud-text);font-weight:600;font-size:12px;cursor:pointer}
@media(max-width:1100px){
  .hud-grid{grid-template-columns:1fr 1fr;min-height:0}
  .hud-stage{grid-column:1/-1;order:-1}
  .hud-orb{min-height:340px}
}
@media(max-width:640px){
  .td-hud{padding:16px 14px 14px}
  .hud-grid{grid-template-columns:1fr}
  .hud-orb{min-height:300px}
  .hud-name{font-size:28px}
  .hud-clock b{font-size:22px}
}
.td-skill{margin-top:0}
.td-skill[hidden]{display:none}
.sk-head{display:flex;justify-content:space-between;align-items:flex-start;gap:12px;margin-bottom:12px}
.sk-head h2{font-family:var(--font-display);font-size:22px;font-weight:700}
.sk-x{min-height:34px;padding:4px 14px;border-radius:999px;border:1px solid var(--line);background:transparent;color:var(--muted);cursor:pointer;font:inherit;font-size:12px}
.sk-grid{display:grid;grid-template-columns:1fr 1fr;gap:12px;margin-top:10px}
.sk-grid label{display:grid;gap:5px;font-size:11px;color:var(--muted);letter-spacing:.3px}
.sk-grid .wide,.sk-grid .sk-checks{grid-column:1/-1}
.sk-grid input[type=text],.sk-grid input[type=number],.sk-grid select,.sk-grid textarea{width:100%;min-height:40px;padding:8px 10px;color:var(--text);font:inherit;font-size:13px;background:var(--glass-ctl,var(--panel2));border:1px solid var(--glass-ctl-line,var(--line));border-radius:12px}
.sk-grid textarea{min-height:76px;resize:vertical}
.sk-checks{display:flex;gap:16px;flex-wrap:wrap}
.sk-checks label{display:flex;align-items:center;gap:7px;font-size:12.5px;color:var(--text)}
.sk-result{margin:14px 0 4px;padding:12px 14px;border-radius:14px;border:1px solid var(--line);font-size:13px;line-height:1.55}
.sk-result.ok{border-color:rgba(60,190,120,.5);background:rgba(60,190,120,.08)}
.sk-result.no{border-color:rgba(213,161,80,.5);background:rgba(213,161,80,.08)}
.sk-result ul{margin:6px 0 0 18px}
.sk-flags{margin:8px 0 0 18px;display:grid;gap:5px;font-size:13px;line-height:1.5}
.sk-table{width:100%;border-collapse:collapse;margin-top:6px;font-size:12.5px}
.sk-table th,.sk-table td{text-align:left;padding:6px 8px;border-bottom:1px solid var(--line2)}
.sk-table th{font-family:var(--font-mono);font-size:10px;letter-spacing:1px;text-transform:uppercase;color:var(--muted2);font-weight:600}
@media(max-width:640px){.sk-grid{grid-template-columns:1fr}}
@media(prefers-reduced-motion:reduce){.td-flash{animation:none}}
.tab-btn[data-page="today"]{--icon:url('data:image/svg+xml,%3Csvg xmlns=%22http://www.w3.org/2000/svg%22 viewBox=%220 0 24 24%22 fill=%22none%22 stroke=%22%23000%22 stroke-width=%222%22 stroke-linecap=%22round%22 stroke-linejoin=%22round%22%3E%3Ccircle cx=%2212%22 cy=%2212%22 r=%224%22/%3E%3Cpath d=%22M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4%22/%3E%3C/svg%3E')}
'''

TODAY_JS = '''
// ════════ TODAY PAGE (reads existing endpoints only) ════════
// var, not const: the page's existing 1s clock may call tdTick before this script block has run.
var TD_BLOCKS = [
  {s:0,   e:480,  n:'Before prep',            f:'Quiet. Nothing to do yet.'},
  {s:480, e:570,  n:'Prep',                   f:'Check the news and red folders, the overnight and previous-day levels, and the higher-timeframe bias. Decide the day type.'},
  {s:570, e:600,  n:'Open, waiting for 10:00', f:'Mark your levels. Do not force a trade; the 10:00 line prints at the top of the hour.'},
  {s:600, e:660,  n:'10 AM window',           f:'Price goes one side, then back across the line? Wait for the retest and the second rejection. Stop at a protected level.'},
  {s:660, e:720,  n:'Late morning',           f:'IFVG or OTE only if liquidity was swept and delivery is clear. Know what protects the stop before you click.'},
  {s:720, e:1440, n:'Done for the day',       f:'Log your trades below and write what you would do differently.'}
];
function tdEsc(s) { return String(s == null ? '' : s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;'); }
function tdNy() {
  const p = new Intl.DateTimeFormat('en-US', {timeZone:'America/New_York', hour12:false, year:'numeric', month:'2-digit', day:'2-digit', hour:'2-digit', minute:'2-digit', second:'2-digit', weekday:'long'}).formatToParts(new Date());
  const g = t => (p.find(x => x.type === t) || {}).value || '';
  const hh = parseInt(g('hour'), 10) % 24;
  return {date: g('year') + '-' + g('month') + '-' + g('day'), hh: hh, mm: parseInt(g('minute'), 10), ss: g('second'), weekday: g('weekday'), mod: hh * 60 + parseInt(g('minute'), 10)};
}
function tdFmt(m) { const h = Math.floor(m / 60) % 24, mi = m % 60; return (h < 10 ? '0' : '') + h + ':' + (mi < 10 ? '0' : '') + mi; }
function tdTick() {
  if (typeof TD_BLOCKS === 'undefined' || !TD_BLOCKS) return;
  if (typeof tdVoiceSync === 'function') tdVoiceSync();
  const n = tdNy();
  setHtml('tdClock', tdFmt(n.mod) + '<i>:' + n.ss + '</i>');
  const weekend = n.weekday === 'Saturday' || n.weekday === 'Sunday';
  setText('tdDate', n.weekday + ' ' + n.date);
  let cur = TD_BLOCKS.find(b => n.mod >= b.s && n.mod < b.e) || TD_BLOCKS[0];
  if (weekend) {
    setText('tdNowTitle', 'Weekend');
    setText('tdNowSub', 'Markets are closed. A good time to review last week and log anything you have not logged.');
    { const e = document.getElementById('tdNowNext'); if (e) e.textContent = ''; }
  } else {
    setText('tdNowTitle', cur.n);
    setText('tdNowSub', cur.f);
    const nx = TD_BLOCKS.find(b => b.s >= cur.e);
    { const e = document.getElementById('tdNowNext'); if (e) e.textContent = nx ? ('Next: ' + nx.n + ' at ' + tdFmt(nx.s) + ' ET, in ' + Math.max(0, nx.s - n.mod) + ' min') : ''; }
  }
  const tl = document.getElementById('tdTimeline');
  if (tl) {
    const html = TD_BLOCKS.slice(1).map(b => {
      const cls = weekend ? '' : (n.mod >= b.s && n.mod < b.e ? 'now' : (n.mod >= b.e ? 'past' : ''));
      const end = b.e >= 1440 ? 'close' : tdFmt(b.e);
      return '<li class="' + cls + '"><div class="tt">' + tdFmt(b.s) + ' to ' + end + '<small>ET</small></div><div><div class="tn">' + tdEsc(b.n) + '</div><div class="tf">' + tdEsc(b.f) + '</div></div></li>';
    }).join('');
    if (tl.innerHTML !== html) tl.innerHTML = html;
  }
}
async function tdJson(url) {
  const r = await fetch(url);
  if (!r.ok) throw new Error(url + ' ' + r.status);
  return r.json();
}
function tdMoney(v) {
  const n = Number(v);
  if (!isFinite(n)) return 'n/a';
  return (n < 0 ? '-$' : '$') + Math.abs(n).toLocaleString('en-US', {maximumFractionDigits: 0});
}
function tdBotCard(res) {
  if (!res || res.status === 'error') return '<span class="td-dim">The scoreboard could not be reached right now.</span>';
  const b = res.bot;
  if (res.status !== 'ok' || !b) return '<span class="td-dim">No report yet. The shadow bot on your computer has not sent anything to this page, so no numbers are shown.</span>';
  const row = (k, v) => '<div class="td-row"><b>' + tdEsc(k) + '</b><span>' + v + '</span></div>';
  const health = (b.collector_alive ? 'Collector up' : 'Collector DOWN') + ', ' + (b.gateway_ok ? 'IB Gateway up' : 'IB Gateway DOWN');
  const room = Number(b.balance) - Number(b.floor);
  const toTarget = Number(b.target) - Number(b.balance);
  const rows = [];
  if (b.stale) rows.push('<div class="td-row"><b>Warning</b><span>Last report is more than 20 minutes old. Treat these numbers as out of date.</span></div>');
  rows.push(row('Combine', 'No. ' + tdEsc(b.combine_number) + ', ' + tdEsc(String(b.combine_status).replace('_', ' ').toLowerCase())));
  rows.push(row('Balance', tdMoney(b.balance) + ' (floor ' + tdMoney(b.floor) + ', ' + tdMoney(room) + ' of room)'));
  rows.push(row('Target', tdMoney(b.target) + ' (' + tdMoney(toTarget) + ' to go)'));
  rows.push(row('Today', tdMoney(b.session_pnl) + ' over ' + tdEsc(b.today_trades) + ' trades'));
  rows.push(row('Best day', tdMoney(b.best_day) + ' of the ' + tdMoney(b.consistency_cap) + ' consistency cap'));
  rows.push(row('Days', tdEsc(b.trading_days) + ' trading days'));
  rows.push(row('Health', tdEsc(health) + (b.next_roll ? ', next roll ' + tdEsc(b.next_roll) : '')));
  rows.push(row('Data', tdEsc(b.data_mode) + ', replay agreement ' + tdEsc(b.replay_agreement) + ', as of ' + tdEsc(b.as_of)));
  return rows.join('');
}
function tdBrief(b) {
  if (!b || b.error) return '<span class="td-dim">The morning brief is not available right now.</span>';
  const rows = [['Thesis', b.thesis || b.thesis_state], ['Draw', b.liquidity_draw], ['Participation', b.participation], ['Macro', b.macro_risk], ['Watch', b.key_question]];
  const out = rows.filter(r => r[1]).map(r => '<div class="td-row"><b>' + tdEsc(r[0]) + '</b><span>' + tdEsc(r[1]) + '</span></div>').join('');
  return out || '<span class="td-dim">The brief is empty so far today.</span>';
}
const TD_TIER_A = /CPI|PPI|NFP|NON-?FARM|FOMC|FED FUNDS|FEDERAL FUNDS|INTEREST RATE|PAYROLL/i;
function tdEvents(cal, today) {
  if (!cal || !Array.isArray(cal.items)) return {html: '<span class="td-dim">The news calendar is not available. Check it by hand before the open.</span>', day: null};
  const items = cal.items.filter(i => String(i.time_et || '').slice(0, 10) === today)
    .sort((a, b) => String(a.time_et).localeCompare(String(b.time_et)));
  const high = items.filter(i => i.importance === 'high');
  if (!items.length) return {html: '<span class="td-dim">Nothing on the calendar for today.</span>', day: {title: 'Normal day', text: 'No scheduled news found. Your usual routine applies.'}};
  const hhmm = i => { const t = String(i.time_et).slice(11, 16); return t && t !== '00:00' ? t : 'all day'; };
  const html = high.map(i => '<div class="td-ev high"><time>' + tdEsc(hhmm(i)) + '</time><span>' + tdEsc(i.title) + '</span><i>HIGH</i></div>').join('')
    + (items.length > high.length ? '<div class="td-dim td-ev">' + (items.length - high.length) + ' lower-impact item(s) not shown</div>' : '')
    || '<span class="td-dim">No high-impact news today.</span>';
  let day = {title: 'Normal day', text: 'No high-impact news today. Your usual routine applies.'};
  if (high.length) {
    const tierA = high.filter(i => TD_TIER_A.test(String(i.title)));
    const early = high.filter(i => { const t = hhmm(i); return t !== 'all day' && t < '10:00'; });
    if (tierA.length) day = {title: 'Heavy news day', text: tierA.map(i => i.title + ' at ' + hhmm(i)).join(', ') + '. Your rule: skip the 10 AM or switch to a different model, depending on the news. Your call.'};
    else if (early.length) day = {title: 'News before 10:00', text: early.map(i => i.title + ' at ' + hhmm(i)).join(', ') + '. Wait for the release to settle before you trust the 10 AM line.'};
    else day = {title: 'News later today', text: high.map(i => i.title + ' at ' + hhmm(i)).join(', ') + '. Plan around it.'};
  }
  return {html: html, day: day};
}
function tdLimits() {
  const get = (k) => { try { return localStorage.getItem(k); } catch (e) { return null; } };
  const num = (v) => (v === null || v === '' || isNaN(Number(v))) ? null : Number(v);
  return {loss: num(get('td_lim_loss')) === null ? 2 : num(get('td_lim_loss')), trades: num(get('td_lim_trades')), usd: num(get('td_lim_usd'))};
}
function tdSaveLimit(key, v) { try { localStorage.setItem(key, v); } catch (e) { /* storage blocked: limit just won't persist */ } tdGuardRender(window._tdTodayTrades || []); }
function tdGuardRender(trades) {
  const lim = tdLimits();
  const losses = trades.filter(t => t.outcome === 'LOSS').length;
  const pnl = trades.reduce((s, t) => s + (Number(t.realized_pnl) || 0), 0);
  let state = 'Within your limits', cls = 'ok';
  if ((lim.loss !== null && lim.loss > 0 && losses >= lim.loss) || (lim.usd !== null && lim.usd > 0 && pnl <= -lim.usd) || (lim.trades !== null && lim.trades > 0 && trades.length >= lim.trades)) {
    state = 'Limit reached. You said you are done.'; cls = 'stop';
  } else if ((lim.loss !== null && lim.loss > 1 && losses === lim.loss - 1) || (lim.trades !== null && lim.trades > 1 && trades.length === lim.trades - 1)) {
    state = 'One step from a limit'; cls = 'warn';
  }
  const el = document.getElementById('tdGuardState');
  if (el) { el.textContent = state; el.className = 'td-guard-state ' + cls; }
  _tdGuard = {state: state, cls: cls};
  tdHomeRender(trades, state, cls);
  const sign = pnl > 0 ? '+' : '';
  setHtml('tdGuardStats', '<div>Trades<b>' + trades.length + '</b></div><div>Losses<b>' + losses + '</b></div><div>P&amp;L<b>' + sign + pnl.toFixed(2) + '</b></div>');
}
// No timers of its own: tdTick rides the existing 1s dashClock, tdMaybeRefresh the existing 30s refresh().
var _tdLastLoad = 0;
function tdMaybeRefresh() { if (_tdLastLoad && Date.now() - _tdLastLoad >= 300000) refreshToday(); }
async function refreshToday() {
  _tdLastLoad = Date.now();
  tdSetState('working');
  const n = tdNy();
  tdTick();
  const lim = tdLimits();
  const setVal = (id, v) => { const e = document.getElementById(id); if (e && document.activeElement !== e) e.value = v === null ? '' : v; };
  setVal('tdLimLoss', lim.loss); setVal('tdLimTrades', lim.trades); setVal('tdLimUsd', lim.usd);
  const [brief, cal, jr, bot] = await Promise.all([
    tdJson('/morning-brief').catch(() => null),
    tdJson('/market/calendar?days=1').catch(() => null),
    tdJson('/journal/data').catch(() => null),
    tdJson('/bot/status').catch(() => ({status: 'error'}))
  ]);
  setHtml('tdBotBody', tdBotCard(bot));
  window._tdBrief = brief; window._tdCal = cal;
  setHtml('tdBriefBody', tdBrief(brief));
  const ev = tdEvents(cal, n.date);
  setHtml('tdEvents', ev.html);
  window._tdDay = ev.day;
  const dt = document.getElementById('tdDayType');
  if (dt) {
    if (ev.day) { dt.hidden = false; dt.innerHTML = '<b>Suggested day type: ' + tdEsc(ev.day.title) + '</b>' + tdEsc(ev.day.text); }
    else { dt.hidden = true; }
  }
  if (jr && Array.isArray(jr.personal_trades)) {
    window._tdAllTrades = jr.personal_trades.filter(t => String(t.trade_mode || 'LIVE').toUpperCase() === 'LIVE' && ['WIN', 'LOSS', 'BREAKEVEN', 'EOD_CLOSE'].indexOf(t.outcome) >= 0);
    window._tdTodayTrades = jr.personal_trades.filter(t => String(t.trade_mode || 'LIVE').toUpperCase() === 'LIVE'
      && String(t.trade_date || '').slice(0, 10) === n.date && ['WIN', 'LOSS', 'BREAKEVEN', 'EOD_CLOSE'].indexOf(t.outcome) >= 0);
    tdGuardRender(window._tdTodayTrades);
  } else {
    setText('tdGuardState', 'Journal not available');
    setText('tdVPnl', '—'); setText('tdVSub', 'Journal not available'); setText('tdMPnl', '—'); setText('tdMSub', 'Journal not available');
  }
  tdHomeMarket();
  tdSetState((brief || cal || jr) ? 'idle' : 'error');
  tdStatusLine({journal: !!jr, brief: !!brief, news: !!cal});
  tdNetStart();
  tdNetPulse();
}
function tdMoney(n) { return (n > 0 ? '+' : (n < 0 ? '-' : '')) + '$' + Math.abs(n).toFixed(2); }
function tdSetState(st, ok) {
  _tdNet.state = st;
  document.querySelectorAll('#tdChips span').forEach(c => c.classList.toggle('on', c.dataset.s === st));
  const sub = document.getElementById('tdOrbSub');
  if (!sub) return;
  if (st === 'working') { sub.textContent = 'Working · reading your data'; return; }
  if (st === 'error') { sub.textContent = 'Error · could not load your data'; return; }
  sub.textContent = 'Ready · idle · ' + tdFmt(tdNy().mod) + ' ET';
}
function tdStatusLine(p) {
  const f = (name, good) => '<b>' + name + '</b> ' + (good ? 'connected' : 'unavailable');
  setHtml('tdStatus', '· Core · ' + (_tdNet.state === 'working' ? 'working' : (_tdNet.state === 'error' ? 'error' : 'idle')) + ' &nbsp; · ' + f('Journal', p.journal) + ' &nbsp; · ' + f('Brief', p.brief) + ' &nbsp; · ' + f('Calendar', p.news));
}
function tdSpark(vals) {
  if (!vals || vals.length < 2) return '<svg viewBox="0 0 100 24" preserveAspectRatio="none"><line class="flat" x1="0" y1="12" x2="100" y2="12"></line></svg>';
  const mn = Math.min.apply(null, vals), mx = Math.max.apply(null, vals), r = (mx - mn) || 1;
  const pts = vals.map((v, i) => (i * 100 / (vals.length - 1)).toFixed(1) + ',' + (22 - (v - mn) * 20 / r).toFixed(1)).join(' ');
  return '<svg viewBox="0 0 100 24" preserveAspectRatio="none"><polyline points="' + pts + '"></polyline></svg>';
}
function tdHomeRender(trades, state, cls) {
  const pnl = trades.reduce((s, t) => s + (Number(t.realized_pnl) || 0), 0);
  const big = document.getElementById('tdVPnl');
  if (big) { big.textContent = tdMoney(pnl); big.className = 'hud-big ' + (pnl > 0 ? 'up' : (pnl < 0 ? 'down' : '')); }
  const losses = trades.filter(t => t.outcome === 'LOSS').length;
  setText('tdVSub', trades.length + (trades.length === 1 ? ' trade' : ' trades') + ' · ' + losses + (losses === 1 ? ' loss' : ' losses'));
  let run = 0; const seq = [0].concat(trades.map(t => (run += (Number(t.realized_pnl) || 0))));
  setHtml('tdSpToday', tdSpark(seq));
  const g = document.getElementById('tdVGuard');
  if (g) { g.textContent = state; g.className = 'hud-s ' + cls; }
  const lim = tdLimits();
  setText('tdGaugeNum', String(losses));
  setText('tdGaugeOf', lim.loss > 0 ? ('of ' + lim.loss + ' allowed') : 'no loss limit set');
  const bar = document.getElementById('tdGaugeBar');
  if (bar) {
    const n = lim.loss > 0 ? Math.min(lim.loss, 12) : 6;
    let h = '';
    for (let i = 0; i < n; i++) h += '<i class="' + (i < losses ? (lim.loss > 0 && losses >= lim.loss ? 'hit' : 'on') : '') + '"></i>';
    bar.innerHTML = h;
  }
  const ym = tdNy().date.slice(0, 7);
  const mt = (window._tdAllTrades || []).filter(t => String(t.trade_date || '').slice(0, 7) === ym);
  const mp = mt.reduce((s, t) => s + (Number(t.realized_pnl) || 0), 0);
  const wins = mt.filter(t => Number(t.realized_pnl) > 0).length, lost = mt.filter(t => Number(t.realized_pnl) < 0).length;
  const days = {};
  mt.forEach(t => { const d = String(t.trade_date).slice(0, 10); days[d] = (days[d] || 0) + (Number(t.realized_pnl) || 0); });
  const keys = Object.keys(days).sort(); const dv = keys.map(k => days[k]);
  let acc = 0; const mseq = [0].concat(dv.map(v => (acc += v)));
  setHtml('tdSpMonth', tdSpark(mseq));
  const mb = document.getElementById('tdMPnl');
  if (mb) { mb.textContent = tdMoney(mp); mb.className = 'hud-big ' + (mp > 0 ? 'up' : (mp < 0 ? 'down' : '')); }
  if (!mt.length) { setText('tdMSub', 'No closed live trades this month'); return; }
  const wr = (wins + lost) ? Math.round(100 * wins / (wins + lost)) : null;
  setText('tdMSub', wins + 'W · ' + lost + 'L' + (wr === null ? '' : ' · ' + wr + '% win rate') + ' · best day ' + tdMoney(Math.max.apply(null, dv)) + ' · worst ' + tdMoney(Math.min.apply(null, dv)));
}
function tdHomeMarket() {
  const el = document.getElementById('tdMarket');
  if (!el || typeof getSymbolData !== 'function') return;
  try {
    const dd = (typeof _lastDashData !== 'undefined' && _lastDashData) ? _lastDashData : null;
    if (!dd) return;
    const html = ['NQ', 'ES', 'VIX'].map(sym => {
      const d = getSymbolData(sym, dd);
      const arrow = d.dir === 'up' ? '▲ ' : (d.dir === 'down' ? '▼ ' : '');
      return '<div><span>' + sym + '</span><b>' + tdEsc(d.val || '—') + '</b><em class="' + (d.dir || '') + '">' + tdEsc(d.pct ? arrow + d.pct : '—') + '</em></div>';
    }).join('');
    if (el.innerHTML !== html) el.innerHTML = html;
  } catch (e) { /* market vitals are optional */ }
}
function tdDirKey() { return 'td_dirs_' + tdNy().date; }
function tdDirLoad() {
  let d = null;
  try {
    d = JSON.parse(localStorage.getItem(tdDirKey()) || 'null');
    for (let i = localStorage.length - 1; i >= 0; i--) { const k = localStorage.key(i); if (k && k.indexOf('td_dirs_') === 0 && k !== tdDirKey()) localStorage.removeItem(k); }
  } catch (e) { d = null; }
  for (let i = 0; i < 3; i++) {
    const t = document.getElementById('tdDirT' + i), c = document.getElementById('tdDirC' + i);
    if (!t || !c) continue;
    const it = (d && d[i]) || {t: '', c: false};
    if (document.activeElement !== t) t.value = it.t || '';
    c.checked = !!it.c; t.classList.toggle('done', !!it.c);
  }
}
function tdDirSave() {
  const d = [0, 1, 2].map(i => ({t: (document.getElementById('tdDirT' + i) || {}).value || '', c: !!(document.getElementById('tdDirC' + i) || {}).checked}));
  try { localStorage.setItem(tdDirKey(), JSON.stringify(d)); } catch (e) { /* storage blocked: priorities just won't persist */ }
  [0, 1, 2].forEach(i => { const t = document.getElementById('tdDirT' + i); if (t) t.classList.toggle('done', d[i].c); });
}
function tdGo(page) { const b = document.querySelector('.tab-btn[data-page="' + page + '"]'); if (b) b.click(); }
function tdJump(id, focusId) {
  const el = document.getElementById(id);
  if (!el) return;
  el.scrollIntoView({behavior: 'smooth', block: 'start'});
  el.classList.remove('td-flash'); void el.offsetWidth; el.classList.add('td-flash');
  if (focusId) { const f = document.getElementById(focusId); if (f) setTimeout(() => f.focus({preventScroll: true}), 450); }
}
function tdAsk(prefill, send) {
  tdGo('assistant');
  setTimeout(() => {
    const i = document.getElementById('assistantInput');
    if (!i) return;
    if (prefill) i.value = prefill;
    i.focus();
    if (send && prefill) { const b = document.getElementById('assistantSend'); if (b) b.click(); }
  }, 150);
}
function tdVoiceSync() {
  const m = document.getElementById('voiceMic'), b = document.getElementById('tdVoice');
  if (!b) return;
  const off = !m || m.disabled;
  b.disabled = off;
  setText('tdVoiceNote', off ? ((m && m.title) || 'Voice is not available') : 'Ctrl+Shift+Space also works');
}
var _tdNet = {run: false, paused: false, state: 'idle', pulse: 0, pts: null, edges: null, ang: 0, last: 0};
function tdNetBuild() {
  const N = 520, P = [], E = [];
  for (let i = 0; i < N; i++) {
    const th = 2 * Math.PI * Math.random(), ph = Math.acos(2 * Math.random() - 1), r = Math.pow(Math.random(), 1.25);
    P.push({x: r * Math.sin(ph) * Math.cos(th), y: r * Math.sin(ph) * Math.sin(th), z: r * Math.cos(ph), b: Math.random() < 0.12 ? 1 : 0.3 + Math.random() * 0.4});
  }
  for (let i = 0; i < N; i++) {
    const d = [];
    for (let j = 0; j < N; j++) { if (j === i) continue; const dx = P[i].x - P[j].x, dy = P[i].y - P[j].y, dz = P[i].z - P[j].z; d.push([dx * dx + dy * dy + dz * dz, j]); }
    d.sort((a, b) => a[0] - b[0]);
    for (let k = 0; k < 3; k++) if (d[k][0] < 0.05) E.push([i, d[k][1]]);
  }
  _tdNet.pts = P; _tdNet.edges = E;
}
function tdNetFrame(ts) {
  const n = _tdNet, c = document.getElementById('tdCoreCanvas'), page = document.getElementById('page-today');
  if (!c || !page || !page.classList.contains('active') || document.hidden) { n.run = false; return; }
  const dpr = Math.min(window.devicePixelRatio || 1, 2), rc = c.getBoundingClientRect();
  const w = Math.max(1, Math.round(rc.width * dpr)), h = Math.max(1, Math.round(rc.height * dpr));
  if (c.width !== w || c.height !== h) { c.width = w; c.height = h; }
  const g = c.getContext('2d');
  if (!g) { n.run = false; return; }
  const dt = n.last ? Math.min(0.05, (ts - n.last) / 1000) : 0; n.last = ts;
  const speed = n.paused ? 0 : (n.state === 'working' ? 0.55 : (n.state === 'error' ? 0.05 : 0.12));
  n.ang += dt * speed; n.pulse = Math.max(0, n.pulse - dt * 0.8);
  g.clearRect(0, 0, w, h);
  const cx = w / 2, cy = h / 2, R = Math.min(w, h) * 0.42;
  const ca = Math.cos(n.ang), sa = Math.sin(n.ang), ct = Math.cos(0.35), st = Math.sin(0.35);
  const col = n.state === 'error' ? '255,110,110' : '170,120,255';
  const q = n.pts.map(p => {
    const x1 = p.x * ca + p.z * sa, z1 = -p.x * sa + p.z * ca, y1 = p.y * ct - z1 * st, z2 = p.y * st + z1 * ct, k = 1 / (1 - z2 * 0.35);
    return {x: cx + x1 * R * k, y: cy + y1 * R * k, d: (z2 + 1) / 2, b: p.b};
  });
  const gl = g.createRadialGradient(cx, cy, 0, cx, cy, R * 1.05);
  gl.addColorStop(0, 'rgba(' + col + ',' + (0.16 + n.pulse * 0.1).toFixed(3) + ')'); gl.addColorStop(1, 'rgba(' + col + ',0)');
  g.fillStyle = gl; g.fillRect(0, 0, w, h);
  g.lineWidth = Math.max(1, dpr * 0.6);
  n.edges.forEach(e => {
    const a = q[e[0]], b = q[e[1]];
    g.strokeStyle = 'rgba(' + col + ',' + ((0.05 + 0.2 * (a.d + b.d) / 2) * (1 + n.pulse)).toFixed(3) + ')';
    g.beginPath(); g.moveTo(a.x, a.y); g.lineTo(b.x, b.y); g.stroke();
  });
  q.forEach(p => {
    const r = (0.7 + 1.9 * p.b * (0.4 + p.d)) * dpr;
    g.fillStyle = p.b >= 1 ? 'rgba(255,255,255,' + (0.55 + 0.4 * p.d).toFixed(2) + ')' : 'rgba(' + col + ',' + Math.min(1, (0.25 + 0.6 * p.d + n.pulse * 0.3)).toFixed(2) + ')';
    g.beginPath(); g.arc(p.x, p.y, r, 0, 6.2832); g.fill();
  });
  if (n.paused) { n.run = false; return; }
  requestAnimationFrame(tdNetFrame);
}
function tdNetStart() {
  if (_tdNet.run) return;
  if (!_tdNet.pts) tdNetBuild();
  _tdNet.run = true; _tdNet.last = 0;
  requestAnimationFrame(tdNetFrame);
}
function tdNetPulse() { _tdNet.pulse = 0.8; }
// ════════ SKILLS: each button runs something on data the page already has ════════
var _tdSkill = '';
var _tdGuard = {state: '', cls: ''};
var TD_NL = String.fromCharCode(10);
async function tdPost(path, body) {
  const r = await fetch(path, {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(body)});
  const j = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(j.detail || ('Save failed (' + r.status + ')'));
  return j;
}
async function tdWorkspace(section, recId) {
  try { const j = await tdJson('/journal/workspace'); const a = (j && j[section]) || []; return a.find(x => String(x.id) === recId) || null; } catch (e) { return null; }
}
function tdHighEvents() {
  const cal = window._tdCal, d = tdNy().date;
  if (!cal || !Array.isArray(cal.items)) return null;
  return cal.items.filter(i => i.importance === 'high' && String(i.time_et || '').slice(0, 10) === d)
    .sort((a, b) => String(a.time_et).localeCompare(String(b.time_et)))
    .map(i => String(i.time_et).slice(11, 16) + ' ' + i.title);
}
function tdLimStop() { try { const v = Number(localStorage.getItem('td_lim_stop')); return v > 0 ? v : 60; } catch (e) { return 60; } }
function tdSkillOpen(kind) {
  const p = document.getElementById('tdSkillPanel'), b = document.getElementById('tdSkillBody');
  if (!p || !b) return;
  _tdSkill = kind;
  const build = {plan: tdPlanOpen, check: tdCheckOpen, review: tdReviewOpen, eod: tdEodOpen}[kind];
  if (!build) return;
  p.hidden = false;
  b.innerHTML = '<div class="td-dim">Working…</div>';
  tdSetState('working');
  Promise.resolve(build()).then(() => { tdSetState('idle'); tdJump('tdSkillPanel'); })
    .catch(() => { b.innerHTML = '<div class="td-msg err">Could not build this one. Your data is unchanged.</div>'; tdSetState('error'); });
}
function tdSkillClose() { const p = document.getElementById('tdSkillPanel'); if (p) p.hidden = true; _tdSkill = ''; }
function tdSkillShell(title, sub, inner) {
  return '<div class="sk-head"><div><div class="td-label">' + tdEsc(sub) + '</div><h2>' + tdEsc(title) + '</h2></div><button type="button" class="sk-x" id="tdSkillX" aria-label="Close">Close</button></div>' + inner;
}
function tdField(id, label, val, kind, wide) {
  const w = wide ? ' wide' : '';
  if (kind === 'area') return '<label class="' + w + '">' + tdEsc(label) + '<textarea id="' + id + '" rows="3">' + tdEsc(val) + '</textarea></label>';
  return '<label class="' + w + '">' + tdEsc(label) + '<input id="' + id + '" type="text" value="' + tdEsc(val) + '"></label>';
}
function tdV(id) { return ((document.getElementById(id) || {}).value || '').trim(); }

// ---- Plan today: builds a plan from the brief, news and your limits; saves to Journal > Plans
async function tdPlanOpen() {
  const n = tdNy(), rid = 'td-plan-' + n.date, old = await tdWorkspace('plans', rid);
  const brief = window._tdBrief || {}, ev = tdHighEvents(), lim = tdLimits(), day = window._tdDay;
  const bias = (old && old.bias) || [brief.thesis_state, brief.thesis].filter(Boolean).join(': ');
  const events = (old && old.events) || (ev === null ? 'Calendar not available. Check it by hand.' : (ev.length ? ev.join(TD_NL) : 'No high-impact news today.'));
  const game = (old && old.game_plan) || ((day ? day.title + '. ' + day.text + TD_NL : '') + 'Take a setup only if liquidity was swept, delivery is clear and I know what protects the stop. 10 AM reversal, IFVG or OTE only.');
  const risk = (old && old.risk_limit) || ('Stop after ' + (lim.loss > 0 ? lim.loss : 'my') + ' losses.' + (lim.usd ? ' Daily loss $' + lim.usd + '.' : '') + (lim.trades ? ' Max ' + lim.trades + ' trades.' : ''));
  const inner = '<div class="sk-grid">' + tdField('tdPlBias', 'Bias', bias, 'text', true) + tdField('tdPlEvents', 'News today (ET)', events, 'area') + tdField('tdPlLevels', 'Key levels (overnight, previous day, higher-timeframe gaps)', (old && old.levels) || '', 'area')
    + tdField('tdPlGame', 'Game plan', game, 'area') + tdField('tdPlInval', 'What proves me wrong today', (old && old.invalidation) || '', 'area') + tdField('tdPlRisk', 'Risk limit', risk, 'text', true) + '</div>'
    + '<div class="td-actions"><button type="button" id="tdPlSave">' + (old ? 'Update plan' : 'Save to Journal plans') + '</button><span class="td-msg" id="tdPlMsg">' + (old ? 'Loaded your saved plan for today.' : 'Prefilled from the brief, the news and your limits. Edit anything.') + '</span></div>';
  document.getElementById('tdSkillBody').innerHTML = tdSkillShell('Plan today', 'Skill · saved to Journal > Plans', inner);
}
async function tdPlanSave() {
  const n = tdNy(), m = document.getElementById('tdPlMsg');
  try {
    await tdPost('/journal/workspace/plans', {id: 'td-plan-' + n.date, date: n.date, book: 'LIVE', bias: tdV('tdPlBias'), events: tdV('tdPlEvents'), levels: tdV('tdPlLevels'), game_plan: tdV('tdPlGame'), invalidation: tdV('tdPlInval'), risk_limit: tdV('tdPlRisk')});
    m.textContent = 'Saved. It is now in your Journal under Plans.'; m.className = 'td-msg ok';
  } catch (e) { m.textContent = String(e.message || e); m.className = 'td-msg err'; }
}

// ---- Pre-trade check: your three questions plus your own rules. Advisory only, never blocks.
function tdCheckOpen() {
  const ev = tdHighEvents();
  const inner = '<div class="sk-grid">' + tdField('tdPcQ1', 'Why does price want to go here?', '', 'area') + tdField('tdPcQ2', 'What protects my stop?', '', 'area') + tdField('tdPcQ3', 'If I am stopped, why?', '', 'area')
    + '<div class="sk-checks"><label><input type="checkbox" id="tdPcC0"> Liquidity was swept</label><label><input type="checkbox" id="tdPcC1"> Not against the higher timeframe</label><label><input type="checkbox" id="tdPcC2"> Stop is beyond real structure</label><label><input type="checkbox" id="tdPcC3"> Target is real liquidity</label></div>'
    + '<label>Stop size (points)<input id="tdPcStop" type="number" min="0" step="0.25"></label><label>My maximum stop (points)<input id="tdPcMax" type="number" min="1" step="1" value="' + tdLimStop() + '"></label></div>'
    + '<div class="sk-result" id="tdPcResult"></div><div class="td-actions"><button type="button" id="tdPcCopy">Copy into trade log</button><span class="td-msg">Advisory only. It never blocks a trade.</span></div>'
    + '<div class="td-note">Today: ' + tdEsc(_tdGuard.state || 'journal not loaded') + (ev && ev.length ? ' · High-impact news: ' + tdEsc(ev.join(', ')) : '') + '</div>';
  document.getElementById('tdSkillBody').innerHTML = tdSkillShell('Pre-trade check', 'Skill · before you click', inner);
  tdCheckEval();
}
function tdCheckEval() {
  const el = document.getElementById('tdPcResult');
  if (!el) return;
  const miss = [];
  ['tdPcQ1:Why price wants to go there', 'tdPcQ2:What protects the stop', 'tdPcQ3:Why I would be stopped'].forEach(p => { const a = p.split(':'); if (tdV(a[0]).length < 8) miss.push(a[1] + ' is not answered'); });
  ['Liquidity sweep', 'Higher-timeframe alignment', 'Protected stop', 'Real-liquidity target'].forEach((t, i) => { if (!(document.getElementById('tdPcC' + i) || {}).checked) miss.push(t + ' not confirmed'); });
  const st = Number(tdV('tdPcStop')), mx = Number(tdV('tdPcMax'));
  if (!(st > 0)) miss.push('Stop size not entered'); else if (mx > 0 && st > mx) miss.push('Stop is ' + st + ' pts, over your ' + mx + ' pt maximum');
  if (_tdGuard.cls === 'stop') miss.push('You hit your own limit today: ' + _tdGuard.state);
  if (mx > 0) { try { localStorage.setItem('td_lim_stop', String(mx)); } catch (e) { /* not persisted */ } }
  el.className = 'sk-result ' + (miss.length ? 'no' : 'ok');
  el.innerHTML = miss.length ? ('<b>Not ready</b><ul>' + miss.map(m => '<li>' + tdEsc(m) + '</li>').join('') + '</ul>') : '<b>Ready by your own rules.</b> That is not a prediction. It means you can answer your three questions.';
}
function tdCheckCopy() {
  const t = 'Why price wants to go here: ' + tdV('tdPcQ1') + TD_NL + 'What protects my stop: ' + tdV('tdPcQ2') + TD_NL + 'If stopped, why: ' + tdV('tdPcQ3');
  const n = document.getElementById('tdNotes'), s = document.getElementById('tdTicker');
  if (n) n.value = t;
  tdJump('tdAdd', 'tdEntry');
}

// ---- Review my trades: instant, local, free. Deeper review goes to the assistant on request.
function tdReviewOpen() {
  const today = window._tdTodayTrades || [], all = (window._tdAllTrades || []).slice(-30), lim = tdLimits(), mx = tdLimStop();
  const flags = [];
  const losses = today.filter(t => t.outcome === 'LOSS').length;
  if (lim.loss > 0 && losses > lim.loss) flags.push('You took ' + losses + ' losses today; your limit was ' + lim.loss + '. You traded past your own stop.');
  today.forEach((t, i) => {
    const name = 'Trade ' + (i + 1) + ' (' + (t.protocol || t.setup_type || 'no setup label') + ')';
    if (!String(t.notes || '').trim()) flags.push(name + ': no reasoning written. Add why price wanted to go there and what protected the stop.');
    const e = Number(t.entry_price), s = Number(t.stop);
    if (e > 0 && s > 0 && Math.abs(e - s) > mx) flags.push(name + ': stop was ' + Math.abs(e - s).toFixed(1) + ' pts, over your ' + mx + ' pt maximum.');
  });
  const by = {};
  all.forEach(t => { const k = t.protocol || t.setup_type || 'unlabelled'; const b = by[k] || (by[k] = {n: 0, w: 0, p: 0}); b.n++; b.p += Number(t.realized_pnl) || 0; if (Number(t.realized_pnl) > 0) b.w++; });
  const rows = Object.keys(by).map(k => '<tr><td>' + tdEsc(k) + '</td><td>' + by[k].n + '</td><td>' + Math.round(100 * by[k].w / by[k].n) + '%</td><td>' + tdMoney(by[k].p / by[k].n) + '</td></tr>').join('');
  const inner = '<div class="td-body">' + (today.length ? ('Today: ' + today.length + (today.length === 1 ? ' trade' : ' trades') + ', ' + tdMoney(today.reduce((s, t) => s + (Number(t.realized_pnl) || 0), 0)) + ', ' + losses + (losses === 1 ? ' loss.' : ' losses.')) : 'No closed live trades logged today yet.') + '</div>'
    + '<div class="td-label td-gap">Checked against your own rules</div>' + (flags.length ? '<ul class="sk-flags">' + flags.map(f => '<li>' + tdEsc(f) + '</li>').join('') + '</ul>' : '<div class="td-dim">' + (today.length ? 'No rule breaks found in what was logged.' : 'Nothing to check yet.') + '</div>')
    + '<div class="td-label td-gap">Your last ' + all.length + ' live trades by setup</div>' + (rows ? '<table class="sk-table"><tr><th>Setup</th><th>Trades</th><th>Win rate</th><th>Avg $</th></tr>' + rows + '</table><div class="td-note">Under about 30 trades per setup, these numbers are mostly luck. They show where to look, not what works.</div>' : '<div class="td-dim">No closed live trades yet.</div>')
    + '<div class="td-actions"><button type="button" id="tdRvAsk">Deeper review with NOVA</button><span class="td-msg">Uses your NOVA assistant; this card did not.</span></div>';
  document.getElementById('tdSkillBody').innerHTML = tdSkillShell('Review my trades', 'Skill · instant, from your journal', inner);
}

// ---- End of day: saves to Journal > Reflections
async function tdEodOpen() {
  const n = tdNy(), rid = 'td-eod-' + n.date, old = await tdWorkspace('reflections', rid), t = window._tdTodayTrades || [];
  const pnl = t.reduce((s, x) => s + (Number(x.realized_pnl) || 0), 0);
  const inner = '<div class="td-body">' + (t.length ? (t.length + (t.length === 1 ? ' trade' : ' trades') + ' today, ' + tdMoney(pnl) + '.') : 'No closed live trades logged today.') + '</div>'
    + '<div class="sk-grid"><label>Did I follow my plan?<select id="tdEoPlan"><option>Yes</option><option>Mostly</option><option>No</option></select></label><label>Day rating (0-10)<input id="tdEoRate" type="number" min="0" max="10" step="1" value="' + (old && old.rating != null ? tdEsc(old.rating) : '') + '"></label>'
    + tdField('tdEoWell', 'What went well', (old && old.went_well) || '', 'area') + tdField('tdEoLess', 'What I learned', (old && old.lessons) || '', 'area') + tdField('tdEoImp', 'What I would do differently', (old && old.improvement) || '', 'area', true) + '</div>'
    + '<div class="td-actions"><button type="button" id="tdEoSave">' + (old ? 'Update reflection' : 'Save to Journal reflections') + '</button><span class="td-msg" id="tdEoMsg">' + (old ? 'Loaded your saved reflection.' : 'Three honest lines are enough.') + '</span></div>';
  document.getElementById('tdSkillBody').innerHTML = tdSkillShell('End of day', 'Skill · saved to Journal > Reflections', inner);
}
async function tdEodSave() {
  const n = tdNy(), m = document.getElementById('tdEoMsg'), t = window._tdTodayTrades || [];
  const pnl = t.reduce((s, x) => s + (Number(x.realized_pnl) || 0), 0), rate = tdV('tdEoRate');
  try {
    await tdPost('/journal/workspace/reflections', {id: 'td-eod-' + n.date, period: 'daily', date: n.date, title: 'End of day ' + n.date, summary: 'Followed plan: ' + tdV('tdEoPlan') + '. ' + t.length + ' live trades, ' + tdMoney(pnl) + '.', went_well: tdV('tdEoWell'), lessons: tdV('tdEoLess'), improvement: tdV('tdEoImp'), rating: rate === '' ? null : Number(rate), pnl: pnl});
    m.textContent = 'Saved. It is now in your Journal under Reflections.'; m.className = 'td-msg ok';
  } catch (e) { m.textContent = String(e.message || e); m.className = 'td-msg err'; }
}
function tdSkillClick(ev) {
  const id = (ev.target.closest('[id]') || {}).id || '';
  if (id === 'tdSkillX') tdSkillClose();
  else if (id === 'tdPlSave') tdPlanSave();
  else if (id === 'tdEoSave') tdEodSave();
  else if (id === 'tdPcCopy') tdCheckCopy();
  else if (id === 'tdRvAsk') tdAsk('Review my trades from today. For each one: why did price want to go there, what protected my stop, and if I was stopped, why? Tell me if I broke any of my own rules.');
}
async function tdSubmit(ev) {
  ev.preventDefault();
  const v = id => (document.getElementById(id) || {}).value || '';
  const msg = document.getElementById('tdMsg'), btn = document.getElementById('tdSave');
  const say = (t, c) => { msg.textContent = t; msg.className = 'td-msg ' + (c || ''); };
  const model = v('tdSetup');
  const body = {ticker: v('tdTicker'), direction: v('tdDir'), trade_mode: v('tdMode'), notes: v('tdNotes').trim(),
    protocol: model === 'IFVG' ? 'IFVG' : (model === 'POWELL_10AM' ? '10 AM reversal' : (model === 'OTE' ? 'OTE' : '')),
    // IFVG is not on the journal's approved live-model list, so it travels as the protocol label only.
    setup_type: (model === 'POWELL_10AM' || model === 'OTE') ? model : ''};
  ['Entry:entry_price', 'Exit:exit_price', 'Stop:stop', 'Target:tp1', 'Pnl:realized_pnl'].forEach(p => {
    const parts = p.split(':'); const val = v('td' + parts[0]);
    if (val !== '') body[parts[1]] = Number(val);
  });
  if (v('tdOutcome')) body.outcome = v('tdOutcome');
  if (body.realized_pnl === undefined && (body.entry_price === undefined || body.exit_price === undefined)) {
    say('Add the result in dollars, or both entry and exit.', 'err'); return;
  }
  btn.disabled = true; say('Saving…');
  try {
    const r = await fetch('/journal/add', {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(body)});
    const j = await r.json().catch(() => ({}));
    if (!r.ok) throw new Error(j.detail || ('Save failed (' + r.status + ')'));
    say('Saved to your Journal.', 'ok');
    document.getElementById('tdForm').reset();
    refreshToday();
  } catch (e) { say(String(e.message || e), 'err'); }
  btn.disabled = false;
}
(function tdInit() {
  const f = document.getElementById('tdForm');
  if (f) f.addEventListener('submit', tdSubmit);
  [['tdLimLoss', 'td_lim_loss'], ['tdLimTrades', 'td_lim_trades'], ['tdLimUsd', 'td_lim_usd']].forEach(p => {
    const e = document.getElementById(p[0]);
    if (e) e.addEventListener('change', () => tdSaveLimit(p[1], e.value));
  });
  [0, 1, 2].forEach(i => {
    const t = document.getElementById('tdDirT' + i), c = document.getElementById('tdDirC' + i);
    if (t) t.addEventListener('input', tdDirSave);
    if (c) c.addEventListener('change', tdDirSave);
  });
  const on = (id, fn) => { const e = document.getElementById(id); if (e) e.addEventListener('click', fn); };
  on('tdSkPlan', () => tdSkillOpen('plan'));
  on('tdSkCheck', () => tdSkillOpen('check'));
  on('tdSkEod', () => tdSkillOpen('eod'));
  on('tdSkLog', () => tdJump('tdAdd', 'tdPnl'));
  on('tdSkReview', () => tdSkillOpen('review'));
  on('tdSkAsk', () => tdAsk(''));
  on('tdVoice', () => { const m = document.getElementById('voiceMic'); if (m && !m.disabled) m.click(); });
  const sp = document.getElementById('tdSkillPanel');
  if (sp) { sp.addEventListener('click', tdSkillClick); sp.addEventListener('input', () => { if (_tdSkill === 'check') tdCheckEval(); }); sp.addEventListener('change', () => { if (_tdSkill === 'check') tdCheckEval(); }); }
  on('tdSkAll', () => tdGo('dashboard'));
  const nav = document.getElementById('tdNav');
  if (nav) nav.addEventListener('click', ev => { const b = ev.target.closest('button[data-go]'); if (b) tdGo(b.getAttribute('data-go')); });
  on('tdPause', () => { _tdNet.paused = !_tdNet.paused; setText('tdPause', _tdNet.paused ? 'Resume motion' : 'Pause motion'); if (!_tdNet.paused) tdNetStart(); });
  const dock = document.getElementById('tdDock');
  if (dock) dock.addEventListener('submit', ev => {
    ev.preventDefault();
    const i = document.getElementById('tdDockInput'), q = i ? i.value.trim() : '';
    if (!q) { tdAsk(''); return; }
    i.value = '';
    tdAsk(q, true);
  });
  try { if (window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches) { _tdNet.paused = true; setText('tdPause', 'Resume motion'); } } catch (e) { /* default motion */ }
  document.addEventListener('visibilitychange', () => { if (!document.hidden) tdNetStart(); });
  tdDirLoad(); tdVoiceSync();
  refreshToday();
})();
'''
