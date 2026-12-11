"""ui/nova_frame.py -- every page wears the Today frame (Pedro, 2026-12-10).

Pedro: "Like Today, everywhere." Today has its own HUD header (NOVA wordmark,
pill menu, big New York clock) on the midnight starfield. This module gives
every other page the same header and look, and hides the old shell chrome
(sidebar, top bar, live line, footer) the same way Today already does. The old
elements stay in the DOM (ids, voice mic, tests), they are only not shown.

No timers of its own: the clock mirrors Today's #tdClock / #tdDate, which the
existing 1 s dashClock tick keeps current on every page.
"""
from ui.simplify import ALL_PAGES, NAV_PAGES_VISIBLE, SETTINGS_PAGE, _esc


def _frame_nav_html() -> str:
    out = []
    for key, label in ALL_PAGES:
        if key in NAV_PAGES_VISIBLE:
            out.append(f'        <button type="button" data-go="{key}">{_esc(label)}</button>')
        elif key == SETTINGS_PAGE:
            out.append(f'        <button type="button" class="hud-gear" data-go="{key}" aria-label="{label}" title="{label}"></button>')
        else:
            out.append(f'        <button type="button" data-go="{key}" hidden>{_esc(label)}</button>')
    return '\n'.join(out)


FRAME_HTML = '''
  <!-- Shared Today-style frame for every page except Today (which has its own). -->
  <header class="hud-top nova-frame" id="novaFrame">
    <div class="hud-brand"><b>NOVA</b><small id="nfPage">/ OVERVIEW</small><span>Your trading command center</span></div>
    <div class="hud-nav" id="nfNav" role="group" aria-label="Pages">
''' + _frame_nav_html() + '''
    </div>
    <div class="hud-clock" aria-label="New York time"><b id="nfClock">--:--</b><span id="nfDate">&mdash;</span></div>
  </header>
'''

FRAME_CSS = '''
/* ---- Today frame on every page ---- */
.app-shell .sidebar,.app-shell .mc-topbar,.app-shell .mc-liveline,.app-shell .footer,
.app-shell .content-header,.app-shell .live-strip-row{display:none!important}
.app-shell .main-content{margin-left:0!important;width:100%;max-width:none}
.wrap{max-width:none!important;padding:22px 34px 48px!important}
.wrap:has(> #page-today.active){padding:0!important}
.nova-frame{margin:0 0 26px;--hud-line:rgba(255,255,255,.09);--hud-text:#ebe8f4;--hud-mute:#8b879c;--hud-dim:#5b586a;--hud-core:170,120,255;color:var(--hud-text)}
.wrap:has(> #page-today.active) .nova-frame{display:none}
.nova-frame .hud-brand small{text-transform:uppercase}
/* the page's own big title duplicates "NOVA / PAGE": keep it quiet */
.app-shell .page:not(#page-today) h1{font-size:22px;font-weight:600;letter-spacing:.01em}
/* panels float on the starfield like the Today HUD */
.app-shell .page:not(#page-today) :is(.card,.panel,.jn-dash-panel,.jn-review,.jn-ledger-wrap,.jn-breakdown,.jn-daily,.jst-card,.jst-sec,.ni-card,.ov-card,.st-card,.settings-card,.td-card,.news-card,.pipe-card){
  background:rgba(9,8,17,.62)!important;border:1px solid rgba(167,139,250,.14)!important;border-radius:8px;box-shadow:none!important;backdrop-filter:blur(2px)}
@media(max-width:900px){.wrap{padding:16px 16px 40px!important}}
'''

FRAME_JS = '''
var NOVA_FRAME_NAMES = {today: 'Home', dashboard: 'Overview', journal: 'Journal', assistant: 'Intelligence', news: 'News', pipeline: 'Pipeline', settings: 'Settings'};
function novaFrameSync() {
  const pg = document.querySelector('.page.active'), key = pg ? pg.id.replace('page-', '') : '';
  const lab = document.getElementById('nfPage');
  if (lab) lab.textContent = '/ ' + String(NOVA_FRAME_NAMES[key] || key).toUpperCase();
  document.querySelectorAll('#nfNav button[data-go]').forEach(b => {
    const on = b.getAttribute('data-go') === key;
    b.classList.toggle('on', on);
    if (on) b.setAttribute('aria-current', 'page'); else b.removeAttribute('aria-current');
  });
}
function novaFrameTick() {
  const c = document.getElementById('tdClock'), d = document.getElementById('tdDate');
  const fc = document.getElementById('nfClock'), fd = document.getElementById('nfDate');
  if (c && fc && fc.innerHTML !== c.innerHTML) fc.innerHTML = c.innerHTML;
  if (d && fd && fd.textContent !== d.textContent) fd.textContent = d.textContent;
}
(function novaFrameWire() {
  const nav = document.getElementById('nfNav');
  if (nav) nav.addEventListener('click', ev => {
    const b = ev.target.closest('button[data-go]');
    if (!b) return;
    const t = document.querySelector('.tab-btn[data-page="' + b.getAttribute('data-go') + '"]');
    if (t) t.click();
    novaFrameSync();
  });
  if (typeof MutationObserver !== 'undefined') {
    document.querySelectorAll('.page').forEach(p => new MutationObserver(novaFrameSync).observe(p, {attributes: true, attributeFilter: ['class']}));
    const c = document.getElementById('tdClock');
    if (c) new MutationObserver(novaFrameTick).observe(c, {childList: true, characterData: true, subtree: true});
  }
  novaFrameSync(); novaFrameTick();
})();
'''
