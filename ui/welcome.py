"""ui/welcome.py -- the entrance (Pedro, 2026-12-10: "every time I enter, transport me in; welcome Pedro").

First open of the app in a browser session: a hyperspace jump. Stars streak out of the centre,
slow down, "Good afternoon, Pedro" fades in with one line about the day, then the starfield
settles and the page glides in. Every later page switch: a short warp (about half a second)
and the page glides in.

Click or any key skips it. prefers-reduced-motion gets a plain 0.8 s fade. requestAnimationFrame
only (no setInterval). It draws on its own canvas over the page and removes itself when done.
"""

WELCOME_HTML = '''
  <div class="nv-warp" id="nvWarp" aria-hidden="true">
    <canvas id="nvWarpCanvas"></canvas>
    <div class="nv-hello" id="nvHello"><b id="nvHelloText">Welcome back, Pedro</b><span id="nvHelloLine"></span><small>click to skip</small></div>
  </div>
'''

WELCOME_CSS = '''
.nv-warp{position:fixed;inset:0;z-index:9000;background:#030308;display:none;cursor:pointer}
.nv-warp.on{display:block}
.nv-warp canvas{position:absolute;inset:0;width:100%;height:100%;display:block}
.nv-hello{position:absolute;left:50%;top:50%;transform:translate(-50%,-50%);text-align:center;opacity:0;transition:opacity .7s ease,transform .9s ease;pointer-events:none;width:90%}
.nv-hello.show{opacity:1;transform:translate(-50%,-56%)}
.nv-hello b{display:block;font-family:var(--font-display);font-weight:300;font-size:46px;letter-spacing:.06em;color:#f3f0ff;text-shadow:0 0 28px rgba(167,139,250,.55)}
.nv-hello span{display:block;margin-top:14px;font-family:var(--font-mono);font-size:13px;letter-spacing:.14em;text-transform:uppercase;color:#b9b2d8}
.nv-hello small{display:block;margin-top:26px;font-family:var(--font-mono);font-size:9.5px;letter-spacing:.2em;text-transform:uppercase;color:#4d4a60}
.nv-warp.out{opacity:0;transition:opacity .7s ease}
.page.nv-glide{animation:nvGlide .7s cubic-bezier(.2,.7,.2,1) both}
@keyframes nvGlide{from{opacity:0;transform:scale(.985) translateY(10px);filter:blur(3px)}to{opacity:1;transform:none;filter:none}}
@media (prefers-reduced-motion:reduce){.page.nv-glide{animation:none}.nv-hello{transition:opacity .4s}}
'''

WELCOME_JS = '''
var _nvWarp = {run: false, t0: 0, last: 0, stars: null, mode: 'full', speed: 0, done: null, greeted: false};
function nvGreeting() {
  let h = 12;
  try { h = parseInt(new Date().toLocaleString('en-US', {timeZone: 'America/New_York', hour: 'numeric', hour12: false}), 10); } catch (e) { h = new Date().getHours(); }
  return (h < 5 ? 'Good evening' : h < 12 ? 'Good morning' : h < 18 ? 'Good afternoon' : 'Good evening') + ', Pedro';
}
function nvDayLine() {
  const parts = [];
  try {
    parts.push(new Date().toLocaleDateString('en-US', {timeZone: 'America/New_York', weekday: 'long', month: 'long', day: 'numeric'}));
    const g = window._tdGuard;
    if (g && g.limit) parts.push(g.losses + ' of ' + g.limit + ' losses today');
    if (typeof tdOrbEvents === 'function') { const n = tdNy(), nx = tdOrbEvents().find(e => e.m >= n.mod); if (nx) parts.push('next: ' + nx.title.slice(0, 26) + ' ' + tdFmt(nx.m)); }
  } catch (e) { /* the line is a nicety; never block the entrance */ }
  return parts.join(' · ');
}
function nvWarpStars(n) {
  const s = [];
  for (let i = 0; i < n; i++) s.push({x: (Math.random() - 0.5) * 2, y: (Math.random() - 0.5) * 2, z: Math.random(), pz: 0, c: Math.random() < 0.18 ? 1 : 0});
  return s;
}
function nvWarpFrame(ts) {
  const w = _nvWarp, el = document.getElementById('nvWarp'), c = document.getElementById('nvWarpCanvas');
  if (!el || !c || !w.run) return;
  if (!w.t0) w.t0 = ts;
  const t = (ts - w.t0) / 1000, dt = w.last ? Math.min(0.05, (ts - w.last) / 1000) : 0.016; w.last = ts;
  const dpr = Math.min(window.devicePixelRatio || 1, 2), W = Math.round(innerWidth * dpr), H = Math.round(innerHeight * dpr);
  if (c.width !== W || c.height !== H) { c.width = W; c.height = H; }
  const g = c.getContext('2d'), cx = W / 2, cy = H / 2, k = Math.max(W, H) * 0.55;
  const full = w.mode === 'full', T = full ? 3.4 : 0.55;
  // speed: surge, cruise, then brake to a stop (full); one quick pulse (short)
  w.speed = full ? (t < 1.2 ? 0.2 + 2.6 * (t / 1.2) : t < 1.9 ? 2.8 : Math.max(0.02, 2.8 * (1 - (t - 1.9) / 1.1))) : 2.2 * Math.sin(Math.min(1, t / T) * Math.PI);
  g.fillStyle = 'rgba(3,3,8,' + (full ? 0.32 : 0.45) + ')'; g.fillRect(0, 0, W, H);
  const glow = g.createRadialGradient(cx, cy, 0, cx, cy, k * 0.9);
  glow.addColorStop(0, 'rgba(120,80,220,' + (0.10 * Math.min(1, w.speed)).toFixed(3) + ')'); glow.addColorStop(1, 'rgba(0,0,0,0)');
  g.fillStyle = glow; g.fillRect(0, 0, W, H);
  w.stars.forEach(s => {
    s.pz = s.z; s.z -= w.speed * dt * 0.55;
    if (s.z <= 0.02) { s.x = (Math.random() - 0.5) * 2; s.y = (Math.random() - 0.5) * 2; s.z = 1; s.pz = 1; return; }
    const x = cx + s.x / s.z * k * 0.5, y = cy + s.y / s.z * k * 0.5, px = cx + s.x / s.pz * k * 0.5, py = cy + s.y / s.pz * k * 0.5;
    const a = Math.min(1, (1 - s.z) * 1.4);
    g.strokeStyle = s.c ? 'rgba(196,181,253,' + a.toFixed(2) + ')' : 'rgba(236,232,250,' + a.toFixed(2) + ')';
    g.lineWidth = Math.max(0.6, (1 - s.z) * 2.2) * dpr; g.lineCap = 'round';
    g.beginPath(); g.moveTo(px, py); g.lineTo(x, y); g.stroke();
  });
  if (full && t > 1.5 && !w.greeted) {
    w.greeted = true;
    const hb = document.getElementById('nvHelloText'), hl = document.getElementById('nvHelloLine'), hh = document.getElementById('nvHello');
    if (hb) hb.textContent = nvGreeting();
    if (hl) hl.textContent = nvDayLine();
    if (hh) hh.classList.add('show');
  }
  if (t >= T + (full ? 0.9 : 0)) { nvWarpEnd(); return; }
  requestAnimationFrame(nvWarpFrame);
}
function nvWarpEnd() {
  const w = _nvWarp, el = document.getElementById('nvWarp');
  if (!w.run) return;
  w.run = false;
  if (el) { el.classList.add('out'); setTimeout(() => { el.classList.remove('on', 'out'); const hh = document.getElementById('nvHello'); if (hh) hh.classList.remove('show'); }, 700); }
  const pg = document.querySelector('.page.active');
  if (pg) { pg.classList.remove('nv-glide'); void pg.offsetWidth; pg.classList.add('nv-glide'); }
}
function nvWarpStart(mode) {
  const el = document.getElementById('nvWarp');
  if (!el) return;
  const reduce = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  const w = _nvWarp;
  w.mode = mode; w.t0 = 0; w.last = 0; w.greeted = false; w.run = true;
  w.stars = nvWarpStars(mode === 'full' ? 900 : 420);
  if (reduce) {
    if (mode !== 'full') { w.run = false; return; }
    el.classList.add('on'); const hb = document.getElementById('nvHelloText'), hl = document.getElementById('nvHelloLine'), hh = document.getElementById('nvHello');
    if (hb) hb.textContent = nvGreeting(); if (hl) hl.textContent = nvDayLine(); if (hh) hh.classList.add('show');
    setTimeout(nvWarpEnd, 1400); return;
  }
  el.classList.add('on');
  requestAnimationFrame(nvWarpFrame);
}
(function nvWelcomeWire() {
  const el = document.getElementById('nvWarp');
  if (!el) return;
  el.addEventListener('click', nvWarpEnd);
  document.addEventListener('keydown', () => { if (_nvWarp.run && _nvWarp.mode === 'full') nvWarpEnd(); });
  let seen = false;
  try { seen = sessionStorage.getItem('nv_welcomed') === '1'; sessionStorage.setItem('nv_welcomed', '1'); } catch (e) { seen = false; }
  // full jump on the first open of a browser session, a short one after that (e.g. a reload)
  nvWarpStart(seen ? 'short' : 'full');
  // every page switch: a short warp and the page glides in
  document.querySelectorAll('.tab-btn[data-page]').forEach(b => b.addEventListener('click', () => { if (!b.classList.contains('active') || !_nvWarp.run) nvWarpStart('short'); }));
})();
'''
