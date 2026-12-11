"""ui/companion_assets.py -- dashboard side of the TradingView companion (2026-12-10).

COMPANION_CSS and COMPANION_JS are appended in ui/html.py after the Today
assets. They talk only to the /companion/* routes (ui/companion_api.py), plus
two existing ones: GET /journal/data (through refreshJournal) and
POST /journal/trade/update (only after Pedro clicks "Use these").

  * Today: a TRADINGVIEW chip in #tdStatus and the #tdTv card under Skills.
  * Journal review: a "Chart" row appended to #jnReviewInner.
  * After a trade is logged ('nova:trade-logged'): a screenshot job, silent offline.
  * When the Today rules guard reaches 'stop': one NOVA mark on the chart per day.

No timers of its own except one 30 s setTimeout chain for the status and 1 s
setTimeout polls while a job runs (both stop by themselves); no setInterval.
Plain string (not raw): the JavaScript below contains no backslashes on purpose.
Nothing here trades: the PC agent only reads charts, draws NOVA marks, sets
NOVA alerts, drives bar replay and edits the "NOVA Stats" script.
"""

COMPANION_CSS = '''
/* ═══ TRADINGVIEW COMPANION ═══ */
.cp-tv{display:grid;gap:10px;margin-top:4px;min-width:0}
.cp-tv[hidden],.cp-note[hidden],.cp-out[hidden],.cp-replay[hidden],.cp-jn-out[hidden]{display:none}
.cp-line{display:flex;align-items:center;gap:8px;min-width:0;font-family:var(--font-mono);font-size:10.5px;letter-spacing:.3px;color:var(--hud-mute)}
.cp-line span{min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.cp-dot{flex:none;width:7px;height:7px;border-radius:50%;background:var(--hud-dim)}
.cp-line.on{color:var(--hud-text)}
.cp-line.on .cp-dot{background:#7be3a4;box-shadow:0 0 0 3px rgba(123,227,164,.14)}
.cp-line.warn .cp-dot{background:var(--hud-gold)}
.cp-note{padding:7px 10px;border-left:2px solid var(--hud-gold);background:rgba(213,161,80,.07);font-size:11.5px;line-height:1.45;color:var(--hud-text)}
.cp-note small{display:block;margin-bottom:2px;font-family:var(--font-mono);font-size:9.5px;letter-spacing:.6px;color:var(--hud-mute)}
#tdTv .hud-skills .cp-wide{grid-column:1/-1}
#tdTv button[disabled]{opacity:.42;cursor:default;border-color:var(--hud-line);background:rgba(255,255,255,.02)}
.cp-replay{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:6px}
.cp-replay input{grid-column:1/-1;min-height:34px;padding:4px 8px;border-radius:6px;border:1px solid var(--hud-line);background:rgba(255,255,255,.03);color:var(--hud-text);font:inherit;font-size:12px;color-scheme:dark}
.cp-replay button{min-height:32px;padding:4px 6px;border-radius:6px;border:1px solid var(--hud-line);background:rgba(255,255,255,.03);color:var(--hud-text);font:inherit;font-size:11.5px;cursor:pointer}
.cp-replay button:hover:not([disabled]){border-color:rgba(var(--hud-core),.7);background:rgba(var(--hud-core),.10)}
.cp-fine{grid-column:1/-1;font-family:var(--font-mono);font-size:9.5px;line-height:1.5;color:var(--hud-dim)}
.cp-out{max-height:170px;overflow:auto;padding:8px 10px;border:1px solid var(--hud-line);border-radius:6px;background:rgba(255,255,255,.025);font-size:11.5px;line-height:1.5;color:var(--hud-text)}
.cp-out.err{border-color:rgba(255,139,139,.35);color:#ffb0b0}
.cp-out.wait{color:var(--hud-mute)}
.cp-lv{display:flex;justify-content:space-between;gap:8px;font-family:var(--font-mono);font-size:11px}
.cp-lv span{color:var(--hud-mute);overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.cp-chip.off{color:var(--hud-dim)}
.cp-jn h3 .cp-jn-st{margin-left:8px;font-weight:400;letter-spacing:.3px;text-transform:none;color:var(--muted2)}
.cp-jn-btns{display:flex;flex-wrap:wrap;gap:8px;margin-top:8px}
.cp-jn-btns .jn-shot-btn[disabled]{opacity:.45;cursor:default}
.cp-jn-out{margin-top:8px;font-size:12.5px;line-height:1.5;color:var(--muted)}
.cp-jn-out.err{color:var(--red,#ff8b8b)}
.cp-jn-out b{color:var(--text)}
.cp-jn-out .jn-shot-btn{margin-left:8px}
'''

COMPANION_JS = '''
// ════════ TRADINGVIEW COMPANION (ui/companion_assets.py) ════════
var _cp = null;
function cpState() {
  if (!_cp) _cp = {online: null, tvOk: false, st: null, levels: null, timer: 0, lastPoll: 0, busy: false, markBusy: false, jn: null};
  return _cp;
}
function cpEsc(s) { return String(s == null ? '' : s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;'); }
function cpPrice(v) { const n = Number(v); return isFinite(n) ? n.toLocaleString('en-US', {minimumFractionDigits: 2, maximumFractionDigits: 2}) : String(v); }
function cpTf(tf) {
  const t = String(tf || '').trim();
  if (!t) return '';
  if (/^[0-9]+$/.test(t)) { const m = Number(t); return (m && m % 60 === 0) ? (m / 60) + 'h' : m + 'm'; }
  return t;
}
function cpToday() { return (typeof tdNy === 'function') ? tdNy().date : new Date().toISOString().slice(0, 10); }
function cpEt(iso) {
  try { return new Date(iso).toLocaleTimeString('en-US', {timeZone: 'America/New_York', hour: '2-digit', minute: '2-digit', hour12: false}); } catch (e) { return ''; }
}
function cpAgo(iso) {
  const s = Math.max(0, Math.round((Date.now() - new Date(iso).getTime()) / 1000));
  if (!isFinite(s)) return 'unknown';
  if (s < 90) return s + ' s ago';
  if (s < 5400) return Math.round(s / 60) + ' min ago';
  return 'at ' + cpEt(iso) + ' ET';
}
function cpReady() { const s = cpState(); return !!(s.online && s.tvOk); }
// ── status: one 30 s setTimeout chain + a nudge from refreshToday ──
async function cpPoll() {
  const s = cpState();
  s.lastPoll = Date.now();
  let st = null;
  try { const r = await fetch('/companion/status', {cache: 'no-store'}); if (r.ok) st = await r.json(); } catch (e) { st = null; }
  s.st = st;
  s.online = !!(st && st.online);
  s.tvOk = !!(st && st.tv_ok);
  cpRenderCard();
  cpJournalSync();
  if (typeof tdStatusLine === 'function') tdStatusLine();
  cpGuardCheck();
  return st;
}
function cpLoop() {
  const s = cpState();
  clearTimeout(s.timer);
  if (!document.hidden) cpPoll();
  s.timer = setTimeout(cpLoop, 30000);
}
function cpTodayRefresh() {
  const s = cpState();
  if (Date.now() - s.lastPoll > 5000) cpPoll(); else cpGuardCheck();
}
function cpChip() {
  const s = cpState();
  if (s.online === null) return '';
  const on = s.online && s.tvOk;
  const txt = on ? 'connected' : (s.online ? 'no chart' : 'offline');
  return ' &nbsp; · <b>TradingView</b> <span class="cp-chip ' + (on ? 'on' : 'off') + '">' + txt + '</span>';
}
// ── jobs: POST /companion/request, then poll the job every 1 s for up to 30 s ──
async function cpRequest(kind, args) {
  const r = await fetch('/companion/request', {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({kind: kind, args: args || {}})});
  const j = await r.json().catch(() => ({}));
  if (r.status === 409) {
    const s = cpState(); s.online = false; cpRenderCard(); cpJournalSync();
    if (typeof tdStatusLine === 'function') tdStatusLine();
    throw new Error('TradingView companion is offline. Start it on your PC.');
  }
  if (!r.ok) throw new Error(String(j.detail || ('Request failed (' + r.status + ')')));
  return j.id;
}
function cpWait(id, onTick) {
  return new Promise((resolve, reject) => {
    const t0 = Date.now();
    const step = async () => {
      let job = null;
      try {
        const r = await fetch('/companion/jobs/' + encodeURIComponent(id), {cache: 'no-store'});
        if (r.status === 404) { reject(new Error('The job expired before your PC answered.')); return; }
        if (r.ok) job = await r.json();
      } catch (e) { job = null; }
      if (job && job.status === 'done') { resolve(job.result || {}); return; }
      if (job && job.status === 'error') { reject(new Error(String(job.error || 'Your PC could not do that.'))); return; }
      if (job && onTick) onTick(job.status);
      if (Date.now() - t0 >= 30000) { reject(new Error('No answer from your PC after 30 s. Is the companion running?')); return; }
      setTimeout(step, 1000);
    };
    setTimeout(step, 1000);
  });
}
async function cpRun(kind, args, onTick) { const id = await cpRequest(kind, args); return cpWait(id, onTick); }
function cpTick(say) { return st => say(st === 'running' ? 'Working on your chart…' : 'Waiting for your PC…', 'wait'); }
// ── Today card #tdTv ──
function cpOut(html, cls) {
  const o = document.getElementById('tdTvOut');
  if (!o) return;
  o.innerHTML = html || '';
  o.className = 'cp-out' + (cls ? ' ' + cls : '');
  o.hidden = !html;
}
function cpRenderCard() {
  const s = cpState(), st = s.st || {};
  const line = document.getElementById('tdTvLine');
  if (!line) return;
  let cls = 'off', txt;
  if (s.online === null) txt = 'Checking your PC…';
  else if (!s.online) txt = st.last_seen ? 'Offline · last seen ' + cpAgo(st.last_seen) : 'Offline · start the companion on your PC';
  else if (!s.tvOk) { cls = 'warn'; txt = 'Companion on · TradingView not reachable'; }
  else { cls = 'on'; txt = [st.symbol, cpTf(st.timeframe)].filter(Boolean).join(' ') + (st.last_price != null ? ' · ' + cpPrice(st.last_price) : '') || 'Connected'; }
  line.className = 'cp-line ' + cls;
  line.innerHTML = '<i class="cp-dot"></i><span>' + cpEsc(txt) + '</span>';
  // Only show the TradingView card while the companion is actually running (Pedro, 2026-12-10).
  const card = document.getElementById('tdTv');
  if (card) card.hidden = !s.online;
  const ready = cpReady();
  document.querySelectorAll('#tdTv button[data-cp]').forEach(b => {
    b.disabled = !ready || s.busy;
    b.title = ready ? '' : 'TradingView companion is offline';
  });
  const note = document.getElementById('tdTvNote');
  if (note) {
    const ev = ((st && st.events) || []).filter(e => e && (e.kind === 'setup_watch' || e.kind === 'info'));
    const last = ev.length ? ev[ev.length - 1] : null;
    note.hidden = !last;
    note.innerHTML = last ? '<small>' + (last.kind === 'setup_watch' ? 'Heads-up' : 'Info') + ' · ' + cpEsc(cpEt(last.received_at)) + ' ET · your call</small>' + cpEsc(last.text) : '';
  }
}
function cpLevelsLoad() {
  const s = cpState();
  try { const v = JSON.parse(localStorage.getItem('cp_levels') || 'null'); if (v && v.date === cpToday() && Array.isArray(v.levels)) s.levels = v.levels; } catch (e) { s.levels = null; }
}
function cpLevelsSave(levels) {
  const s = cpState();
  s.levels = levels;
  try { localStorage.setItem('cp_levels', JSON.stringify({date: cpToday(), levels: levels})); } catch (e) { /* storage blocked: levels live until reload */ }
}
function cpLevelsToPlan(levels) {
  const ta = document.getElementById('jPlanLevels');
  if (!ta || !levels.length) return false;
  const NL = String.fromCharCode(10);
  const text = levels.map(l => (l.label ? l.label + ' ' : '') + cpPrice(l.price)).join(NL);
  const cur = String(ta.value || '').trim();
  if (cur.indexOf(text) >= 0) return true;
  ta.value = cur ? cur + NL + text : text;
  ta.dispatchEvent(new Event('input', {bubbles: true}));
  return true;
}
function cpResultText(r) {
  if (!r || typeof r !== 'object') return '';
  return String(r.text || r.brief || r.summary || r.message || '').slice(0, 4000);
}
function cpReplayDefault() {
  const i = document.getElementById('tdTvDate');
  if (!i || i.value) return;
  const d = new Date(cpToday() + 'T12:00:00Z');
  do { d.setUTCDate(d.getUTCDate() - 1); } while (d.getUTCDay() === 0 || d.getUTCDay() === 6);
  i.value = d.toISOString().slice(0, 10);
}
async function cpCardRun(kind, btn) {
  const s = cpState();
  if (kind === 'replay') {
    const p = document.getElementById('tdTvReplay');
    if (p) { p.hidden = !p.hidden; if (btn) btn.setAttribute('aria-expanded', p.hidden ? 'false' : 'true'); cpReplayDefault(); }
    return;
  }
  if (!cpReady() || s.busy) return;
  let args = {};
  if (kind === 'set_alerts') {
    if (!s.levels || !s.levels.length) { cpOut('Pull your levels first, then set alerts at them.', 'err'); return; }
    args = {levels: s.levels.slice(0, 30).map(l => ({price: Number(l.price), label: String(l.label || '').slice(0, 60)}))};
  } else if (kind === 'pine_check') {
    args = {name: 'NOVA EXECUTION V1'};
  } else if (kind === 'replay_start') {
    const d = (document.getElementById('tdTvDate') || {}).value || '';
    if (!/^[0-9]{4}-[0-9]{2}-[0-9]{2}$/.test(d)) { cpOut('Pick a date to replay.', 'err'); return; }
    args = {date: d};
  } else if (kind === 'replay_step') {
    args = {bars: Number((btn && btn.getAttribute('data-bars')) || 1)};
  }
  s.busy = true; cpRenderCard();
  cpOut('Waiting for your PC…', 'wait');
  try {
    const r = await cpRun(kind, args, cpTick(cpOut));
    cpShow(kind, r || {}, args);
  } catch (e) {
    cpOut(cpEsc(e.message || e), 'err');
  }
  s.busy = false; cpRenderCard();
}
function cpShow(kind, r, args) {
  if (kind === 'level_map') {
    const lv = (Array.isArray(r.levels) ? r.levels : []).filter(l => l && isFinite(Number(l.price))).slice(0, 30)
      .map(l => ({price: Number(l.price), label: String(l.label || '').slice(0, 60)}));
    if (!lv.length) { cpOut('No levels came back from your chart.', 'err'); return; }
    cpLevelsSave(lv);
    const copied = cpLevelsToPlan(lv);
    cpOut(lv.map(l => '<div class="cp-lv"><span>' + cpEsc(l.label || 'level') + '</span><b>' + cpPrice(l.price) + '</b></div>').join('')
      + '<div class="cp-fine">' + (copied ? 'Copied to your Pre-Market Plan levels.' : 'Saved for alerts.') + '</div>');
  } else if (kind === 'set_alerts') {
    const n = Number(r.created != null ? r.created : (Array.isArray(r.alerts) ? r.alerts.length : args.levels.length));
    const skip = Number(r.skipped || 0);
    cpOut('Alerts set: ' + n + (skip ? ' (' + skip + ' already there)' : '') + '. Named NOVA in TradingView.');
  } else if (kind === 'chart_brief') {
    const t = cpResultText(r);
    if (!t) { cpOut('Your chart sent back nothing to brief.', 'err'); return; }
    cpOut('Sent to NOVA chat.');
    const q = 'Brief me on my TradingView chart right now. This is what it shows: ' + t;
    if (typeof tdAsk === 'function') tdAsk(q, true); else if (typeof sendChat === 'function') sendChat(q);
  } else if (kind === 'clear_marks') {
    cpOut('Removed ' + Number(r.removed || 0) + ' NOVA mark' + (Number(r.removed) === 1 ? '' : 's') + '. Your own drawings were not touched.');
  } else if (kind === 'pine_stats') {
    cpOut(cpEsc(cpResultText(r) || 'NOVA Stats table is on your chart.'));
  } else if (kind === 'pine_check') {
    const errs = Array.isArray(r.errors) ? r.errors : [], warns = Array.isArray(r.warnings) ? r.warnings : [];
    const msg = m => cpEsc(typeof m === 'string' ? m : ((m && m.line != null ? 'line ' + m.line + ': ' : '') + ((m && (m.message || m.text)) || '')));
    if (!errs.length && !warns.length) { cpOut('NOVA EXECUTION V1 compiles clean. No errors, no warnings.'); return; }
    cpOut('<b>NOVA EXECUTION V1</b>: ' + errs.length + ' error' + (errs.length === 1 ? '' : 's') + ', ' + warns.length + ' warning' + (warns.length === 1 ? '' : 's')
      + errs.concat(warns).slice(0, 4).map(m => '<div class="cp-fine">' + msg(m) + '</div>').join(''), errs.length ? 'err' : '');
  } else if (kind === 'replay_start') {
    cpOut('Replay started on ' + cpEsc(args.date) + '. Step forward with +1 or +5. Practice only.');
  } else if (kind === 'replay_step') {
    cpOut('Stepped ' + args.bars + ' bar' + (args.bars === 1 ? '' : 's') + (r.time ? ' · now ' + cpEsc(r.time) : '') + '.');
  } else if (kind === 'replay_stop') {
    cpOut('Replay stopped. Your chart is back to live.');
  } else {
    cpOut(cpEsc(cpResultText(r) || 'Done.'));
  }
}
// ── after a trade is logged: screenshot it (silent when offline or when editing) ──
function cpOnTradeLogged(ev) {
  const d = (ev && ev.detail) || {};
  if (d.editing || d.edit || d.is_edit || d.mode === 'edit') return;
  const idx = [d.index, d.trade_index, d.journal_index].find(v => v !== undefined && v !== null && v !== '' && isFinite(Number(v)));
  if (idx === undefined || !cpReady()) return;
  cpRun('screenshot', {trade_index: Number(idx)})
    .then(() => { if (typeof refreshJournal === 'function') refreshJournal(); })
    .catch(() => { /* silent: the trade is saved either way */ });
}
// ── rules guard: one "done for the day" mark per trading date ──
function cpGuardCheck() {
  const s = cpState(), g = window._tdGuard || {};
  if (g.cls !== 'stop' || !cpReady() || s.markBusy) return;
  const key = 'cp_done_mark_' + cpToday();
  try { if (localStorage.getItem(key)) return; } catch (e) { return; }
  s.markBusy = true;
  cpRequest('mark_done', {text: 'NOVA: loss limit reached - done for the day'})
    .then(() => {
      try {
        for (let i = localStorage.length - 1; i >= 0; i--) { const k = localStorage.key(i); if (k && k.indexOf('cp_done_mark_') === 0 && k !== key) localStorage.removeItem(k); }
        localStorage.setItem(key, '1');
      } catch (e) { /* storage blocked */ }
    })
    .catch(() => { /* offline: try again on the next status poll */ })
    .then(() => { s.markBusy = false; });
}
// ── Journal review: a "Chart" row under the selected trade ──
function cpJournalIndex(host) {
  const inp = host.querySelector('#jnShotInput');
  const m = inp ? String(inp.getAttribute('onchange') || '').match(/,[ ]*([0-9]+)[)]/) : null;
  return m ? Number(m[1]) : null;
}
function cpJournalTrade(idx) {
  try {
    const all = (typeof _journalData !== 'undefined' && _journalData && Array.isArray(_journalData.trades)) ? _journalData.trades : [];
    return all.find(t => Number(t._journal_index) === Number(idx)) || null;
  } catch (e) { return null; }
}
function cpJournalRow() {
  const host = document.getElementById('jnReviewInner');
  if (!host || host.querySelector('.cp-jn')) return;
  const idx = cpJournalIndex(host);
  if (idx === null) return;
  const box = document.createElement('div');
  box.className = 'jn-rv-block cp-jn';
  box.setAttribute('data-index', String(idx));
  const b = (k, t) => '<button type="button" class="jn-shot-btn" data-cpj="' + k + '">' + t + '</button>';
  box.innerHTML = '<h3>Chart <span class="cp-jn-st"></span></h3><div class="cp-jn-btns">'
    + b('screenshot', 'Grab screenshot') + b('fill_details', 'Fill prices from chart') + b('review_trade', 'Review with chart') + b('gallery_add', 'Add to setup gallery')
    + '</div><div class="cp-jn-out" hidden aria-live="polite"></div>';
  const before = host.querySelector('.jn-rv-actions');
  if (before) host.insertBefore(box, before); else host.appendChild(box);
  const s = cpState();
  if (s.jn && s.jn.idx === idx) cpJnOut(s.jn.html, s.jn.cls, true);
  cpJournalSync();
}
function cpJournalSync() {
  const box = document.querySelector('#jnReviewInner .cp-jn');
  if (!box) return;
  const s = cpState(), ready = cpReady();
  box.querySelectorAll('.cp-jn-btns button').forEach(x => { x.disabled = !ready || !!s.jnBusy; x.title = ready ? '' : 'TradingView companion is offline'; });
  const st = box.querySelector('.cp-jn-st');
  if (st) st.textContent = s.online === null ? '' : (ready ? 'TradingView connected' : (s.online ? 'TradingView not reachable' : 'TradingView companion offline'));
}
function cpJnOut(html, cls, keep) {
  const box = document.querySelector('#jnReviewInner .cp-jn');
  const s = cpState();
  if (!keep) s.jn = html ? {idx: box ? Number(box.getAttribute('data-index')) : null, html: html, cls: cls || ''} : null;
  if (!box) return;
  const o = box.querySelector('.cp-jn-out');
  if (!o) return;
  o.innerHTML = html || '';
  o.className = 'cp-jn-out' + (cls ? ' ' + cls : '');
  o.hidden = !html;
}
function cpNum() { for (let i = 0; i < arguments.length; i++) { const v = arguments[i]; if (v !== null && v !== undefined && v !== '' && isFinite(Number(v))) return Number(v); } return null; }
async function cpJournalRun(kind, btn) {
  const box = btn.closest('.cp-jn');
  const s = cpState();
  if (!box || !cpReady() || s.jnBusy) return;
  const idx = Number(box.getAttribute('data-index'));
  s.jnBusy = true; cpJournalSync();
  cpJnOut('Waiting for your PC…', 'wait');
  try {
    const r = await cpRun(kind, {trade_index: idx}, st => cpJnOut(st === 'running' ? 'Working on your chart…' : 'Waiting for your PC…', 'wait')) || {};
    if (kind === 'screenshot') {
      cpJnOut('Screenshot saved to this trade.');
      if (typeof refreshJournal === 'function') refreshJournal();
    } else if (kind === 'fill_details') {
      const en = cpNum(r.entry_price, r.entry_close, r.entry && r.entry.close), ex = cpNum(r.exit_price, r.exit_close, r.exit && r.exit.close);
      if (en === null && ex === null) { cpJnOut('Your chart had no bars at the times of this trade.', 'err'); }
      else {
        s.fill = {idx: idx, entry_price: en, exit_price: ex};
        cpJnOut('Chart says: entry <b>' + (en === null ? '—' : cpPrice(en)) + '</b> · exit <b>' + (ex === null ? '—' : cpPrice(ex)) + '</b>'
          + '<button type="button" class="jn-shot-btn" data-cpj="use_fill">Use these</button>');
      }
    } else if (kind === 'review_trade') {
      const t = cpResultText(r) || (Array.isArray(r.bars) ? JSON.stringify(r.bars).slice(0, 3000) : '');
      if (!t) { cpJnOut('Your chart sent back no bars for this trade.', 'err'); }
      else {
        const tr = cpJournalTrade(idx) || {};
        const head = [tr.ticker, tr.direction, tr.setup_type, tr.trade_date, tr.entry_time ? 'in ' + tr.entry_time : '', tr.exit_time ? 'out ' + tr.exit_time : '',
          tr.entry_price != null ? 'entry ' + tr.entry_price : '', tr.exit_price != null ? 'exit ' + tr.exit_price : '', tr.realized_pnl != null ? 'result $' + tr.realized_pnl : ''].filter(Boolean).join(', ');
        cpJnOut('Sent to NOVA chat.');
        const q = 'Review this trade with what my chart did around it. Trade: ' + (head || ('#' + idx)) + '. Chart bars: ' + t;
        if (typeof tdAsk === 'function') tdAsk(q, true); else if (typeof sendChat === 'function') sendChat(q);
      }
    } else if (kind === 'gallery_add') {
      const url = String(r.url || '');
      const safe = url.indexOf('/') === 0 || url.indexOf('https://') === 0;
      cpJnOut('Added to your setup gallery.' + (safe ? ' <a href="' + cpEsc(url) + '" target="_blank" rel="noopener">Open image</a>' : ''));
    }
  } catch (e) {
    cpJnOut(cpEsc(e.message || e), 'err');
  }
  s.jnBusy = false; cpJournalSync();
}
async function cpUseFill(btn) {
  const s = cpState(), f = s.fill;
  const box = btn.closest('.cp-jn');
  if (!f || !box || Number(box.getAttribute('data-index')) !== f.idx) return;
  const body = {index: f.idx};
  if (f.entry_price !== null) body.entry_price = f.entry_price;
  if (f.exit_price !== null) body.exit_price = f.exit_price;
  btn.disabled = true;
  try {
    const r = await fetch('/journal/trade/update', {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(body)});
    const j = await r.json().catch(() => ({}));
    if (!r.ok) throw new Error(String(j.detail || ('Save failed (' + r.status + ')')));
    s.fill = null;
    cpJnOut('Entry and exit saved from your chart.');
    if (typeof refreshJournal === 'function') refreshJournal();
  } catch (e) { btn.disabled = false; cpJnOut(cpEsc(e.message || e), 'err'); }
}
function cpJournalWire() {
  const host = document.getElementById('jnReviewInner');
  if (!host || typeof MutationObserver === 'undefined' || host.getAttribute('data-cp')) return;
  host.setAttribute('data-cp', '1');
  new MutationObserver(() => cpJournalRow()).observe(host, {childList: true});
  cpJournalRow();
}
function cpClick(ev) {
  const t = ev.target && ev.target.closest ? ev.target.closest('[data-cp],[data-cpj]') : null;
  if (!t || t.disabled) return;
  if (t.hasAttribute('data-cp') && t.closest('#tdTv')) { cpCardRun(t.getAttribute('data-cp'), t); return; }
  const k = t.getAttribute('data-cpj');
  if (!k || !t.closest('.cp-jn')) return;
  if (k === 'use_fill') cpUseFill(t); else cpJournalRun(k, t);
}
(function cpInit() {
  document.addEventListener('click', cpClick);
  window.addEventListener('nova:trade-logged', cpOnTradeLogged);
  document.addEventListener('visibilitychange', () => { if (!document.hidden && Date.now() - cpState().lastPoll > 30000) cpPoll(); });
  cpLevelsLoad();
  cpJournalWire();
  cpRenderCard();
  cpLoop();
})();
'''
