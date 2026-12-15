"""ui/tv_alert_banner.py -- the newest NOVA setup alert as a banner on the Today page (Pedro, 2026-12-15).

The same alert that reaches the phone (TradingView app + NOVA Pocket) shows at the top of NOVA's main page:
setup, timeframe, time, entry / stop / TP1, how long ago, and a close button. It reads GET /companion/tv-alerts
(the alerts TradingView sent to NOVA) every 30 s with a setTimeout chain, only while the tab is visible.
Display only: nothing here places, changes or cancels an order.
"""

TV_ALERT_CSS = '''
.tva{display:flex;align-items:center;gap:12px;margin:0 0 12px;padding:10px 14px;border-radius:10px;border:1px solid rgba(213,161,80,.55);background:rgba(213,161,80,.10);color:#ebe8f4}
.tva[hidden]{display:none}
.tva-ic{font-size:18px;color:#d5a150;flex:none}
.tva-txt{flex:1;min-width:0}
.tva-t{font-weight:700;font-size:14px}
.tva-b{font-size:13px;color:#c9c5d6;margin-top:2px;overflow-wrap:anywhere}
.tva-ago{font-family:var(--font-mono,monospace);font-size:11.5px;color:#d5a150;flex:none}
.tva-x{flex:none;min-width:32px;min-height:32px;border-radius:8px;border:1px solid rgba(255,255,255,.14);background:transparent;color:#ebe8f4;cursor:pointer;font-size:14px}
.tva-x:hover{border-color:rgba(213,161,80,.8)}
'''

TV_ALERT_JS = '''
// ════════ NOVA SETUP ALERT BANNER (ui/tv_alert_banner.py) ════════
var _tvaShownAt = '';
var TVA_MAX_AGE_MIN = 90;   // older alerts do not show
function tvaEsc(s) { return String(s == null ? '' : s).replace(/[&<>"]/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'}[c])); }
function tvaDismissed() { try { return localStorage.getItem('tva_dismissed') || ''; } catch (e) { return ''; } }
function tvaBox() {
  let b = document.getElementById('tvaBanner');
  if (b) return b;
  const hud = document.getElementById('tdHud');
  if (!hud) return null;
  b = document.createElement('div');
  b.id = 'tvaBanner'; b.className = 'tva'; b.hidden = true; b.setAttribute('role', 'status');
  hud.insertBefore(b, hud.firstChild);
  b.addEventListener('click', ev => {
    if (!ev.target.closest('.tva-x')) return;
    try { localStorage.setItem('tva_dismissed', _tvaShownAt); } catch (e) { /* not kept */ }
    b.hidden = true;
  });
  return b;
}
function tvaRender(alerts) {
  const b = tvaBox();
  if (!b) return;
  const a = (alerts || []).find(x => x && x.items && x.items.length && !/Test alert/i.test(x.items[0].title || ''));
  const mins = a ? (Date.now() - Date.parse(a.at)) / 60000 : Infinity;
  if (!a || !(mins < TVA_MAX_AGE_MIN) || tvaDismissed() === a.at) { b.hidden = true; return; }
  _tvaShownAt = a.at;
  const ago = mins < 1 ? 'just now' : Math.floor(mins) + ' min ago';
  b.innerHTML = '<span class="tva-ic" aria-hidden="true">⚡</span><div class="tva-txt">' +
    a.items.map(it => '<div class="tva-t">' + tvaEsc(it.title) + '</div><div class="tva-b">' + tvaEsc(it.body) + '</div>').join('') +
    '</div><span class="tva-ago">' + ago + '</span><button type="button" class="tva-x" aria-label="Close this alert">✕</button>';
  b.hidden = false;
}
async function tvaPoll() {
  try {
    if (!document.hidden) {
      const r = await fetch('/companion/tv-alerts');
      if (r.ok) tvaRender((await r.json()).alerts);
    }
  } catch (e) { /* the banner just waits for the next try */ }
  setTimeout(tvaPoll, 30000);
}
tvaPoll();
'''
