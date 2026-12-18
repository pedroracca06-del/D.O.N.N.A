"""ui/trade_guard_banner.py -- Pedro's trade-rule note as a banner on the Today page (2026-12-18).

After each closed trade NOVA checks his rules (1 a session, 2 a day, 10 minutes between trades; services/trade_guard.py)
and the same note that reaches the phone shows at the top of the Today page: "Trade closed -$57.50 · EVAL" /
"NY AM 1/1 used · today 1/2 · next trade after 10:18", in red when a rule was broken. It reads GET /companion/guard
every 60 s with a setTimeout chain, only while the tab is visible. Display only: nothing here places, changes,
cancels or blocks an order.
"""

TRADE_GUARD_CSS = '''
.tgd{display:flex;align-items:center;gap:12px;margin:0 0 12px;padding:10px 14px;border-radius:10px;border:1px solid rgba(160,156,180,.45);background:rgba(160,156,180,.08);color:#ebe8f4}
.tgd[hidden]{display:none}
.tgd.tgd-bad{border-color:rgba(242,54,69,.7);background:rgba(242,54,69,.12)}
.tgd-ic{font-size:18px;flex:none}
.tgd-txt{flex:1;min-width:0}
.tgd-t{font-weight:700;font-size:14px}
.tgd-b{font-size:13px;color:#c9c5d6;margin-top:2px;overflow-wrap:anywhere}
.tgd-x{flex:none;min-width:32px;min-height:32px;border-radius:8px;border:1px solid rgba(255,255,255,.14);background:transparent;color:#ebe8f4;cursor:pointer;font-size:14px}
'''

TRADE_GUARD_JS = '''
// ════════ NOVA TRADE RULES BANNER (ui/trade_guard_banner.py) ════════
var _tgdShownAt = '';
function tgdEsc(s) { return String(s == null ? '' : s).replace(/[&<>"]/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'}[c])); }
function tgdDismissed() { try { return localStorage.getItem('tgd_dismissed') || ''; } catch (e) { return ''; } }
function tgdBox() {
  let b = document.getElementById('tgdBanner');
  if (b) return b;
  const hud = document.getElementById('tdHud');
  if (!hud) return null;
  b = document.createElement('div');
  b.id = 'tgdBanner'; b.className = 'tgd'; b.hidden = true; b.setAttribute('role', 'status');
  hud.insertBefore(b, hud.firstChild);
  b.addEventListener('click', ev => {
    if (!ev.target.closest('.tgd-x')) return;
    try { localStorage.setItem('tgd_dismissed', _tgdShownAt); } catch (e) { /* not kept */ }
    b.hidden = true;
  });
  return b;
}
function tgdRender(notes) {
  const b = tgdBox();
  if (!b) return;
  const n = (notes || [])[0];
  if (!n || tgdDismissed() === n.at) { b.hidden = true; return; }
  _tgdShownAt = n.at;
  const bad = (n.broken || []).length > 0;
  b.className = bad ? 'tgd tgd-bad' : 'tgd';
  b.innerHTML = '<span class="tgd-ic" aria-hidden="true">' + (bad ? '⚠' : '🛡') + '</span><div class="tgd-txt"><div class="tgd-t">' +
    tgdEsc(n.title) + '</div><div class="tgd-b">' + tgdEsc(n.body) + '</div></div>' +
    '<button type="button" class="tgd-x" aria-label="Close this note">✕</button>';
  b.hidden = false;
}
async function tgdPoll() {
  try {
    if (!document.hidden) {
      const r = await fetch('/companion/guard');
      if (r.ok) tgdRender((await r.json()).notes);
    }
  } catch (e) { /* the banner just waits for the next try */ }
  setTimeout(tgdPoll, 60000);
}
tgdPoll();
'''
