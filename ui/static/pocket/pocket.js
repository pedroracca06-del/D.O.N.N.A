/* NOVA Pocket — phone-first NOVA. Reads the same live endpoints as the desktop.
   Nothing here can place an order; the bot screen is a read-only mirror. */
(() => {
'use strict';
const $ = id => document.getElementById(id);
const NY = 'America/New_York';
const WIDE = matchMedia('(min-width:760px)');
const S = { evals: [], trades: [], stats: {}, brief: null, cal: null, bot: null, env: {}, jAcct: '', month: null, screen: 'today', setup: null, book: '', bookStats: {}, alerts: 'unknown' };

// ---------- helpers ----------
const money = (v, d = 0) => (v < 0 ? '−' : '') + '$' + Math.abs(+v || 0).toLocaleString('en-US', { minimumFractionDigits: d, maximumFractionDigits: d });
const signed = (v, d = 2) => (v > 0 ? '+' : v < 0 ? '−' : '') + '$' + Math.abs(+v || 0).toLocaleString('en-US', { minimumFractionDigits: d, maximumFractionDigits: d });
const cls = v => v > 0 ? 'mint' : v < 0 ? 'red' : 'mut';
const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const nyDate = (d = new Date()) => new Intl.DateTimeFormat('en-CA', { timeZone: NY, year: 'numeric', month: '2-digit', day: '2-digit' }).format(d);
const compact = v => { const a = Math.abs(v); const s = a >= 1000 ? (a / 1000).toFixed(a >= 10000 ? 0 : 1) + 'k' : Math.round(a).toString(); return (v > 0 ? '+' : '−') + s; };
const ago = iso => { const m = Math.max(0, Math.round((Date.now() - new Date(iso).getTime()) / 60000)); return m < 1 ? 'just now' : m < 60 ? m + ' min ago' : Math.round(m / 60) + ' h ago'; };
function toast(msg, ms = 2600) { const t = $('toast'); t.textContent = msg; t.classList.add('on'); clearTimeout(toast._t); toast._t = setTimeout(() => t.classList.remove('on'), ms); }
async function api(path, body) {
  const opt = body === undefined ? {} : { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) };
  const res = await fetch(path, opt);
  const data = await res.json().catch(() => ({}));
  if (!res.ok) { const e = new Error(data.error || data.detail || ('HTTP ' + res.status)); e.code = data.code; e.status = res.status; throw e; }
  return data;
}

// ---------- motion ----------
const REDUCE = window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches;
const EASE = 'cubic-bezier(.16,1,.3,1)', EASE_IN = 'cubic-bezier(.4,0,1,1)';
const anim = (el, kf, o) => (REDUCE || !el || !el.animate) ? null : el.animate(kf, Object.assign({ fill: 'both' }, o));
// Split a heading into words so they can arrive one after another.
function splitTitle(el) {
  if (!el || el.dataset.split) return; el.dataset.split = '1';
  const walk = node => [...node.childNodes].forEach(n => {
    if (n.nodeType === 3) { const frag = document.createDocumentFragment(); n.textContent.split(/(\s+)/).forEach(p => { if (!p) return; if (/^\s+$/.test(p)) frag.appendChild(document.createTextNode(p)); else { const w = document.createElement('span'); w.className = 'w'; w.textContent = p; frag.appendChild(w); } }); n.replaceWith(frag); }
    else if (n.nodeType === 1 && n.classList.contains('accent')) { n.classList.add('w'); }
    else if (n.nodeType === 1) walk(n);
  });
  walk(el);
}
// Entrance choreography: heading words, then every block floats up out of a blur, staggered.
function reveal(screen) {
  document.body.classList.remove('boot');
  if (REDUCE) return;
  const title = screen.querySelector('.h1'); splitTitle(title);
  const kick = screen.querySelector('.kick, .date');
  anim(kick, [{ opacity: 0, transform: 'translateY(-4px)' }, { opacity: 1, transform: 'none' }], { duration: 420, easing: EASE });
  (title ? [...title.querySelectorAll('.w')] : []).forEach((w, i) => anim(w, [{ opacity: 0, transform: 'translateY(12px)', filter: 'blur(8px)' }, { opacity: 1, transform: 'none', filter: 'blur(0)' }], { duration: 620, delay: 40 + i * 70, easing: EASE }));
  anim(screen.querySelector('.hd .pill'), [{ opacity: 0, transform: 'scale(.9)' }, { opacity: 1, transform: 'none' }], { duration: 500, delay: 160, easing: EASE });
  [...screen.children].filter(el => !el.classList.contains('hd')).forEach((el, i) => anim(el, [{ opacity: 0, transform: 'translateY(22px) scale(.985)', filter: 'blur(10px)' }, { opacity: 1, transform: 'none', filter: 'blur(0)' }], { duration: 760, delay: 140 + i * 75, easing: EASE }));
  countAll(screen, true);
  screen.querySelectorAll('.bar .fill').forEach(f => { const w = f.style.width; f.style.transition = 'none'; f.style.width = '0%'; f.offsetWidth; f.style.transition = ''; setTimeout(() => { f.style.width = w; }, 320); });
}
// Numbers count to their value (from 0 on entry, from the old value on refresh).
const prevVals = {};
const FMT = { money0: v => money(v), signed2: v => signed(v), int: v => String(Math.round(v)) };
function setNum(el, v, fmt) { if (!el) return; el.dataset.n = v; el.dataset.f = fmt; const k = el.id || el.dataset.k; tween(el, prevVals[k] ?? v, v, fmt); prevVals[k] = v; }
function tween(el, from, to, fmt, dur = 1100) {
  const f = FMT[fmt] || FMT.int; cancelAnimationFrame(el._raf);
  if (REDUCE || from === to) { el.textContent = f(to); return; }
  const t0 = performance.now();
  const step = now => { const p = Math.min(1, (now - t0) / dur), e = 1 - Math.pow(2, -10 * p); el.textContent = f(from + (to - from) * (p === 1 ? 1 : e)); if (p < 1) el._raf = requestAnimationFrame(step); };
  el._raf = requestAnimationFrame(step);
}
function countAll(root, fromZero) { root.querySelectorAll('[data-n]').forEach(el => tween(el, fromZero ? 0 : +el.dataset.n, +el.dataset.n, el.dataset.f, 1300)); }
// The glowing orb glides to the active tab with a spring.
function moveInd(instant) {
  const ind = $('navInd'), on = document.querySelector('.nv.on[data-go]'); if (!ind) return;
  const talk = S.screen === 'talk' || (!on && document.querySelector('#s-talk.on'));
  ind.style.opacity = talk ? '0' : '1'; $('micBtn').classList.toggle('on', !!talk);
  if (!on) return;
  if (instant) ind.style.transition = 'none';
  ind.style.transform = `translateX(${on.offsetLeft + on.offsetWidth / 2 - 24}px)`;
  if (instant) { ind.offsetWidth; ind.style.transition = ''; }
}
window.addEventListener('resize', () => moveInd(true));

// ---------- navigation ----------
let navBusy = false;
async function go(name) {
  const next = $('s-' + name), prev = document.querySelector('.screen.on');
  if (!next || navBusy || prev === next) { if (prev === next) moveInd(); return; }
  navBusy = true;
  document.querySelectorAll('.nv[data-go]').forEach(b => b.classList.toggle('on', b.dataset.go === name));
  S.screen = name; moveInd();
  const out = anim(prev, [{ opacity: 1, filter: 'blur(0)', transform: 'none' }, { opacity: 0, filter: 'blur(10px)', transform: 'translateY(-8px) scale(.99)' }], { duration: 190, easing: EASE_IN });
  if (out) await out.finished.catch(() => {});
  if (prev) { prev.classList.remove('on'); prev.getAnimations().forEach(a => a.cancel()); }
  S.screen = name; next.classList.add('on'); window.scrollTo(0, 0);
  if (name === 'journal') renderJournal();
  resizeCanvases(); reveal(next); fitSoon();
  navBusy = false;
}
document.querySelectorAll('.nv[data-go]').forEach(b => b.addEventListener('click', () => go(b.dataset.go)));
$('tBotMini').addEventListener('click', () => go('bot'));

// ---------- data ----------
async function loadAll() {
  const [ev, jd, br, cal, bot, env] = await Promise.allSettled([
    api('/pocket/eval-accounts'), api('/journal/data'), api('/morning-brief'), api('/calendar'), api('/bot/status'), api('/check-env'),
  ]);
  if (ev.status === 'fulfilled') S.evals = ev.value.accounts || [];
  if (jd.status === 'fulfilled') { S.trades = jd.value.trades || []; S.stats = jd.value.stats || {}; }
  if (br.status === 'fulfilled') S.brief = br.value;
  if (cal.status === 'fulfilled') S.cal = cal.value;
  if (bot.status === 'fulfilled') S.bot = bot.value.status === 'ok' ? bot.value.bot : null;
  if (env.status === 'fulfilled') S.env = env.value;
  const ok = [ev, jd, br].every(r => r.status === 'fulfilled');
  $('tLiveDot').className = 'dot' + (ok ? '' : ' warn'); $('tLive').textContent = ok ? 'Live' : 'Partial';
  renderToday(); renderBot(); renderMore(); renderTodayMore();
  if (S.screen === 'journal') renderJournal();
  loadBook(); loadSetup();
}

// ---------- TODAY'S SETUP (NOVA Companion on your TradingView chart) ----------
const fmtP = v => v == null ? '—' : (+v).toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
let lastKey = null;
function memo(k, v) { try { if (v === undefined) return localStorage.getItem(k); localStorage.setItem(k, v); } catch (e) { return null; } }
async function loadSetup() {
  try { S.setup = await api('/pocket/setup'); } catch (e) { S.setup = S.setup || null; }
  renderSetup();
}
function setupHtml(s, warnings, odds, tpNote) {
  const live = s.state === 'live';
  const stTag = live ? '<span class="tag live">LIVE</span>' : s.state === 'stopped' ? '<span class="tag bad">STOPPED</span>' : (s.state === 'tp' || s.state === 'done') ? `<span class="tag on">${esc(s.status.replace('hit ', '').toUpperCase())}</span>` : `<span class="tag">${esc(s.status.toUpperCase())}</span>`;
  const cell = (k, v, c) => `<div class="${v == null ? 'na' : c || ''}"><b>${k}</b><span>${fmtP(v)}</span></div>`;
  const tags = [s.with_4h ? 'with 4H' : '', s.ifvg_be ? 'IFVG BE in zone' : ''].filter(Boolean).join(' · ');
  return `<div class="sname">${esc(s.name)} <span class="dir ${s.direction}">${esc(s.direction.toUpperCase())}</span>${s.smt ? '<span class="tag">SMT</span>' : ''} ${stTag}</div>
     <div class="ssub">called at ${esc(s.time)} ET${s.rr ? ` · TP1 is ${s.rr}R` : ''}${tags ? ' · ' + esc(tags) : ''}</div>
     <div class="plan">${cell('ENTRY', s.entry)}${cell('STOP', s.stop, 'st')}${cell('TP1', s.tp1, 'tp')}${cell('TP2', s.tp2, 'tp')}${cell('TP3', s.tp3, 'tp')}<div><b>RISK</b><span>${s.entry != null && s.stop != null ? Math.abs(s.entry - s.stop).toFixed(2) + ' pt' : '—'}</span></div></div>
     ${warnings.length ? `<div class="warns">${warnings.map(w => `<div class="warn">⚠ ${esc(w)}</div>`).join('')}</div>` : ''}
     ${odds ? `<div class="sodds">${esc(odds)}</div>` : ''}${tpNote && !live && s.tp2 == null ? '<div class="sodds">TP2 and TP3 show while a setup is live.</div>' : ''}`;
}
// a new live setup while the app is open: flash, buzz, and ping if alerts are not doing it already
function pingIfNew(s, key, store) {
  if (s.state !== 'live' || !key || key === memo(store)) return;
  memo(store, key);
  if (lastKey === null) return;
  const card = store === 'nova_ote_key' ? $('tOte') : $('tSetup');
  card.classList.remove('fresh'); void card.offsetWidth; card.classList.add('fresh');
  toast(`New setup: ${s.name} ${s.direction} at ${s.time}`, 5000);
  if (navigator.vibrate) navigator.vibrate([120, 60, 120]);
  if (S.alerts !== 'on' && window.Notification && Notification.permission === 'granted' && navigator.serviceWorker)
    navigator.serviceWorker.ready.then(r => r.showNotification(`NOVA · ${s.name} ${s.direction} at ${s.time}`, { body: `entry ${fmtP(s.entry)} · stop ${fmtP(s.stop)} · TP1 ${fmtP(s.tp1)}`, tag: store === 'nova_ote_key' ? 'nova-ote' : 'nova-setup', icon: '/static/pocket/icon-192.png' })).catch(() => {});
}
function renderSetup() {
  const d = S.setup, body = $('suBody'), bias = $('suBias');
  if (!d) { body.innerHTML = '<div class="empty">Can\'t reach NOVA right now.</div>'; return; }
  bias.textContent = d.bias ? '4H ' + d.bias + (d.bias === 'BULLISH' ? ' ▲' : ' ▼') : '4H —';
  bias.className = 'tag' + (d.bias === 'BULLISH' ? ' on' : d.bias === 'BEARISH' ? ' bad' : '');
  $('suSeen').textContent = !d.online ? (d.last_seen ? 'companion offline · last seen ' + ago(d.last_seen) : 'companion offline') : !d.tv_ok ? 'companion on · TradingView not open' : 'live from your chart · ' + ago(d.last_seen);
  const s = d.setup;
  if (!d.found) {
    body.innerHTML = `<div class="empty">${d.online ? 'Put NOVA Companion on your TradingView chart and its setups show up here.' : 'Open TradingView on your PC — the companion reads NOVA Companion off your chart.'}</div>`;
  } else if (!s) {
    body.innerHTML = `<div class="sname">No setup yet today</div><div class="ssub">${esc(d.flip ? '4H ' + (d.bias || '').toLowerCase() + ' · ' + d.flip : 'NOVA is watching the 5m for IFVG and the 10 AM reversal.')}</div>`;
  } else {
    body.innerHTML = setupHtml(s, d.warnings || [], d.odds, true);
    pingIfNew(s, d.key, 'nova_setup_key');
  }
  // OTE runs on the chart's own timeframe, next to NOVA's setup
  const o = d.ote;
  $('tOte').hidden = !o;
  if (o) {
    $('oteBody').innerHTML = setupHtml(o, o.against_4h ? ['Against the 4H bias'] : [], '', false);
    $('oteRec').textContent = d.ote_record ? d.ote_record.split('·').slice(0, 2).join('·') : '';
    pingIfNew(o, d.ote_key, 'nova_ote_key');
  }
  lastKey = d.key || '';
  $('suAlert').hidden = !(d.alerts_available && S.alerts === 'off');
}

// ---------- SETUP ALERTS (Web Push) ----------
const b64u = s => { const p = '='.repeat((4 - s.length % 4) % 4), b = atob((s + p).replace(/-/g, '+').replace(/_/g, '/')); return Uint8Array.from(b, c => c.charCodeAt(0)); };
async function alertState() {
  if (!('serviceWorker' in navigator) || !('PushManager' in window) || !window.Notification) return 'unsupported';
  try { const reg = await navigator.serviceWorker.ready; const sub = await reg.pushManager.getSubscription(); return sub ? 'on' : Notification.permission === 'denied' ? 'denied' : 'off'; }
  catch (e) { return 'unsupported'; }
}
async function refreshAlerts() {
  S.alerts = await alertState();
  const txt = $('mAlertTxt'), btn = $('mAlertBtn');
  const ios = /iPad|iPhone|iPod/.test(navigator.userAgent) || (navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1);
  const standalone = navigator.standalone === true || (window.matchMedia && matchMedia('(display-mode: standalone)').matches);
  btn.hidden = false; $('mAlertTest').hidden = S.alerts !== 'on';
  if (S.alerts === 'on') { txt.textContent = 'On for this device. You get a ping when NOVA Companion calls a new setup (the companion on your PC has to be running).'; btn.textContent = 'Turn off setup alerts'; btn.className = 'btn ghost'; }
  else if (S.alerts === 'denied') { txt.textContent = 'Notifications are blocked for NOVA. Turn them on in Settings → Notifications → NOVA, then come back.'; btn.hidden = true; }
  else if (S.alerts === 'unsupported') { txt.textContent = ios && !standalone ? 'On iPhone and iPad, add NOVA to your Home Screen first (Share → Add to Home Screen), open it from there, then turn alerts on here.' : 'This browser can\'t do notifications.'; btn.hidden = true; }
  else { txt.textContent = 'A ping on this device when NOVA Companion calls a new setup.'; btn.textContent = 'Turn on setup alerts'; btn.className = 'btn'; }
  if (S.setup) $('suAlert').hidden = !(S.setup.alerts_available && S.alerts === 'off');
}
async function enableAlerts() {
  try {
    const perm = await Notification.requestPermission();
    if (perm !== 'granted') { toast('Notifications were not allowed.'); return refreshAlerts(); }
    const { public_key } = await api('/pocket/push/key');
    const reg = await navigator.serviceWorker.ready;
    const sub = await reg.pushManager.subscribe({ userVisibleOnly: true, applicationServerKey: b64u(public_key) });
    await api('/pocket/push/subscribe', sub.toJSON());
    toast('Setup alerts are on.');
  } catch (e) { toast(e.message || 'Could not turn alerts on.'); }
  refreshAlerts();
}
async function disableAlerts() {
  try { const reg = await navigator.serviceWorker.ready; const sub = await reg.pushManager.getSubscription(); if (sub) { await api('/pocket/push/unsubscribe', { endpoint: sub.endpoint }).catch(() => {}); await sub.unsubscribe(); } toast('Setup alerts are off.'); }
  catch (e) { toast('Could not turn alerts off.'); }
  refreshAlerts();
}
$('mAlertBtn').addEventListener('click', () => S.alerts === 'on' ? disableAlerts() : enableAlerts());
$('suAlert').addEventListener('click', enableAlerts);
$('mAlertTest').addEventListener('click', async () => { try { const r = await api('/pocket/push/test', {}); toast(r.sent ? 'Test alert sent.' : 'No device took the alert — try turning alerts off and on.'); } catch (e) { toast(e.message || 'Test failed.'); } });

// ---------- TODAY ----------
let thesisMood = 'neutral';
function renderToday() {
  const b = S.brief || {};
  $('tDate').textContent = b.date_label || new Intl.DateTimeFormat('en-US', { timeZone: NY, weekday: 'long', month: 'short', day: 'numeric' }).format(new Date());
  const hr = +new Intl.DateTimeFormat('en-US', { timeZone: NY, hour: 'numeric', hour12: false }).format(new Date()) % 24;
  const greet = hr < 12 ? 'Good morning,' : hr < 17 ? 'Good afternoon,' : 'Good evening,';
  const g = $('tGreet'); if (g.dataset.greet !== greet) { g.dataset.greet = greet; delete g.dataset.split; g.innerHTML = greet + ' <span class="accent">Pedro</span>'; }
  const st = String(b.thesis_state || '').toUpperCase();
  thesisMood = st.includes('BEAR') ? 'bear' : st.includes('BULL') ? 'bull' : 'neutral';
  const t = $('tThesis');
  t.textContent = st ? st + (b.confidence ? ' · ' + String(b.confidence).toUpperCase() + ' CONFIDENCE' : '') : 'NO READ YET';
  t.style.color = thesisMood === 'bear' ? 'var(--red)' : thesisMood === 'bull' ? 'var(--mint)' : 'var(--gold)';
  let cond = String(b.condition || b.thesis || '').split(';')[0].replace(/\b(\d{5})\b/g, n => (+n).toLocaleString('en-US'));
  cond = cond.replace(/^Bearish thesis continues while price holds/i, 'Bearish while NQ holds').replace(/^Bullish thesis continues while price holds/i, 'Bullish while NQ holds');
  $('tCondition').textContent = cond || '—';

  const ev = S.evals.find(a => a.active !== false);
  $('tEval').innerHTML = ev ? evalCard(ev) : `<div class="card empty">No eval account yet. Add one in <b>More</b>.</div>`;
  if (ev) { setNum($('eBalN'), ev.balance, 'money0'); setNum($('ePnlN'), ev.pnl, 'signed2'); }

  // Today and this week come straight from the trades (NY dates), so they always agree.
  const today = nyDate();
  const todays = S.trades.filter(x => x.trade_date === today);
  const tSum = todays.reduce((a, x) => a + (+x.realized_pnl || 0), 0);
  if (todays.length) setNum($('tToday'), tSum, 'signed2'); else $('tToday').textContent = '$0';
  $('tToday').className = 'v ' + cls(tSum);
  $('tTodaySub').textContent = todays.length ? todays.length + (todays.length === 1 ? ' trade' : ' trades') : 'no trades yet';
  const dow = new Date(today + 'T12:00:00Z').getUTCDay(), monday = new Date(Date.parse(today + 'T12:00:00Z') - ((dow + 6) % 7) * 864e5).toISOString().slice(0, 10);
  const wSum = S.trades.filter(x => x.trade_date >= monday && x.trade_date <= today).reduce((a, x) => a + (+x.realized_pnl || 0), 0);
  $('tWeek').innerHTML = `<b class="${cls(wSum)}" id="tWeekN"></b> <span class="mut">all accounts</span>`; setNum($('tWeekN'), wSum, 'signed2');
  const macro = String(b.macro_risk || '').toLowerCase();
  $('tMacro').innerHTML = macro ? `<span class="${macro === 'low' ? 'mint' : macro === 'high' ? 'red' : 'gold'}">${esc(macro[0].toUpperCase() + macro.slice(1))}</span>` : '—';
  const c = S.cal || {};
  const mins = c.minutes_to_event;
  const nm = typeof c.next_event === 'string' ? c.next_event : (c.next_event && c.next_event.title) || '';
  $('tNext').innerHTML = nm ? `${esc(nm.replace(/\s+y\/y$/i, ''))}${mins != null ? ` · <b class="gold">${Math.floor(mins / 60)}h ${mins % 60}m</b>` : ''}` : 'Nothing scheduled';

  const bot = S.bot;
  if (!bot) { $('tBot').innerHTML = '<span class="mut" style="font-size:15px">Not linked</span>'; $('tBotSub').textContent = 'see Bot tab'; }
  else {
    const dot = botHealth(bot).cls;
    $('tBot').innerHTML = `<span class="dot ${dot}" style="margin:0 6px 2px 0"></span><span id="tBotN"></span>`; setNum($('tBotN'), bot.balance, 'money0');
    $('tBotSub').textContent = `Combine #${bot.combine_number} · ${bot.stale ? 'last ' + ago(bot.received_at) : 'watching'}`;
  }
}
function evalCard(a) {
  const span = Math.max(1, a.target_balance - a.floor);
  const fill = Math.max(0, Math.min(100, (a.balance - a.floor) / span * 100));
  const start = Math.max(0, Math.min(100, (a.start_balance - a.floor) / span * 100));
  const tag = a.balance <= a.floor ? '<span class="tag bad">AT FLOOR</span>' : a.to_target <= 0 ? '<span class="tag on">TARGET HIT</span>' : '<span class="tag on">ACTIVE</span>';
  return `<div class="card"><div class="row"><span class="lbl">${esc(a.name)}</span>${tag}</div>
   <div class="big" id="eBalN">${money(a.balance)}</div>
   <div style="font-size:13px;margin-top:2px"><span class="${cls(a.pnl)}" id="ePnlN">${signed(a.pnl)}</span> <span class="mut">· ${a.trading_days} trading day${a.trading_days === 1 ? '' : 's'}</span></div>
   <div class="bar"><div class="fill" style="width:${fill.toFixed(1)}%"></div><div class="start" style="left:${start.toFixed(1)}%"></div></div>
   <div class="ends"><span><b class="red">${money(a.floor)}</b> floor</span><span><b>${money(a.cushion)}</b> cushion · <b>${money(a.to_target)}</b> to go</span><span><b class="mint">${money(a.target_balance)}</b></span></div></div>`;
}

// ---------- JOURNAL ----------
function journalAccounts() {
  const set = new Set(S.trades.map(t => (t.account || '').trim()).filter(Boolean));
  S.evals.forEach(e => e.journal_account && set.add(e.journal_account));
  return [...set].sort();
}
function renderJournal() {
  const sel = $('jAccount');
  const accts = journalAccounts();
  if (!S.jAcct) S.jAcct = 'ALL';
  sel.innerHTML = `<option value="ALL">All accounts</option>` + accts.map(a => `<option ${a === S.jAcct ? 'selected' : ''}>${esc(a)}</option>`).join('');
  if (S.jAcct === 'ALL') sel.value = 'ALL';
  $('lAccounts').innerHTML = accts.map(a => `<option value="${esc(a)}">`).join('');
  if (!S.month) { const [y, m] = nyDate().split('-').map(Number); S.month = { y, m }; }
  const { y, m } = S.month;
  const mm = String(m).padStart(2, '0');
  const label = new Date(Date.UTC(y, m - 1, 15)).toLocaleString('en-US', { month: 'long', timeZone: 'UTC' });
  $('jMonth').textContent = label.slice(0, 3) + ' ' + y; $('jMonthName').textContent = label;
  const mine = S.trades.filter(t => S.jAcct === 'ALL' || (t.account || '').trim() === S.jAcct);
  const days = {};
  mine.filter(t => String(t.trade_date).startsWith(`${y}-${mm}`)).forEach(t => { days[t.trade_date] = (days[t.trade_date] || 0) + (+t.realized_pnl || 0); });
  const first = new Date(Date.UTC(y, m - 1, 1)).getUTCDay(), n = new Date(Date.UTC(y, m, 0)).getUTCDate(), today = nyDate();
  let h = ['S', 'M', 'T', 'W', 'T', 'F', 'S'].map(d => `<div class="h">${d}</div>`).join('');
  for (let i = 0; i < first; i++) h += '<div class="d e"></div>';
  for (let d = 1; d <= n; d++) {
    const key = `${y}-${mm}-${String(d).padStart(2, '0')}`, v = days[key];
    const c = v === undefined ? '' : v > 0 ? 'g' : v < 0 ? 'r' : '';
    h += `<div class="d ${c} ${key === today ? 'today' : ''}"><b>${d}</b>${v !== undefined ? `<span>${v === 0 ? '0' : compact(v)}</span>` : ''}</div>`;
  }
  $('jCal').innerHTML = h;
  if (!REDUCE) [...$('jCal').querySelectorAll('.d')].forEach((d, i) => anim(d, [{ opacity: 0, transform: 'scale(.82)' }, { opacity: 1, transform: 'none' }], { duration: 520, delay: 60 + ((i % 7) + Math.floor(i / 7)) * 28, easing: EASE }));
  const vals = Object.values(days), sum = vals.reduce((a, b) => a + b, 0), green = vals.filter(v => v > 0).length;
  $('jMonthSum').innerHTML = vals.length ? `<b class="${cls(sum)}">${signed(sum)}</b> · ${vals.length} day${vals.length === 1 ? '' : 's'} · ${green} green` : 'no trades this month';
  skyDays = Object.keys(days).sort().map(k => [String(+k.slice(8)), days[k]]);
  $('jSkyLbl').textContent = 'P&L SKYLINE · ' + label.slice(0, 3).toUpperCase();
  skyT0 = performance.now();
  renderBook(mine);
}
$('jAccount').addEventListener('change', e => { S.jAcct = e.target.value; renderJournal(); });
$('jPrev').addEventListener('click', () => { const s = S.month; S.month = s.m === 1 ? { y: s.y - 1, m: 12 } : { y: s.y, m: s.m - 1 }; renderJournal(); });
$('jNext').addEventListener('click', () => { const s = S.month; S.month = s.m === 12 ? { y: s.y + 1, m: 1 } : { y: s.y, m: s.m + 1 }; renderJournal(); });

// ---------- JOURNAL: book, stats and tagging ----------
const SETUPS = [['IFVG', 'IFVG'], ['OTE', 'OTE'], ['POWELL_10AM', '10 AM'], ['KLR', 'KLR'], ['ORB', 'ORB'], ['', 'None']];
const CONF = [['LIQUIDITY_SWEEP', 'Liquidity sweep'], ['FVG', 'FVG'], ['IFVG', 'Inverse FVG'], ['PD_ARRAY', 'Premium/discount'], ['OTE_ZONE', 'OTE zone'], ['HTF_FVG', 'HTF FVG'], ['SESSION_LEVEL', 'Session high/low'], ['PDH_PDL', 'PDH/PDL'], ['KEY_OPEN', 'Key open'], ['SMT', 'SMT'], ['DISPLACEMENT', 'Displacement'], ['HTF_BIAS', 'With HTF bias']];
const TARGETS = [['STOP', 'Stopped'], ['T1', 'T1'], ['T2', 'T2'], ['T3', 'T3'], ['MANUAL', 'Manual exit']];
const confName = c => (CONF.find(x => x[0] === c) || [c, c])[1];
const setupName = c => c === 'POWELL_10AM' ? '10 AM' : (c || '');
const pct = v => v == null ? '—' : Math.round(v * 100) + '%';
const bookOf = t => { const b = String(t.trade_mode || 'LIVE').toUpperCase(); return (b === 'PAPER' || b === 'EVAL') ? b : 'LIVE'; };
const bookWord = b => ({PAPER: 'paper', EVAL: 'eval'}[b] || 'live');
async function loadBook() {
  ensureBook();
  try { S.bookStats[S.book] = await api('/journal/stats?book=' + S.book); } catch (e) { /* keep the last numbers */ }
  if (S.screen === 'journal') renderBook(S.jMine || []);
  renderTodayMore();
}
// ---------- TODAY on the iPad: this week, your stats, recent trades ----------
function tradeRow(t) {
  const d = new Date(t.trade_date + 'T12:00:00Z').toLocaleString('en-US', { month: 'short', day: 'numeric', timeZone: 'UTC' });
  const tags = [setupName(t.setup_type), ...(t.confluence_tags || []).map(confName), t.target_reached ? (TARGETS.find(x => x[0] === t.target_reached) || [, ''])[1] : ''].filter(Boolean);
  return `<button class="line tline" data-ix="${t._journal_index}"><span>${d} · ${esc(t.ticker || '')} ${esc(String(t.direction || '').toLowerCase())} <span class="mut">· ${bookOf(t) === 'PAPER' ? 'paper' : 'live'}</span><span class="tags">${tags.length ? esc(tags.join(' · ')) : 'not tagged yet — tap to tag'}</span></span><b class="${cls(t.realized_pnl)}">${signed(t.realized_pnl)}</b></button>`;
}
function renderTodayMore() {
  if (!$('tMore') || getComputedStyle($('tMore')).display === 'none') return;
  const today = nyDate(), dow = new Date(today + 'T12:00:00Z').getUTCDay();
  const mon = Date.parse(today + 'T12:00:00Z') - ((dow + 6) % 7) * 864e5;
  const days = [0, 1, 2, 3, 4].map(k => new Date(mon + k * 864e5).toISOString().slice(0, 10));
  const sums = days.map(dd => S.trades.filter(t => t.trade_date === dd).reduce((a, t) => a + (+t.realized_pnl || 0), 0));
  const counts = days.map(dd => S.trades.filter(t => t.trade_date === dd).length);
  const mx = Math.max(1, ...sums.map(Math.abs)), tot = sums.reduce((a, b) => a + b, 0);
  $('wkTot').innerHTML = `<b class="${cls(tot)}">${signed(tot)}</b> · ${counts.reduce((a, b) => a + b, 0)} trade${counts.reduce((a, b) => a + b, 0) === 1 ? '' : 's'}`;
  $('wkBars').innerHTML = days.map((dd, k) => `<div class="col"><div class="amt ${cls(sums[k])}">${counts[k] ? compact(sums[k]) : '—'}</div><div class="b ${sums[k] > 0 ? 'g' : sums[k] < 0 ? 'r' : ''}" data-f="${counts[k] ? Math.abs(sums[k]) / mx : 0}" style="height:${counts[k] ? Math.max(6, Math.abs(sums[k]) / mx * 82) : 4}px"></div><div class="d ${dd === today ? 'on' : ''}">${['MON', 'TUE', 'WED', 'THU', 'FRI'][k]}</div></div>`).join('');
  ensureBook();
  const o = (S.bookStats[S.book] || {}).overall;
  $('tStatsLbl').textContent = 'Your stats · ' + bookWord(S.book);
  $('tStats').innerHTML = o ? `<div class="mini"><div class="lbl">Win rate</div><div class="v">${pct(o.win_rate)}</div><div class="s">${o.wins}W · ${o.losses}L</div></div>
   <div class="mini"><div class="lbl">Net</div><div class="v ${cls(o.net)}">${Math.abs(o.net) >= 1000 ? (o.net < 0 ? '−' : '+') + '$' + (Math.abs(o.net) / 1000).toFixed(1) + 'k' : signed(o.net, 0)}</div><div class="s">after commission</div></div>
   <div class="mini"><div class="lbl">Avg</div><div class="v ${cls(o.avg)}">${o.avg == null ? '—' : signed(o.avg, 0)}</div><div class="s">per trade</div></div>
   <div class="mini"><div class="lbl">Trades</div><div class="v">${o.n}</div><div class="s">closed</div></div>` : '<div class="mini"><div class="lbl">Stats</div><div class="v mut">…</div></div>';
  const recent = [...S.trades].sort((a, b) => String(b.trade_date).localeCompare(String(a.trade_date)) || String(b.exit_time || b.timestamp || '').localeCompare(String(a.exit_time || a.timestamp || ''))).slice(0, 30);
  $('tRecent').innerHTML = `<div class="line"><span class="lbl">Recent trades</span><span class="mut" style="font-size:11px">tap to tag</span></div>` + (recent.length ? recent.map(tradeRow).join('') : '<div class="empty">No trades yet.</div>');
  $('tRecent').querySelectorAll('[data-ix]').forEach(b => b.addEventListener('click', () => openTags(+b.dataset.ix)));
  fitSoon();
}
// iPad: lists fill the space they are given -- show as many trades as fit, never a half-cut row
function fitList(el) {
  const rows = [...el.querySelectorAll(':scope > .tline')];
  rows.forEach(r => { r.hidden = false; });
  if (!WIDE.matches || !el.offsetParent) return;
  for (let i = rows.length - 1; i >= 0 && el.scrollHeight > el.clientHeight + 1; i--) rows[i].hidden = true;
}
function fitWeek() {
  const box = $('wkBars'); if (!box || !box.offsetParent) return;
  const bars = [...box.querySelectorAll('.b')];
  bars.forEach(b => { b.style.height = '4px'; });  // measure the card's room without the bars pushing it
  const room = Math.max(60, box.clientHeight - 46);
  bars.forEach(b => { const f = +b.dataset.f; b.style.height = f ? Math.max(6, f * room) + 'px' : '4px'; });
}
let fitT = 0;
function fitSoon() { cancelAnimationFrame(fitT); fitT = requestAnimationFrame(() => { fitWeek(); document.querySelectorAll('.fit').forEach(fitList); }); }
window.addEventListener('resize', () => { renderTodayMore(); fitSoon(); });

function ensureBook() { if (!S.book && S.trades.length) { const last = [...S.trades].sort((a, b) => String(b.trade_date).localeCompare(String(a.trade_date)))[0]; S.book = bookOf(last); } if (!S.book) S.book = 'PAPER'; }
function renderBook(mine) {
  ensureBook(); S.jMine = mine;
  $('jBook').querySelectorAll('button').forEach(b => b.classList.toggle('on', b.dataset.v === S.book));
  const st = S.bookStats[S.book];
  const o = st && st.overall;
  if (o) {
    $('jStats').innerHTML = `<div class="mini"><div class="lbl">Win rate</div><div class="v">${pct(o.win_rate)}</div><div class="s">${o.wins}W · ${o.losses}L${o.be ? ' · ' + o.be + ' BE' : ''}</div></div>
     <div class="mini"><div class="lbl">Net P&amp;L</div><div class="v ${cls(o.net)}">${Math.abs(o.net) >= 1000 ? (o.net < 0 ? '−' : '+') + '$' + (Math.abs(o.net) / 1000).toFixed(1) + 'k' : signed(o.net, 0)}</div><div class="s">after commission</div></div>
     <div class="mini"><div class="lbl">Avg / trade</div><div class="v ${cls(o.avg)}">${o.avg == null ? '—' : signed(o.avg, 0)}</div><div class="s">${bookWord(S.book)} book</div></div>
     <div class="mini"><div class="lbl">Trades</div><div class="v">${o.n}</div><div class="s">closed</div></div>`;
    const rows = [...(st.setups || []), st.untagged].filter(x => x && x.n);
    $('jSetups').innerHTML = `<div class="line"><span class="lbl">Setup</span><span class="lbl">n · win · avg</span></div>` + (rows.length ? rows.map(x => `<div class="line"><span>${esc(x.label)}</span><span><span class="mut">${x.n} · </span>${pct(x.win_rate)} · <b class="${cls(x.avg)}">${x.avg == null ? '—' : signed(x.avg, 0)}</b></span></div>`).join('') : '<div class="empty">No closed trades in this book yet.</div>');
  } else { $('jStats').innerHTML = '<div class="mini"><div class="lbl">Stats</div><div class="v mut">…</div></div>'; $('jSetups').innerHTML = ''; }
  const list = mine.filter(t => bookOf(t) === S.book);
  const recent = [...list].sort((a, b) => String(b.trade_date).localeCompare(String(a.trade_date)) || String(b.exit_time || b.timestamp || '').localeCompare(String(a.exit_time || a.timestamp || ''))).slice(0, WIDE.matches ? 30 : 10);
  $('jRecent').innerHTML = recent.length ? recent.map(t => {
    const d = new Date(t.trade_date + 'T12:00:00Z').toLocaleString('en-US', { month: 'short', day: 'numeric', timeZone: 'UTC' });
    const tags = [setupName(t.setup_type), ...(t.confluence_tags || []).map(confName), t.target_reached ? (TARGETS.find(x => x[0] === t.target_reached) || [, ''])[1] : ''].filter(Boolean);
    return `<button class="line tline" data-ix="${t._journal_index}"><span>${d} · ${esc(t.ticker || '')} ${esc(String(t.direction || '').toLowerCase())}${S.jAcct === 'ALL' && t.account ? ` <span class="mut">· ${esc(t.account)}</span>` : ''}<span class="tags">${tags.length ? esc(tags.join(' · ')) : 'not tagged yet — tap to tag'}</span></span><b class="${cls(t.realized_pnl)}">${signed(t.realized_pnl)}</b></button>`;
  }).join('') : `<div class="empty">No ${bookWord(S.book)} trades for this account yet.</div>`;
  $('jRecent').querySelectorAll('[data-ix]').forEach(b => b.addEventListener('click', () => openTags(+b.dataset.ix)));
  fitSoon();
}
$('jBook').addEventListener('click', e => { const v = e.target.dataset && e.target.dataset.v; if (!v || v === S.book) return; S.book = v; renderBook(S.jMine || []); loadBook(); });
let tagIx = -1;
function chipRow(el, items, picked, multi) {
  el.innerHTML = items.map(([v, l]) => `<button type="button" class="chip ${picked.includes(v) ? 'on' : ''}" data-v="${esc(v)}">${esc(l)}</button>`).join('');
  el.onclick = e => {
    const b = e.target.closest('.chip'); if (!b) return;
    if (multi) b.classList.toggle('on');
    else { const was = b.classList.contains('on'); el.querySelectorAll('.chip').forEach(c => c.classList.remove('on')); if (!was || el.id === 'tgSetup') b.classList.add('on'); }
  };
}
function openTags(ix) {
  const t = S.trades.find(x => x._journal_index === ix); if (!t) return;
  tagIx = ix;
  const d = new Date(t.trade_date + 'T12:00:00Z').toLocaleString('en-US', { month: 'short', day: 'numeric', timeZone: 'UTC' });
  $('tgSum').innerHTML = `${d} · ${esc(t.ticker || '')} ${esc(String(t.direction || '').toLowerCase())}${t.entry_time ? ' · ' + esc(String(t.entry_time).slice(0, 5)) : ''} · <b class="${cls(t.realized_pnl)}">${signed(t.realized_pnl)}</b>`;
  chipRow($('tgSetup'), SETUPS, [String(t.setup_type || '').toUpperCase()], false);
  chipRow($('tgConf'), CONF, t.confluence_tags || [], true);
  chipRow($('tgTarget'), TARGETS, t.target_reached ? [t.target_reached] : [], false);
  sheet('tagSheet', true);
}
$('tagClose').addEventListener('click', () => sheet('tagSheet', false));
$('tagSheet').addEventListener('click', e => { if (e.target.id === 'tagSheet') sheet('tagSheet', false); });
$('tgSave').addEventListener('click', async () => {
  const on = id => [...$(id).querySelectorAll('.chip.on')].map(c => c.dataset.v);
  const body = { index: tagIx, setup_type: on('tgSetup')[0] || '', confluence_tags: on('tgConf'), target_reached: on('tgTarget')[0] || '' };
  $('tgSave').disabled = true;
  try { await api('/journal/trade/update', body); sheet('tagSheet', false); toast('Tags saved.'); await loadAll(); await loadBook(); }
  catch (err) { toast(err.message || 'Save failed.'); }
  finally { $('tgSave').disabled = false; }
});

// log trade sheet
const sheet = (id, on) => $(id).classList.toggle('on', on);
function pickTog(group, v) { group.querySelectorAll('button').forEach(b => b.classList.toggle('on', b.dataset.v === v)); }
['lDir', 'lOut'].forEach(id => $(id).addEventListener('click', e => { if (e.target.dataset.v) pickTog($(id), e.target.dataset.v); }));
$('jLog').addEventListener('click', () => {
  const ev = S.evals.find(a => a.active !== false);
  $('lAccount').value = S.jAcct !== 'ALL' ? S.jAcct : (ev ? ev.journal_account : '');
  $('lDate').value = nyDate(); $('lDate').dataset.explicit = 'false';
  $('lPnl').value = ''; $('lNotes').value = ''; $('lSetup').value = '';
  sheet('logSheet', true);
});
$('lDate').addEventListener('change', () => { $('lDate').dataset.explicit = 'true'; });
$('logClose').addEventListener('click', () => sheet('logSheet', false));
$('logSheet').addEventListener('click', e => { if (e.target.id === 'logSheet') sheet('logSheet', false); });
$('logForm').addEventListener('submit', async e => {
  e.preventDefault();
  const pnl = parseFloat($('lPnl').value);
  if (!isFinite(pnl)) { toast('Enter the P&L in dollars.'); return; }
  const out = $('lOut').querySelector('.on').dataset.v;
  const body = {
    account: $('lAccount').value.trim(), ticker: ($('lTicker').value || 'MNQ').trim().toUpperCase(),
    direction: $('lDir').querySelector('.on').dataset.v, trade_mode: 'LIVE',
    realized_pnl: Math.abs(pnl), outcome: pnl === 0 ? 'BREAKEVEN' : out,
    trade_date: $('lDate').value, trade_date_explicit: $('lDate').dataset.explicit === 'true' || $('lDate').value !== nyDate(),
    setup_type: $('lSetup').value, notes: $('lNotes').value.trim(),
  };
  $('lSave').disabled = true;
  try { await api('/journal/add', body); sheet('logSheet', false); toast('Trade saved to your journal.'); await loadAll(); renderJournal(); }
  catch (err) { toast(err.message || 'Save failed.'); }
  finally { $('lSave').disabled = false; }
});

// ---------- BOT ----------
function botHealth(b) {
  if (!b) return { cls: 'warn', text: 'Not linked' };
  if (b.collector_alive === false) return { cls: 'bad', text: 'Bot stopped' };
  if (b.gateway_ok === false) return { cls: 'bad', text: 'Log in to IB Gateway' };
  if (b.stale) return { cls: 'warn', text: 'No report ' + ago(b.received_at) };
  return { cls: '', text: 'Running' };
}
function renderBot() {
  const b = S.bot, h = botHealth(b);
  $('bDot').className = 'dot ' + h.cls; $('bState').textContent = h.text;
  $('botBadge').classList.toggle('on', !!b && h.cls === 'bad');
  if (!b) {
    $('bTitle').textContent = 'TOPSTEP 50K · COMBINE'; $('bBal').textContent = '—'; $('bSub').textContent = 'The bot on your PC hasn’t reported yet';
    $('bAsOf').textContent = ''; $('bFloor').textContent = '—'; $('bTarget').textContent = '—'; $('bDays').textContent = '—'; $('bBest').textContent = '—';
    $('bChecks').innerHTML = [['Status link', '<b class="gold">off</b>'], ['Bot on your PC', 'hasn’t reported yet'], ['Scoreboard', 'every couple of minutes once linked']].map(([k, v]) => `<div class="line"><span class="mut">${k}</span><span>${v}</span></div>`).join('');
    ring.data = null; renderRules(null); return;
  }
  $('bTitle').textContent = 'TOPSTEP 50K · COMBINE #' + b.combine_number;
  setNum($('bBal'), b.balance, 'money0');
  $('bSub').textContent = b.combine_status === 'PASS' ? 'PASSED' : b.combine_status === 'FAIL_MLL' ? 'Hit the floor' : `${money(Math.max(0, b.target - b.balance))} to target · ${money(b.balance - b.floor)} cushion`;
  $('bAsOf').textContent = 'updated ' + ago(b.received_at);
  $('bFloor').textContent = money(b.floor); $('bTarget').textContent = money(b.target);
  $('bDays').innerHTML = `${b.trading_days} <span class="mut" style="font-size:13px;font-weight:500">/ 2 min</span>`;
  $('bBest').textContent = money(b.best_day); $('bBestSub').textContent = 'must stay under ' + money(b.consistency_cap);
  const delay = b.observed_delay_seconds ? Math.round(b.observed_delay_seconds / 60) + ' min delay' : 'live';
  const roll = b.next_roll ? new Date(b.next_roll + 'T12:00:00Z').toLocaleString('en-US', { month: 'short', day: 'numeric', timeZone: 'UTC' }) : '';
  const errs = (b.data_gaps || 0) + (b.alignment_errors || 0) + (b.parity_mismatches || 0);
  $('bChecks').innerHTML = [
    ['Matches backtest', `<b class="${errs ? 'red' : 'mint'}">${esc(b.replay_agreement || '—')}</b>${errs ? ` · ${errs} issue${errs === 1 ? '' : 's'}` : ''}`],
    ['Today', b.today_trades ? `${b.today_trades} trade${b.today_trades === 1 ? '' : 's'} · <b class="${cls(b.session_pnl)}">${signed(b.session_pnl)}</b>` : 'No setup · no trade'],
    ['Data', `IB Gateway · ${esc(String(b.data_mode || '').toLowerCase() || 'delayed')} · ${delay}`],
    roll ? ['Contract switch', `<b class="gold">${roll}</b>`] : null,
  ].filter(Boolean).map(([k, v]) => `<div class="line"><span class="mut">${k}</span><span>${v}</span></div>`).join('');
  const res = b.results || [];
  $('bResults').style.display = res.length ? '' : 'none';
  $('bResults').innerHTML = res.map(r => `<div class="line"><span>Combine #${r.combine_number} · ${esc(r.completed_date || '')}</span><b class="${r.status === 'PASS' ? 'mint' : 'red'}">${r.status === 'PASS' ? 'PASSED' : 'FAILED'}</b></div>`).join('');
  ring.data = { floor: b.floor, target: b.target, balance: b.balance };
  renderRules(b);
}
// iPad: the Combine rules the bot is held to, with where it stands on each
function renderRules(b) {
  const start = 50000, made = b ? b.balance - start : null;
  const rows = [
    ['Profit target', `<b class="mint">+${money(b ? b.target - start : 3000)}</b>`, b ? `${money(Math.max(0, b.target - b.balance))} to go` : 'reach ' + money(53000)],
    ['Max loss', `<b class="red">${money(2000)}</b>`, b ? `floor ${money(b.floor)} · trails your high` : 'trails your high balance'],
    ['Consistency', 'best day under 50%', b ? `best ${money(b.best_day)} · cap ${money(b.consistency_cap)}` : 'of the total profit'],
    ['Trading days', '2 or more', b ? `${b.trading_days} so far` : 'before a pass counts'],
    ['Orders', '<b>none</b>', 'watch-only · it never trades'],
  ];
  $('bRules').innerHTML = `<div class="line"><span class="lbl">Combine rules</span><span class="mut" style="font-size:11px">TopStep 50K${made != null ? ' · ' + signed(made, 0) + ' so far' : ''}</span></div>` +
    rows.map(([k, v, sub]) => `<div class="line"><span>${k}<span class="tags">${sub}</span></span><span>${v}</span></div>`).join('');
}

// ---------- MORE: eval accounts ----------
let editing = -1;
function renderMore() {
  $('mEvals').innerHTML = S.evals.length ? S.evals.map((a, i) => `<button class="line" data-i="${i}" style="width:100%;background:none;border:0;border-top:${i ? '1px solid var(--line)' : '0'};color:inherit;cursor:pointer"><span>${esc(a.name)}${a.active === false ? ' <span class="mut">(hidden)</span>' : ''}</span><span class="mut">${money(a.balance)} ›</span></button>`).join('') : '<div class="mut" style="font-size:13px">None yet.</div>';
  $('mEvals').querySelectorAll('[data-i]').forEach(b => b.addEventListener('click', () => openEval(+b.dataset.i)));
}
function openEval(i) {
  editing = i; const a = i >= 0 ? S.evals[i] : { name: '', journal_account: '', start_balance: 25000, trailing_drawdown: 1000, target_balance: 26500, daily_loss_limit: 0, active: true };
  $('eTitle').textContent = i >= 0 ? 'Edit eval account' : 'New eval account';
  $('eName').value = a.name; $('eJournal').value = a.journal_account; $('eStart').value = a.start_balance; $('eDD').value = a.trailing_drawdown;
  $('eTarget').value = a.target_balance; $('eDLL').value = a.daily_loss_limit || ''; $('eActive').checked = a.active !== false;
  $('eRemove').style.display = i >= 0 ? '' : 'none'; sheet('evalSheet', true);
}
const cfg = a => ({ name: a.name, journal_account: a.journal_account, start_balance: +a.start_balance, trailing_drawdown: +a.trailing_drawdown, target_balance: +a.target_balance, daily_loss_limit: +(a.daily_loss_limit || 0), active: a.active !== false });
async function saveEvals(list) { try { const r = await api('/pocket/eval-accounts', list.map(cfg)); S.evals = r.accounts || []; sheet('evalSheet', false); renderMore(); renderToday(); toast('Saved.'); } catch (e) { toast(e.message || 'Save failed.'); } }
$('mEvalAdd').addEventListener('click', () => openEval(-1));
$('evalClose').addEventListener('click', () => sheet('evalSheet', false));
$('evalForm').addEventListener('submit', e => {
  e.preventDefault();
  const a = { name: $('eName').value.trim(), journal_account: $('eJournal').value.trim(), start_balance: $('eStart').value, trailing_drawdown: $('eDD').value, target_balance: $('eTarget').value, daily_loss_limit: $('eDLL').value || 0, active: $('eActive').checked };
  const list = S.evals.map(cfg); if (editing >= 0) list[editing] = cfg(a); else list.push(cfg(a)); saveEvals(list);
});
$('eRemove').addEventListener('click', () => { if (editing < 0) return; const list = S.evals.map(cfg); list.splice(editing, 1); saveEvals(list); });

// ---------- TALK ----------
let audioCtx = null, analyser = null, level = 0, curAudio = null, rec = null, recStream = null, chunks = [], pending = null;
function setV(state, cls2 = '') { $('vState').textContent = state; $('vDot').className = 'dot ' + cls2; }
function bubble(who, text, extra = '') {
  const d = document.createElement('div'); d.className = 'bub ' + (who === 'me' ? 'me' : 'nv2');
  d.innerHTML = (who === 'me' ? '' : '<div class="who">NOVA</div>') + esc(text) + extra;
  const th = $('vThread'); th.appendChild(d); while (th.children.length > 6) th.removeChild(th.firstChild);
  anim(d, [{ opacity: 0, transform: `translateY(14px) translateX(${who === 'me' ? 10 : -10}px)`, filter: 'blur(6px)' }, { opacity: 1, transform: 'none', filter: 'blur(0)' }], { duration: 560, easing: EASE });
  d.scrollIntoView({ behavior: 'smooth', block: 'end' }); return d;
}
function ensureAudio() { if (!audioCtx) { const A = window.AudioContext || window.webkitAudioContext; if (A) { audioCtx = new A(); analyser = audioCtx.createAnalyser(); analyser.fftSize = 256; } } if (audioCtx && audioCtx.state === 'suspended') audioCtx.resume(); }
function readLevel() { if (!analyser) return 0; const a = new Uint8Array(analyser.frequencyBinCount); analyser.getByteFrequencyData(a); let s = 0; for (const v of a) s += v; return s / a.length / 255; }
function stopSpeech() { if (curAudio) { curAudio.pause(); curAudio = null; } if (window.speechSynthesis) speechSynthesis.cancel(); }
async function speak(text) {
  if (!$('vAloud').checked || !text) return;
  stopSpeech(); ensureAudio();
  if (S.env.gemini_tts_configured) {
    try {
      const res = await fetch('/assistant/speak', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ text }) });
      if (res.ok) {
        const url = URL.createObjectURL(await res.blob()); const a = new Audio(url); curAudio = a;
        if (audioCtx) { try { const src = audioCtx.createMediaElementSource(a); src.connect(analyser); analyser.connect(audioCtx.destination); } catch (e) { /* already wired */ } }
        a.addEventListener('ended', () => { URL.revokeObjectURL(url); if (curAudio === a) { curAudio = null; setV('Ready'); } });
        setV('Speaking', 'warn'); await a.play(); return;
      }
    } catch (e) { curAudio = null; /* fall back to the browser voice */ }
  }
  if (window.speechSynthesis) { const u = new SpeechSynthesisUtterance(text); const gb = speechSynthesis.getVoices().filter(x => /en-GB/i.test(x.lang)); const v = gb.find(x => /ryan|george|thomas|oliver|arthur|daniel|uk english male/i.test(x.name)) || gb[0]; if (v) u.voice = v; u.onend = u.onerror = () => setV('Ready'); setV('Speaking', 'warn'); speechSynthesis.speak(u); }
  else setV('Ready');
}
async function handleText(text) {
  if (!text) return;
  bubble('me', text); setV('Thinking', 'warn');
  try {
    const intent = await api('/assistant/command', { text });
    const d = intent.data || {};
    if (intent.intent === 'ask') await askNova(d.message || text);
    else if (['log_trade', 'add_reflection', 'add_premarket_plan'].includes(intent.intent)) showConfirm(intent);
    else if (intent.intent === 'refuse_order') { bubble('nova', "NOVA doesn't place orders."); speak("NOVA doesn't place orders."); setV('Ready'); }
    else if (intent.intent === 'navigate' || intent.intent === 'journal_filter') {
      const p = intent.intent === 'journal_filter' ? 'journal' : d.page;
      const map = { journal: 'journal', dashboard: 'today', assistant: 'talk' };
      if (map[p]) { go(map[p]); toast('Opened ' + (map[p] === 'today' ? 'Today' : map[p][0].toUpperCase() + map[p].slice(1)) + '.'); }
      else bubble('nova', 'That page lives on the full NOVA site.', ' <a href="/dashboard">Open it ›</a>');
      setV('Ready');
    } else { await askNova(text); }
  } catch (e) { bubble('nova', (e.message || 'Something went wrong.') + (e.code ? ` (${e.code})` : '')); setV('Ready', 'bad'); }
}
async function askNova(message) {
  setV('Thinking', 'warn');
  const r = await api('/assistant/chat', { message });
  const out = String(r.outcome || 'ok'), reply = (r.reply || '').trim();
  if (out === 'ok' && reply) { bubble('nova', reply); speak(reply); if (!$('vAloud').checked) setV('Ready'); }
  else { const msg = reply || 'NOVA did not answer.'; bubble('nova', msg + (r.error_code ? ` (${r.error_code})` : '')); setV('Ready', 'bad'); speak('I cannot answer right now. ' + msg); }
}
const LABELS = { instrument: 'Instrument', direction: 'Direction', entry: 'Entry', exit: 'Exit', size: 'Size', trade_date: 'Date', entry_time: 'Entry time', exit_time: 'Exit time', realized_pnl: 'P&L', outcome: 'Result', setup: 'Setup', notes: 'Notes', period: 'Period', date: 'Date', rating: 'Rating', title: 'Title', summary: 'Summary', went_well: 'Went well', lessons: 'Lessons', improvement: 'Improve', bias: 'Bias', events: 'Events', levels: 'Levels', game_plan: 'Game plan', invalidation: 'Invalidation', risk_limit: 'Risk limit', account: 'Account', book: 'Book' };
function showConfirm(intent) {
  pending = intent; const d = intent.data || {};
  const kind = intent.intent === 'log_trade' ? 'Log this trade?' : intent.intent === 'add_reflection' ? 'Save this reflection?' : 'Save this pre-market plan?';
  const rows = Object.entries(d).filter(([, v]) => v !== '' && v !== null).map(([k, v]) => `<div class="f"><span class="mut">${LABELS[k] || k}</span><span>${esc(k === 'realized_pnl' ? signed(v) : v)}</span></div>`).join('');
  const el = bubble('nova', kind);
  el.classList.add('confirm');
  el.insertAdjacentHTML('beforeend', `<div style="margin-top:8px">${rows || '<div class="mut">Nothing was understood.</div>'}</div><div class="acts"><button class="btn" data-a="save">Save</button><button class="btn ghost" data-a="no">Cancel</button></div>`);
  el.querySelector('[data-a="save"]').addEventListener('click', () => saveIntent(el));
  el.querySelector('[data-a="no"]').addEventListener('click', () => { pending = null; el.querySelector('.acts').remove(); el.insertAdjacentHTML('beforeend', '<div class="mut" style="margin-top:8px">Cancelled. Nothing saved.</div>'); });
  speak(kind); setV('Confirm', 'warn');
}
async function saveIntent(el) {
  if (!pending) return; const intent = pending, d = intent.data || {};
  let route, payload;
  if (intent.intent === 'log_trade') {
    const ev = S.evals.find(a => a.active !== false);
    route = '/journal/add';
    payload = { ticker: d.instrument || 'MNQ', direction: d.direction || 'LONG', entry_price: d.entry, exit_price: d.exit, size: d.size, trade_date: d.trade_date, entry_time: d.entry_time, exit_time: d.exit_time, realized_pnl: d.realized_pnl, outcome: d.outcome, setup_type: d.setup, notes: d.notes, account: ev ? ev.journal_account : '' };
    if (d.trade_date) payload.trade_date_explicit = true;
  } else { route = intent.intent === 'add_reflection' ? '/journal/workspace/reflections' : '/journal/workspace/plans'; payload = { ...d }; }
  Object.keys(payload).forEach(k => { if (payload[k] === '' || payload[k] === null || payload[k] === undefined) delete payload[k]; });
  try {
    await api(route, payload); pending = null;
    el.querySelector('.acts').remove();
    const msg = intent.intent === 'log_trade' ? 'Trade saved to your journal.' : intent.intent === 'add_reflection' ? 'Reflection saved.' : 'Pre-market plan saved.';
    el.insertAdjacentHTML('beforeend', `<div class="mint" style="margin-top:8px">${msg}</div>`); speak(msg); loadAll();
  } catch (e) { toast(e.message || 'Save failed.'); }
}
async function startRec() {
  if (!S.env.openai_stt_configured) { go('talk'); toast('Voice needs OPENAI_API_KEY on the server. You can still type.'); return; }
  if (!navigator.mediaDevices || !window.MediaRecorder) { go('talk'); toast('This browser cannot record audio. Type instead.'); return; }
  stopSpeech(); go('talk');
  try {
    recStream = await navigator.mediaDevices.getUserMedia({ audio: true }); ensureAudio();
    if (audioCtx) { try { audioCtx.createMediaStreamSource(recStream).connect(analyser); } catch (e) { /* ignore */ } }
    chunks = []; const type = MediaRecorder.isTypeSupported('audio/webm;codecs=opus') ? 'audio/webm;codecs=opus' : (MediaRecorder.isTypeSupported('audio/mp4') ? 'audio/mp4' : '');
    rec = type ? new MediaRecorder(recStream, { mimeType: type }) : new MediaRecorder(recStream);
    rec.ondataavailable = e => e.data && e.data.size && chunks.push(e.data);
    rec.onstop = transcribe; rec.start();
    $('micBtn').classList.add('rec'); setV('Listening', 'warn'); $('vHint').textContent = 'Listening… tap the mic again when you’re done';
    rec._cap = setTimeout(stopRec, 60000);
  } catch (e) { toast(e && e.name === 'NotAllowedError' ? 'Allow the microphone for NOVA in your browser settings.' : 'The microphone could not start.'); }
}
function stopRec() { if (!rec || rec.state !== 'recording') return; clearTimeout(rec._cap); rec.stop(); recStream.getTracks().forEach(t => t.stop()); $('micBtn').classList.remove('rec'); setV('Transcribing', 'warn'); $('vHint').textContent = 'Tap the mic and speak'; }
async function transcribe() {
  const blob = new Blob(chunks, { type: rec.mimeType || 'audio/webm' }); rec = null;
  const ext = blob.type.includes('mp4') ? 'mp4' : blob.type.includes('ogg') ? 'ogg' : 'webm';
  const form = new FormData(); form.append('audio', blob, 'nova-pocket.' + ext);
  try {
    const res = await fetch('/assistant/transcribe', { method: 'POST', body: form }); const d = await res.json().catch(() => ({}));
    if (!res.ok) throw new Error(d.error || 'Transcription failed');
    const text = (d.text || '').trim(); if (!text) throw new Error('I didn’t catch that.');
    await handleText(text);
  } catch (e) { bubble('nova', e.message || 'Transcription failed'); setV('Ready', 'bad'); }
}
$('micBtn').addEventListener('click', () => { if (rec && rec.state === 'recording') stopRec(); else startRec(); });
document.querySelectorAll('.chip[data-say]').forEach(c => c.addEventListener('click', () => { ensureAudio(); bubble('me', c.dataset.say); askNova(c.dataset.say).catch(e => { bubble('nova', e.message); setV('Ready', 'bad'); }); }));
$('vAskForm').addEventListener('submit', e => { e.preventDefault(); ensureAudio(); const t = $('vAsk').value.trim(); $('vAsk').value = ''; handleText(t); });
try { const v = localStorage.getItem('pocket.aloud'); if (v !== null) $('vAloud').checked = v === '1'; } catch (e) { /* private mode */ }
$('vAloud').addEventListener('change', () => { try { localStorage.setItem('pocket.aloud', $('vAloud').checked ? '1' : '0'); } catch (e) { /* ignore */ } if (!$('vAloud').checked) stopSpeech(); });

// ---------- 3D ----------
// Ultra Black: the accent is silver/white; green and red stay for P&L and bias.
const GOLD = [215, 215, 215], MINT = [111, 227, 166], RED = [224, 101, 95], CREAM = [242, 242, 242];
const rgba = (c, a) => `rgba(${c[0] | 0},${c[1] | 0},${c[2] | 0},${a})`;
const mix = (a, b, t) => a.map((v, i) => v + (b[i] - v) * t);
const reduce = window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches;
const canv = {};
// Logical size from layout (clientWidth), backing store from the real on-screen size, so the
// drawing stays round at any pixel ratio or page zoom.
function fit(id) { const c = $(id), w = c.clientWidth, h = c.clientHeight; if (!w) return null; const r = c.getBoundingClientRect(), d = Math.min(3, (window.devicePixelRatio || 1) * (r.width / w)); if (c.width !== Math.round(w * d)) { c.width = Math.round(w * d); c.height = Math.round(h * d); } const x = c.getContext('2d'); x.setTransform(d, 0, 0, d, 0, 0); return canv[id] = { x, w, h }; }
function resizeCanvases() { ['cvCore', 'cvSky', 'cvVoice', 'cvRing'].forEach(fit); }
window.addEventListener('resize', resizeCanvases);
function fib(n) { const p = [], g = Math.PI * (3 - Math.sqrt(5)); for (let i = 0; i < n; i++) { const y = 1 - 2 * (i + .5) / n, r = Math.sqrt(1 - y * y), a = g * i; p.push([Math.cos(a) * r, y, Math.sin(a) * r]); } return p; }
function rot(p, ay, ax) { let [x, y, z] = p; const cy = Math.cos(ay), sy = Math.sin(ay); [x, z] = [x * cy + z * sy, -x * sy + z * cy]; const cx = Math.cos(ax), sx = Math.sin(ax); [y, z] = [y * cx - z * sx, y * sx + z * cx]; return [x, y, z]; }
const CP = fib(640), VP = fib(820);
const streams = Array.from({ length: 22 }, (_, i) => ({ a: Math.random() * 6.28, s: .25 + Math.random() * .5, o: Math.random(), k: i % 5 === 0 ? 'm' : i % 3 === 0 ? 'r' : 'g' }));
function drawCore(t) {
  const C = canv.cvCore; if (!C) return; const { x, w, h } = C; x.clearRect(0, 0, w, h);
  const cx = w / 2, cy = h / 2 - 16, R = Math.min(66, h * .34);
  const A = thesisMood === 'bear' ? RED : thesisMood === 'bull' ? MINT : CREAM;
  const g = x.createRadialGradient(cx, cy, 4, cx, cy, R * 1.9); g.addColorStop(0, rgba(A, .20)); g.addColorStop(.45, rgba(GOLD, .08)); g.addColorStop(1, 'rgba(0,0,0,0)'); x.fillStyle = g; x.fillRect(0, 0, w, h);
  for (const [tilt, col, sp] of [[1.15, GOLD, .5], [1.35, MINT, -.35]]) { x.beginPath(); for (let k = 0; k <= 90; k++) { const a = k / 90 * 6.283 + t * sp; const p = rot([Math.cos(a) * R * 1.45, 0, Math.sin(a) * R * 1.45], 0, tilt); const s = 300 / (300 + p[2]); k ? x.lineTo(cx + p[0] * s, cy + p[1] * s) : x.moveTo(cx + p[0] * s, cy + p[1] * s); } x.strokeStyle = rgba(col, .18); x.lineWidth = 1; x.stroke(); }
  const pts = CP.map(p => rot(p, t * .35, .42)).sort((a, b) => b[2] - a[2]);
  for (const p of pts) { const z = p[2], s = 300 / (300 + z * R), depth = (1 - z) / 2, pulse = .5 + .5 * Math.sin(t * 2 + p[1] * 5); const col = mix(GOLD, A, .55 + .45 * Math.sin(p[0] * 3 + t * .7)); x.fillStyle = rgba(depth > .5 ? mix(col, CREAM, .25) : col, .15 + .75 * depth * (.7 + .3 * pulse)); const sz = (.6 + 1.3 * depth) * s; x.fillRect(cx + p[0] * R * s - sz / 2, cy + p[1] * R * s - sz / 2, sz, sz); }
  for (const st of streams) { const c = st.k === 'm' ? MINT : st.k === 'r' ? RED : GOLD; const ph = (t * st.s + st.o) % 1, rr = R * (3.2 - 2.2 * ph), a = st.a + ph * 1.2; const px = cx + Math.cos(a) * rr * 1.25, py = cy + Math.sin(a) * rr * .55; x.fillStyle = rgba(c, Math.sin(ph * 3.14) * .9); x.beginPath(); x.arc(px, py, 1.6, 0, 6.3); x.fill(); }
}
let skyDays = [], skyT0 = performance.now();
function drawSky(t) {
  const C = canv.cvSky; if (!C) return; const { x, w, h } = C; x.clearRect(0, 0, w, h);
  const ay = -.38 + Math.sin(t * .35) * .16, ax = .38, f = 460, cx = w / 2, cy = h * .60;
  const P = (X, Y, Z) => { const p = rot([X, Y, Z], ay, ax); const s = f / (f + p[2]); return [cx + p[0] * s, cy + p[1] * s, p[2]]; };
  x.strokeStyle = 'rgba(48,48,48,.55)'; x.lineWidth = 1;
  for (let i = -6; i <= 6; i++) { const a = P(i * 24, 0, -60), b = P(i * 24, 0, 60); x.beginPath(); x.moveTo(a[0], a[1]); x.lineTo(b[0], b[1]); x.stroke(); }
  for (let j = -2; j <= 2; j++) { const a = P(-150, 0, j * 30), b = P(150, 0, j * 30); x.beginPath(); x.moveTo(a[0], a[1]); x.lineTo(b[0], b[1]); x.stroke(); }
  if (!skyDays.length) { x.fillStyle = rgba(CREAM, .35); x.font = '12px Inter,system-ui'; x.textAlign = 'center'; x.fillText('No trades this month', cx, cy - 20); return; }
  const n = skyDays.length, gap = Math.min(27, 260 / Math.max(1, n)), maxAbs = Math.max(...skyDays.map(d => Math.abs(d[1]))) || 1;
  const grow = Math.min(1, (performance.now() - skyT0) / 1400);
  const bars = skyDays.map(([d, v], i) => ({ d, v, X: (i - (n - 1) / 2) * gap })).sort((a, b) => P(b.X, 0, 0)[2] - P(a.X, 0, 0)[2]);
  for (const b of bars) {
    const H = -b.v / maxAbs * 44 * grow * (1 + .03 * Math.sin(t * 2 + b.X)), col = b.v >= 0 ? MINT : RED, s = Math.min(8, gap * .32);
    const c = [[b.X - s, 0, -s], [b.X + s, 0, -s], [b.X + s, 0, s], [b.X - s, 0, s]].map(q => [q, [q[0], H, q[2]]]);
    const face = (pts, a) => { x.beginPath(); pts.forEach((q, k) => { const p = P(...q); k ? x.lineTo(p[0], p[1]) : x.moveTo(p[0], p[1]); }); x.closePath(); x.fillStyle = rgba(col, a); x.fill(); x.strokeStyle = rgba(col, .55); x.stroke(); };
    face([c[0][0], c[1][0], c[1][1], c[0][1]], .22); face([c[1][0], c[2][0], c[2][1], c[1][1]], .32); face([c[3][0], c[0][0], c[0][1], c[3][1]], .18); face([c[0][1], c[1][1], c[2][1], c[3][1]], .55);
    const top = P(b.X, H, 0), gl = x.createRadialGradient(top[0], top[1], 0, top[0], top[1], 14); gl.addColorStop(0, rgba(col, .35)); gl.addColorStop(1, rgba(col, 0)); x.fillStyle = gl; x.fillRect(top[0] - 14, top[1] - 14, 28, 28);
    const lab = P(b.X, 0, 22); x.fillStyle = rgba(CREAM, .5); x.font = '600 7.5px "JetBrains Mono",monospace'; x.textAlign = 'center'; x.fillText(b.d, lab[0], lab[1] + 9);
  }
}
function drawVoice(t) {
  const C = canv.cvVoice; if (!C) return; const { x, w, h } = C; x.clearRect(0, 0, w, h);
  const cx = w / 2, cy = h / 2 - 8, R = Math.min(84, h * .32);
  const live = readLevel(); level += (live - level) * .25;
  const idle = .12 + .06 * Math.sin(t * 1.3), amp = Math.max(idle, Math.min(1, level * 2.6));
  const g = x.createRadialGradient(cx, cy, 10, cx, cy, R * 1.9); g.addColorStop(0, rgba(GOLD, .16 + .2 * amp)); g.addColorStop(1, 'rgba(0,0,0,0)'); x.fillStyle = g; x.fillRect(0, 0, w, h);
  for (let k = 0; k < 3; k++) { const ph = (t * (.35 + amp * .5) + k / 3) % 1; x.strokeStyle = rgba(GOLD, (1 - ph) * (.15 + .3 * amp)); x.lineWidth = 1; x.beginPath(); x.ellipse(cx, cy, R * (1.05 + ph * .75), R * (1.05 + ph * .75) * .92, 0, 0, 6.3); x.stroke(); }
  const pts = VP.map(p => { const n = Math.sin(p[1] * 7 + t * 5) * Math.cos(p[0] * 5 - t * 3); const k = 1 + .18 * amp * n; return rot([p[0] * k, p[1] * k, p[2] * k], t * .5, .3); }).sort((a, b) => b[2] - a[2]);
  for (const p of pts) { const depth = (1 - p[2]) / 2, s = 320 / (320 + p[2] * R); x.fillStyle = rgba(mix(GOLD, CREAM, depth * .55), .12 + .8 * depth); const sz = (.6 + 1.4 * depth) * s; x.fillRect(cx + p[0] * R * s - sz / 2, cy + p[1] * R * s - sz / 2, sz, sz); }
}
const ring = { data: null };
function drawRing(t) {
  const C = canv.cvRing; if (!C) return; const { x, w, h } = C; x.clearRect(0, 0, w, h);
  const cx = w / 2, cy = h / 2 - 4, R = w > 600 || h > 300 ? Math.min(w * .36, h * .42) : Math.min(118, w * .32), k = .78 + .03 * Math.sin(t * .5);
  const A0 = Math.PI * .78, span = Math.PI * 1.44;
  const P = (a, r = R) => { const yy = Math.sin(a); return [cx + Math.cos(a) * r, cy + yy * r * k, (yy + 1) / 2]; };
  const halo = x.createRadialGradient(cx, cy, 10, cx, cy, R * 1.2); halo.addColorStop(0, rgba(GOLD, .07)); halo.addColorStop(1, 'rgba(0,0,0,0)'); x.fillStyle = halo; x.fillRect(0, 0, w, h);
  for (const [rr, al] of [[R + 14, .07], [R - 16, .06]]) { x.beginPath(); for (let i = 0; i <= 160; i++) { const p = P(A0 + span * i / 160, rr); i ? x.lineTo(p[0], p[1]) : x.moveTo(p[0], p[1]); } x.strokeStyle = rgba(CREAM, al); x.lineWidth = 1; x.stroke(); }
  for (let i = 0; i <= 260; i++) { const p = P(A0 + span * i / 260); x.fillStyle = rgba(CREAM, .10 + .22 * p[2]); const z = 1 + p[2]; x.fillRect(p[0] - z / 2, p[1] - z / 2, z, z); }
  for (let i = 0; i < 26; i++) { const ph = (t * .07 + i / 26) % 1, p = P(A0 + span * ph, R + (i % 2 ? 6 : -6)); x.fillStyle = rgba(GOLD, .5 * Math.sin(ph * 3.14)); x.beginPath(); x.arc(p[0], p[1], 1.1, 0, 6.3); x.fill(); }
  const d = ring.data; if (!d) return;
  const frac = v => Math.max(0, Math.min(1, (v - d.floor) / Math.max(1, d.target - d.floor))), aBal = A0 + span * frac(d.balance);
  for (let i = 0; i <= 140; i++) { const a = A0 + (aBal - A0) * i / 140, p = P(a), q = i / 140; x.fillStyle = rgba(mix(RED, GOLD, q), .75 + .25 * p[2]); x.beginPath(); x.arc(p[0], p[1], 1.6 + 1.4 * p[2], 0, 6.3); x.fill(); }
  const tick = (f, col) => { const a = A0 + span * f, o = P(a, R + 11), i2 = P(a, R - 11); x.strokeStyle = rgba(col, .9); x.lineWidth = 2; x.beginPath(); x.moveTo(o[0], o[1]); x.lineTo(i2[0], i2[1]); x.stroke(); };
  tick(0, RED); tick(1, MINT);
  const b = P(aBal), pul = 1 + .22 * Math.sin(t * 3), gb = x.createRadialGradient(b[0], b[1], 0, b[0], b[1], 16 * pul); gb.addColorStop(0, rgba(CREAM, 1)); gb.addColorStop(.3, rgba(GOLD, .9)); gb.addColorStop(1, rgba(GOLD, 0)); x.fillStyle = gb; x.fillRect(b[0] - 20, b[1] - 20, 40, 40);
}
const DRAW = { today: [['cvCore', drawCore]], journal: [['cvSky', drawSky]], talk: [['cvVoice', drawVoice]], bot: [['cvRing', drawRing]] };
const t0 = performance.now();
function frame(now) {
  if (!document.hidden) { const t = reduce ? 2 : (now - t0) / 1000; (DRAW[S.screen] || []).forEach(([id, fn]) => { if (!canv[id]) fit(id); fn(t); }); }
  if (!reduce || !frame._once) { frame._once = true; requestAnimationFrame(frame); }
}
requestAnimationFrame(frame);
if (reduce) setInterval(() => (DRAW[S.screen] || []).forEach(([id, fn]) => { fit(id); fn(2); }), 1000);

// ---------- boot ----------
resizeCanvases();
requestAnimationFrame(() => moveInd(true));
loadAll().catch(() => {}).finally(() => { reveal($('s-today')); moveInd(true); });
setInterval(() => { if (!document.hidden) loadAll(); }, 60000);
setInterval(() => { if (!document.hidden) loadSetup(); }, 15000);
document.addEventListener('visibilitychange', () => { if (!document.hidden) loadAll(); });
if ('serviceWorker' in navigator) { window.addEventListener('load', () => navigator.serviceWorker.register('/sw.js', { scope: '/' }).catch(() => {})); refreshAlerts(); }
else refreshAlerts();
})();

// Home-screen iPhone apps can end the page above the home indicator while still
// reporting the full bottom safe area, which floated the tab bar mid-screen.
// Measure both and only add the part of the inset the page does not already clear.
function fitSafeBottom() {
  const probe = document.createElement('div');
  probe.style.cssText = 'position:fixed;left:0;bottom:0;width:1px;height:0;padding-bottom:env(safe-area-inset-bottom);visibility:hidden;pointer-events:none';
  document.body.appendChild(probe);
  const inset = probe.offsetHeight;
  probe.remove();
  const standalone = navigator.standalone === true || (window.matchMedia && matchMedia('(display-mode: standalone)').matches);
  const portrait = window.innerHeight >= window.innerWidth;
  const screenH = portrait ? Math.max(screen.height, screen.width) : Math.min(screen.height, screen.width);
  const gap = standalone ? Math.max(0, screenH - window.innerHeight) : 0;
  document.documentElement.style.setProperty('--sab', Math.max(0, inset - gap) + 'px');
}
fitSafeBottom();
window.addEventListener('resize', fitSafeBottom);
window.addEventListener('orientationchange', () => setTimeout(fitSafeBottom, 300));
