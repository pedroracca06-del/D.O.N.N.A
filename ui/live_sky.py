"""ui/live_sky.py -- the midnight sky is alive (Pedro, 2026-12-10).

Pedro: "i want the background with the stars to be live and move."

One fixed canvas behind every page:
  * three depth layers of stars drift slowly right-to-left (far = slowest),
  * stars twinkle on their own rhythm,
  * the sky leans a little with the mouse (parallax by depth),
  * now and then a shooting star crosses.

requestAnimationFrame only (no timers), paused while the tab is hidden, and a
still sky for prefers-reduced-motion. The static star tiles from the midnight
theme stay as the fallback and are hidden once the canvas is running.
"""

LIVE_SKY_HTML = '''
  <canvas id="nvSky" aria-hidden="true"></canvas>
'''

LIVE_SKY_CSS = '''
/* ---- live midnight sky ---- */
#nvSky{position:fixed;inset:0;width:100vw;height:100vh;z-index:0;pointer-events:none;display:block}
html.nv-sky-on body::before{display:none!important}
'''

LIVE_SKY_JS = '''
(function nvSkyInit() {
  const cv = document.getElementById('nvSky');
  if (!cv || !cv.getContext) return;
  const ctx = cv.getContext('2d');
  const still = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  const TINTS = ['255,255,255', '255,255,255', '255,255,255', '220,208,255', '206,222,255', '196,170,255'];
  // depth layers: far is many, tiny, slow; near is few, brighter, faster
  const LAYERS = [
    {density: 0.00016, rmin: 0.25, rmax: 0.6, amin: 0.18, amax: 0.55, speed: 4, lean: 5},
    {density: 0.00007, rmin: 0.45, rmax: 0.95, amin: 0.3, amax: 0.8, speed: 9, lean: 12},
    {density: 0.000022, rmin: 0.8, rmax: 1.5, amin: 0.55, amax: 1.0, speed: 18, lean: 22},
  ];
  let W = 0, H = 0, dpr = 1, stars = [], shoot = null, nextShoot = 0, last = 0, mx = 0, my = 0, lx = 0, ly = 0, raf = 0;
  function build() {
    dpr = Math.min(window.devicePixelRatio || 1, 2);
    W = window.innerWidth; H = window.innerHeight;
    cv.width = Math.round(W * dpr); cv.height = Math.round(H * dpr);
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    stars = [];
    LAYERS.forEach((L, li) => {
      const n = Math.round(W * H * L.density);
      for (let i = 0; i < n; i++) {
        stars.push({
          x: Math.random() * W, y: Math.random() * H, li: li,
          r: L.rmin + Math.random() * (L.rmax - L.rmin),
          a: L.amin + Math.random() * (L.amax - L.amin),
          tw: 0.4 + Math.random() * 1.6, ph: Math.random() * 6.283,
          c: TINTS[Math.floor(Math.random() * TINTS.length)],
        });
      }
    });
  }
  function drawStar(s, t) {
    const L = LAYERS[s.li];
    const twinkle = 0.62 + 0.38 * Math.sin(t * s.tw + s.ph);
    let x = s.x - lx * L.lean, y = s.y - ly * L.lean;
    x = ((x % W) + W) % W; y = ((y % H) + H) % H;
    const a = s.a * twinkle;
    ctx.fillStyle = 'rgba(' + s.c + ',' + a.toFixed(3) + ')';
    ctx.beginPath(); ctx.arc(x, y, s.r, 0, 6.283); ctx.fill();
    if (s.r > 1.1 && a > 0.6) {
      // a soft halo on the brightest near stars
      ctx.fillStyle = 'rgba(' + s.c + ',' + (a * 0.12).toFixed(3) + ')';
      ctx.beginPath(); ctx.arc(x, y, s.r * 3.2, 0, 6.283); ctx.fill();
    }
  }
  function drawShoot(dt) {
    if (!shoot) return;
    shoot.life += dt;
    const k = shoot.life / shoot.dur;
    if (k >= 1) { shoot = null; return; }
    const hx = shoot.x + shoot.vx * shoot.life, hy = shoot.y + shoot.vy * shoot.life;
    const tx = hx - shoot.vx * 0.12, ty = hy - shoot.vy * 0.12;
    const fade = Math.sin(k * 3.1416);
    const g = ctx.createLinearGradient(hx, hy, tx, ty);
    g.addColorStop(0, 'rgba(235,225,255,' + (0.9 * fade).toFixed(3) + ')');
    g.addColorStop(1, 'rgba(167,139,250,0)');
    ctx.strokeStyle = g; ctx.lineWidth = 1.3; ctx.lineCap = 'round';
    ctx.beginPath(); ctx.moveTo(hx, hy); ctx.lineTo(tx, ty); ctx.stroke();
  }
  function frame(now) {
    raf = 0;
    const t = now / 1000, dt = last ? Math.min(0.05, t - last) : 0;
    last = t;
    // the whole sky drifts slowly; each layer at its own speed
    stars.forEach(s => { s.x -= LAYERS[s.li].speed * dt; });
    // ease toward the mouse lean
    lx += (mx - lx) * Math.min(1, dt * 1.8); ly += (my - ly) * Math.min(1, dt * 1.8);
    ctx.clearRect(0, 0, W, H);
    for (let i = 0; i < stars.length; i++) drawStar(stars[i], t);
    if (!shoot && t > nextShoot) {
      if (nextShoot) {
        const ang = 0.35 + Math.random() * 0.35, sp = 520 + Math.random() * 380;
        shoot = {x: W * (0.25 + Math.random() * 0.7), y: H * Math.random() * 0.45, vx: -Math.cos(ang) * sp, vy: Math.sin(ang) * sp, life: 0, dur: 0.9 + Math.random() * 0.5};
      }
      nextShoot = t + 9 + Math.random() * 14;
    }
    drawShoot(dt);
    if (!document.hidden) raf = requestAnimationFrame(frame);
  }
  function start() { if (!raf && !still) { last = 0; raf = requestAnimationFrame(frame); } }
  build();
  document.documentElement.classList.add('nv-sky-on');
  if (still) { ctx.clearRect(0, 0, W, H); stars.forEach(s => drawStar(s, 0)); }
  else start();
  window.addEventListener('resize', () => { build(); if (still) stars.forEach(s => drawStar(s, 0)); });
  window.addEventListener('mousemove', ev => {
    mx = (ev.clientX / Math.max(1, W) - 0.5) * 2; my = (ev.clientY / Math.max(1, H) - 0.5) * 2;
  }, {passive: true});
  window.nvSkyShoot = () => { nextShoot = 0.001; };
  document.addEventListener('visibilitychange', () => { if (!document.hidden) start(); });
})();
'''
