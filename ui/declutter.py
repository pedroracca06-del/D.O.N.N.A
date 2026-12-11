"""ui/declutter.py -- less on each page, deeper black, brighter purple (Pedro, 2026-12-10).

Pedro: Pipeline, Journal and News "are just doing too much"; keep a purple undertone but make the
black deeper and the accent pop. Everything here hides or moves existing elements; nothing is
deleted, every id and renderer keeps working.

  Pipeline: one summary line + the recent decisions. Clicking a decision opens its gates.
  Journal:  Trade Log = the list and the selected trade, filters cut to Live/Paper and period.
            Charts = cumulative P&L with drawdown, daily P&L, the P&L calendar and the
            performance breakdown (moved here from the Trade Log).
  News:     the News field galaxy and Now reading on top; headlines and the macro week below.
"""

DECLUTTER_CSS = '''
/* ---- deeper black, purple undertone, brighter accent ---- */
html{background:#040208!important}
html body,html:not([data-theme="light"]) body{
  background:radial-gradient(1300px 620px at 50% -240px,rgba(109,40,217,.30),transparent 70%),
             radial-gradient(900px 520px at 90% 115%,rgba(76,29,149,.18),transparent 70%),#040208!important;background-attachment:fixed!important}
:root,html[data-theme="dark"]{--bg:#040208;--bg2:#06030c;--panel:#0b0714;--panel2:#100a1d;
  --mn-accent:#b794ff;--mn-accent-soft:rgba(183,148,255,.14);--mn-accent-line:rgba(183,148,255,.42);--gold:#b794ff}
.hud-nav button.on{color:#fff!important;border-color:rgba(183,148,255,.75)!important;background:rgba(139,92,246,.28)!important;box-shadow:0 0 18px rgba(139,92,246,.45)}
.hud-clock b i{color:#c4a8ff!important;text-shadow:0 0 14px rgba(167,139,250,.6)}
.app-shell .page:not(#page-today) :is(.card,.panel,.jn-dash-panel,.jn-review,.jn-ledger-wrap,.jn-breakdown,.jn-daily,.jst-card,.jst-sec,.mk-panel,.pl-panel,.pl-stage,.pl-ledger){
  background:rgba(10,6,19,.72)!important;border-color:rgba(183,148,255,.2)!important}
/* Journal workspaces: a glowing glass capsule instead of plain underlined text */
#page-journal .jn-work-tabs{display:inline-flex!important;width:max-content!important;max-width:100%;align-self:flex-start;gap:4px!important;padding:5px!important;margin:4px 0 18px;border:1px solid rgba(183,148,255,.2)!important;border-radius:999px;
  background:linear-gradient(180deg,rgba(24,16,44,.85),rgba(10,7,20,.85))!important;box-shadow:inset 0 1px 0 rgba(255,255,255,.05),0 12px 34px rgba(0,0,0,.45),0 0 40px rgba(109,40,217,.12);overflow:visible}
#page-journal .jn-work-tabs button{min-height:36px!important;margin:0!important;padding:0 20px!important;border:0!important;border-radius:999px!important;background:transparent!important;color:#8b88a3!important;
  font-family:var(--font-mono)!important;font-size:11px!important;font-weight:500!important;letter-spacing:1.6px;text-transform:uppercase;box-shadow:none!important;transition:color .2s,background .25s,box-shadow .25s}
#page-journal .jn-work-tabs button:hover{color:#ece8fa!important;background:rgba(167,139,250,.08)!important}
#page-journal .jn-work-tabs button.active{color:#fff!important;background:linear-gradient(180deg,rgba(167,120,255,.5),rgba(109,40,217,.38))!important;
  box-shadow:inset 0 0 0 1px rgba(205,180,255,.55),inset 0 1px 0 rgba(255,255,255,.22),0 0 24px rgba(139,92,246,.55)!important;text-shadow:0 0 10px rgba(220,200,255,.6)}
#jNotesSeg{border-radius:999px!important}
.jn-chip.active,.jst-seg button.on{border-color:rgba(183,148,255,.7)!important;color:#fff!important;background:rgba(139,92,246,.22)!important}

/* ---- Pipeline: summary + recent decisions; gates open on click ---- */
#jWorkView-pipeline>#page-pipeline{display:block!important;padding:0!important;margin:0!important;animation:none!important}
/* the gate strip can be 20+ gates long: it scrolls inside its card, the page never gets wider than the screen */
#jWorkView-pipeline,#jWorkView-pipeline>#page-pipeline,#jWorkView-pipeline .pl-stack,#jWorkView-pipeline .pl-stage,#jWorkView-pipeline .pl-ledger{min-width:0!important;max-width:100%!important;box-sizing:border-box}
#jWorkView-pipeline .pl-strip-frame{overflow-x:auto!important;max-width:100%;scrollbar-width:thin}
#jWorkView-pipeline .pl-node{flex:0 0 176px!important;min-width:176px!important}
#jWorkView-pipeline .pl-stage,#jWorkView-pipeline .pl-ledger{overflow:hidden}
#jWorkView-pipeline .pl-identity h1,#jWorkView-pipeline .pl-identity h2{font-size:18px!important}
#page-pipeline .pl-analytics{display:none!important}
#page-pipeline .pl-stack{display:flex;flex-direction:column}
#page-pipeline .pl-ledger{order:2}
#page-pipeline .pl-stage{order:3;display:none}
#page-pipeline.pl-open .pl-stage{display:block}
/* the newest decision opens by default, its gates above the list: no empty page */
#page-pipeline.pl-open .pl-stage{order:2;margin:0 0 16px!important}
#page-pipeline.pl-open .pl-ledger{order:3}
.pl-sum{order:1;margin:4px 0 14px;font-family:var(--font-mono);font-size:12px;letter-spacing:.6px;color:#8b88a3}
.pl-sum b{color:#ece8fa;font-weight:500}.pl-sum .up{color:#7be3a4}.pl-sum .down{color:#ff8b8b}

/* ---- Journal: Trade Log = list + selected trade ---- */
#jFilterBar .jn-fgroup:is(:has(#jnfg-account),:has(#jnfg-outcome),:has(#jnfg-instrument),:has(#jnfg-regime)){display:none!important}
#jWorkView-trades .jn-right > .jn-breakdown,#jWorkView-trades .jn-left > .jn-daily{display:none!important}
/* Charts = cumulative P&L, calendar, daily P&L, breakdown */
#jWorkView-dashboard :is(#jnRail,#jnRailNote,.jn-mc-panel,.jn-dec-panel,.jn-recent-panel){display:none!important}
/* Charts keeps only the 'Reset all trades' button from the old toolbar (Pedro wants it back) */
#jWorkView-dashboard .jn-dashboard-toolbar{display:flex!important;justify-content:flex-end;grid-column:1/-1!important;grid-row:1;margin:-6px 0 -4px}
#jWorkView-dashboard .jn-dashboard-toolbar .jn-dash-controls{display:none!important}
#jWorkView-dashboard .jn-dash-panel:has(#jnHeat),#jWorkView-dashboard .jn-dashboard-side{display:none!important}
#jWorkView-dashboard .jn-mcs{display:block!important}
#jWorkView-dashboard .jn-mcs > .jn-equity-panel{width:100%}
#jWorkView-dashboard .jn-moved{margin-top:16px}
/* Charts: four panels in a 2x2 grid so every chart fills its card (no dead space beside them) */
#jWorkView-dashboard.active{display:grid!important;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:16px;align-items:stretch}
#jWorkView-dashboard>:not(.jn-mcs):not(.jn-dashboard-grid):not(.jn-moved){grid-column:1/-1}
#jWorkView-dashboard .jn-dashboard-grid{display:contents!important}
#jWorkView-dashboard .jn-mcs{grid-column:1;grid-row:2;margin:0!important}
#jWorkView-dashboard .jn-dashboard-grid>.jn-dash-panel:first-child{grid-column:2!important;grid-row:2;margin:0!important}
#jWorkView-dashboard .jn-calendar-panel{grid-column:1!important;grid-row:3;margin:0!important}
#jWorkView-dashboard .jn-moved{grid-column:2;grid-row:3;margin:0!important}
#jWorkView-dashboard .jn-mcs>.jn-equity-panel,#jWorkView-dashboard .jn-dash-panel,#jWorkView-dashboard .jn-moved{height:100%;box-sizing:border-box}
#jWorkView-dashboard .jn-moved .jn-bd-grid{grid-template-columns:1fr;gap:26px}
@media(max-width:1100px){#jWorkView-dashboard.active{grid-template-columns:1fr}#jWorkView-dashboard :is(.jn-mcs,.jn-dash-panel,.jn-calendar-panel,.jn-moved){grid-column:1!important;grid-row:auto!important}}

/* ---- News: the News field galaxy + Now reading on top, headlines and the macro week below ---- */
#page-news :is(#mkRail,.mk-field-panel,.mk-liq-panel){display:none!important}
#page-news .mk-panel:is([aria-labelledby="mkPulseTitle"],[aria-labelledby="mkStructTitle"],[aria-labelledby="mkVolTitle"],[aria-labelledby="mkWireTitle"],[aria-labelledby="mkDriversTitle"]){display:none!important}
#page-news .mk-command-grid{display:grid!important;grid-template-columns:minmax(0,1.6fr) minmax(320px,1fr);grid-template-rows:auto auto!important;gap:16px;align-items:stretch}
#page-news .mk-gx-field{grid-column:1;grid-row:1;height:470px;min-height:0!important}
#page-news .mk-gx-reader{grid-column:2;grid-row:1;height:470px;min-height:0!important;overflow:hidden}
#page-news .mk-gx>.mk-gx-field{grid-column:1!important;grid-row:1!important}
#page-news .mk-gx>.mk-gx-reader{grid-column:2!important;grid-row:1!important}
#page-news .mk-gx>#mkTimelineWrap{grid-column:1/-1!important;grid-row:2!important;justify-self:stretch;width:auto!important;max-width:none!important;margin:0!important}
#page-news #mkBreakingWire{display:none!important}
#page-news .mk-news-lead{align-self:center}
#page-news .mk-news-lower>.mk-news-section:first-child{display:block!important}
#page-news .mk-news-lower .mk-driver-box{height:auto!important;margin-bottom:14px}
#page-news .mk-all-news>:nth-child(-n+6){display:none}
#page-news .mk-news-lower>.mk-news-section:last-child:not(:has(.mk-all-news>:nth-child(7))){display:none!important}
#page-news .mk-news-lower:not(:has(.mk-all-news>:nth-child(7))){grid-template-columns:1fr!important}
#page-news .mk-news-lower>.mk-news-section:first-child:not(:has(.mk-driver-box)){display:none!important}
#page-news .mk-news-lower:not(:has(.mk-driver-box)){grid-template-columns:1fr!important}
#page-news .mk-news-lower:not(:has(.mk-driver-box))>.mk-news-section{border-left:0!important;padding-left:0!important}
#page-news .mk-below{display:block!important}
#page-news .mk-prov{display:none!important}
#page-news .mk-calendar-section,#page-news .mk-news-lower .mk-note{display:none!important}
#page-news .mk-gx-field{box-shadow:inset 0 0 120px rgba(109,40,217,.16)!important}
@media(max-width:1100px){#page-news .mk-command-grid{grid-template-columns:1fr}#page-news :is(.mk-gx-field,.mk-gx-reader,.mk-news,#mkTimelineWrap){grid-column:1;grid-row:auto}}
'''

DECLUTTER_JS = '''
function plSummaryRender() {
  const page = document.getElementById('page-pipeline'), stack = page ? page.querySelector('.pl-stack') : null;
  if (!stack) return;
  let el = document.getElementById('plSum');
  if (!el) { el = document.createElement('div'); el.id = 'plSum'; el.className = 'pl-sum'; const ledger = stack.querySelector('.pl-ledger'); stack.insertBefore(el, ledger || null); }
  const chains = (typeof _pipelineChains !== 'undefined' && Array.isArray(_pipelineChains)) ? _pipelineChains : [];
  const acc = chains.filter(c => String((c || {}).final_decision || '').toUpperCase() === 'ACCEPTED' || (c || {}).all_pass === true).length;
  el.innerHTML = chains.length ? '<b>' + chains.length + '</b> recorded &nbsp;·&nbsp; <span class="up">' + acc + ' accepted</span> &nbsp;·&nbsp; <span class="down">' + (chains.length - acc) + ' rejected</span> &nbsp;·&nbsp; click a decision to see its gates' : 'No decisions recorded yet.';
  // open the newest decision once, so its gates fill the page instead of empty space
  if (chains.length && page && !page.dataset.plAuto) {
    const first = document.querySelector('#pipelineList [data-pipeline-index]');
    if (first) { page.dataset.plAuto = '1'; first.click(); }
  }
}
(function declutterWire() {
  // Pipeline lives in the Journal now: move the whole page into its Journal tab (keeps every id and style)
  const plPage = document.getElementById('page-pipeline'), plView = document.getElementById('jWorkView-pipeline');
  if (plPage && plView && plPage.parentNode !== plView) plView.appendChild(plPage);
  const plTab = document.getElementById('jWorkTab-pipeline');
  if (plTab) plTab.addEventListener('click', () => { if (typeof refreshDecisionPipeline === 'function') refreshDecisionPipeline(); });
  // anything that still opens "Pipeline" (Settings link, old menus) lands on Journal > Pipeline
  document.addEventListener('click', ev => {
    const b = ev.target.closest && ev.target.closest('.tab-btn[data-page="pipeline"]');
    if (!b || !plView) return;
    ev.preventDefault(); ev.stopImmediatePropagation();
    const j = document.querySelector('.tab-btn[data-page="journal"]');
    if (j) j.click();
    if (typeof switchJournalView === 'function') switchJournalView('pipeline');
    if (typeof refreshDecisionPipeline === 'function') refreshDecisionPipeline();
  }, true);
  const list = document.getElementById('pipelineList'), page = document.getElementById('page-pipeline');
  if (list && page) {
    list.addEventListener('click', ev => { if (ev.target.closest && ev.target.closest('[data-pipeline-index]')) page.classList.add('pl-open'); });
    if (typeof MutationObserver !== 'undefined') new MutationObserver(plSummaryRender).observe(list, {childList: true});
  }
  plSummaryRender();
  // Journal: the performance breakdown lives under Charts now (Charts already has its own daily P&L).
  const charts = document.getElementById('jWorkView-dashboard');
  const bd = document.querySelector('#jWorkView-trades .jn-right > .jn-breakdown');
  if (charts && bd) { bd.classList.add('jn-moved'); charts.appendChild(bd); }
})();
'''
