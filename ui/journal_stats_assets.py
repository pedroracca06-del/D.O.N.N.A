"""ui/journal_stats_assets.py -- CSS and JS for the Journal "Stats" tab.

The tab answers, per setup: is Pedro's own version of the 10 AM reversal / IFVG /
OTE making money, next to the mechanical backtest, and under which conditions.
Data: GET /journal/stats (services/journal_stats.py). Markup shell:
ui/pages/journal.py (#jWorkView-stats). Appended by ui/html.py.

Rules kept here:
  * every number is shown with its n; buckets under 5 trades are faded and say
    "too few"; n = 0 shows a dash, never 0%;
  * green / red only for money (avg $, net $) and the money verdicts;
  * no setInterval (refresh = tab open + the 'nova:trade-logged' event);
  * no backslashes anywhere in this JS (it lives in a plain Python string).
"""

STATS_CSS = '''
/* ═══ LOG TRADE: "Why this trade" tag chips (compact, optional) ═══ */
.jq-why{display:flex;flex-direction:column;gap:11px;padding:12px 12px 13px;border:1px solid var(--line2);border-radius:10px;background:rgba(var(--accent-rgb),.035)}
.jq-why .trade-label{margin-bottom:6px}
.jq-tag-chips{gap:5px}
.jq-tag-chips .toggle-btn{flex:0 1 auto;min-width:0;padding:6px 10px;font-size:9.5px;letter-spacing:.5px;border-radius:999px}

/* ═══ JOURNAL STATS TAB ═══ */
.jst-head-tools{display:flex;align-items:center;gap:10px;flex-wrap:wrap}
.jst-book{display:inline-flex;border:1px solid var(--line);border-radius:999px;padding:2px;background:var(--panel)}
.jst-book button{border:0;background:transparent;color:var(--muted);font-family:var(--font-mono);font-size:11px;letter-spacing:.06em;padding:6px 13px;border-radius:999px;cursor:pointer}
.jst-book button.active{background:rgba(var(--accent-rgb),.18);color:var(--text)}
.jst-tv-btn{border:1px solid rgba(var(--accent-rgb),.38);background:rgba(var(--accent-rgb),.10);color:var(--blue-text);font-family:var(--font-mono);font-size:11px;letter-spacing:.05em;padding:8px 14px;border-radius:999px;cursor:pointer}
.jst-tv-btn:hover{background:rgba(var(--accent-rgb),.2)}
.jst-tv-btn:disabled{opacity:.6;cursor:wait}
.jst-tv-btn:focus-visible,.jst-book button:focus-visible{outline:2px solid var(--gold);outline-offset:2px}
.jst-tv-msg{margin:12px 0 0;font-size:12.5px;color:var(--muted);padding:9px 13px;border:1px solid var(--line);background:var(--panel);border-radius:10px}
.jst-tv-msg.off{color:var(--amber-text)}
.jst-tv-msg.done{color:var(--text)}
.jst-meta{font-family:var(--font-mono);font-size:11px;color:var(--muted2);padding:12px 0 12px;letter-spacing:.02em}
.jst-body{display:flex;flex-direction:column;gap:14px;transition:opacity .2s}
.jst-body.refreshing{opacity:.6}
.jst-hint{font-size:13px;color:var(--muted);padding:10px 14px;border:1px dashed rgba(var(--accent-rgb),.35);border-radius:10px;background:rgba(var(--accent-rgb),.05)}
.jst-empty{padding:46px 20px;text-align:center;color:var(--muted);font-size:14px;line-height:1.6;border:1px dashed var(--line);border-radius:12px}
.jst-empty b{display:block;color:var(--text);font-size:16px;margin-bottom:4px}
.jst-error{padding:22px;text-align:center;color:var(--red-text);font-size:13px;border:1px solid var(--line);border-radius:12px;background:var(--panel)}
.jst-retry{margin-left:8px;border:1px solid var(--line);background:transparent;color:var(--text);border-radius:999px;padding:5px 12px;cursor:pointer;font-family:var(--font-mono);font-size:11px}

/* scorecard */
.jst-cards{display:grid;grid-template-columns:repeat(auto-fill,minmax(290px,1fr));gap:12px}
.jst-card{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:14px 16px 14px;display:flex;flex-direction:column;gap:11px;min-width:0}
.jst-card.empty .jst-kpis,.jst-card.empty .jst-ci{opacity:.55}
.jst-card header{display:flex;align-items:center;justify-content:space-between;gap:10px}
.jst-card h3{margin:0;font-family:var(--font-display);font-size:16px;font-weight:650;color:var(--text)}
.jst-verdict{font-family:var(--font-mono);font-size:10px;letter-spacing:.08em;text-transform:uppercase;padding:4px 9px;border-radius:999px;border:1px solid var(--line);color:var(--muted);white-space:nowrap}
.jst-verdict.pos{color:var(--green-text);border-color:rgba(61,220,151,.4);background:var(--green2)}
.jst-verdict.neg{color:var(--red-text);border-color:rgba(255,107,107,.4);background:var(--red2)}
.jst-verdict.unc{color:var(--blue-text);border-color:rgba(var(--accent-rgb),.4)}
.jst-verdict.ne{color:var(--muted);border-color:var(--line);background:rgba(var(--accent-rgb),.06)}
.jst-kpis{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:8px}
.jst-kpis>div{display:flex;flex-direction:column;gap:2px;min-width:0}
.jst-kpis .l{font-family:var(--font-mono);font-size:9.5px;letter-spacing:.12em;text-transform:uppercase;color:var(--muted2)}
.jst-kpis .v{font-family:var(--font-mono);font-size:19px;color:var(--text);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.jst-kpis .s{font-size:11px;color:var(--muted2)}
.jst-ci-track{position:relative;height:16px;border-radius:999px;background:var(--panel2);border:1px solid var(--line2)}
.jst-ci-track b{position:absolute;left:50%;top:-3px;bottom:-3px;width:1px;background:var(--muted2);opacity:.7}
.jst-ci-track i{position:absolute;top:3px;bottom:3px;border-radius:999px;background:rgba(var(--accent-rgb),.42)}
.jst-ci-track u{position:absolute;top:1px;width:12px;height:12px;margin-left:-6px;border-radius:50%;border:2px solid var(--panel);background:var(--muted)}
.jst-ci-track u.pos{background:var(--green)}.jst-ci-track u.neg{background:var(--red)}
.jst-ci-lab{display:flex;justify-content:space-between;gap:8px;margin-top:5px;font-family:var(--font-mono);font-size:10px;color:var(--muted2)}
.jst-ci-lab span:nth-child(2){text-align:center}
.jst-ci.none{font-size:11.5px;color:var(--muted2);padding:5px 0;border-top:1px dashed var(--line2);border-bottom:1px dashed var(--line2);text-align:center}
.jst-vtext{font-size:12.5px;color:var(--text);line-height:1.45}
.jst-prog{height:3px;border-radius:999px;background:var(--line2);overflow:hidden;margin-top:-4px}
.jst-prog i{display:block;height:100%;background:rgba(var(--accent-rgb),.7)}
.jst-base{display:flex;flex-direction:column;gap:2px;padding-top:9px;border-top:1px solid var(--line2);font-size:11.5px;color:var(--muted);line-height:1.45}
.jst-base .k{font-family:var(--font-mono);font-size:9.5px;letter-spacing:.12em;text-transform:uppercase;color:var(--muted2)}
.jst-base .t{color:var(--muted2)}

/* sections */
.jst-grid2{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:14px}
.jst-sec{border-radius:12px}
.jst-sub{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:22px}
.jst-sub h3,.jst-pair h3{margin:0 0 8px;font-family:var(--font-mono);font-size:10px;font-weight:500;letter-spacing:.12em;text-transform:uppercase;color:var(--muted)}
.jst-rows{display:flex;flex-direction:column;gap:3px}
.jst-row{display:grid;grid-template-columns:minmax(78px,1.1fr) minmax(70px,1.6fr) 74px minmax(88px,auto);align-items:center;gap:10px;padding:5px 0;font-size:12.5px;color:var(--text)}
.jst-row.few{opacity:.5}
.jst-row-l{white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.jst-row-v{font-family:var(--font-mono);font-size:12px;text-align:right}
.jst-row-n{font-family:var(--font-mono);font-size:10.5px;color:var(--muted2);white-space:nowrap}
.jst-bar{position:relative;height:10px;border-radius:2px;background:var(--panel2)}
.jst-bar b{position:absolute;left:50%;top:-2px;bottom:-2px;width:1px;background:var(--line)}
.jst-bar i{position:absolute;top:0;bottom:0;border-radius:2px;background:var(--muted2)}
.jst-bar i.pos{background:var(--green)}.jst-bar i.neg{background:var(--red)}
#jWorkView-stats .pos{color:var(--green-text)}#jWorkView-stats .neg{color:var(--red-text)}#jWorkView-stats .flat{color:var(--muted)}
.jst-note{margin-top:10px;font-size:11.5px;color:var(--muted2);line-height:1.5}
.jst-pairs{display:flex;flex-direction:column;gap:14px}
.jst-pair{padding-bottom:12px;border-bottom:1px solid var(--line2)}
.jst-pair:last-child{border-bottom:0;padding-bottom:0}
.jst-delta{font-family:var(--font-mono);font-size:10.5px;color:var(--muted2);margin-top:2px}

/* confluences */
.jst-table{width:100%;border-collapse:collapse;font-size:12.5px}
.jst-table th{font-family:var(--font-mono);font-size:9.5px;font-weight:500;letter-spacing:.12em;text-transform:uppercase;color:var(--muted2);text-align:right;padding:0 8px 8px;border-bottom:1px solid var(--line)}
.jst-table th:first-child,.jst-table td:first-child{text-align:left;padding-left:0}
.jst-table td{padding:8px;border-bottom:1px solid var(--line2);text-align:right;font-family:var(--font-mono);font-size:12px;color:var(--text);white-space:nowrap}
.jst-table td:first-child{font-family:var(--font-ui);font-size:12.5px}
.jst-table td small{display:block;font-size:10px;color:var(--muted2);margin-top:1px}
.jst-table tr.few td{opacity:.5}
.jst-table tr:last-child td{border-bottom:0}

/* targets */
.jst-stack{display:flex;height:26px;border-radius:6px;overflow:hidden;border:1px solid var(--line);margin-bottom:12px}
.jst-stack span{display:flex;align-items:center;justify-content:center;font-family:var(--font-mono);font-size:10.5px;color:#fff;min-width:0;overflow:hidden;white-space:nowrap}
.jst-t-STOP{background:rgba(110,100,140,.75)}
.jst-t-T1{background:rgba(var(--accent-rgb),.45)}
.jst-t-T2{background:rgba(var(--accent-rgb),.68)}
.jst-t-T3{background:rgba(var(--accent-rgb),.92)}
.jst-t-MANUAL{background:rgba(170,163,198,.35)}
.jst-key{display:inline-block;width:9px;height:9px;border-radius:2px;margin-right:7px;vertical-align:0}

@media (max-width:1100px){
  .jst-grid2{grid-template-columns:minmax(0,1fr)}
  .jst-sub{grid-template-columns:minmax(0,1fr);gap:16px}
}
@media (max-width:640px){
  .jst-row{grid-template-columns:minmax(70px,1fr) 64px minmax(70px,auto);}
  .jst-row .jst-bar{display:none}
  .jst-kpis .v{font-size:16px}
}
'''

STATS_JS = '''
/* ═══ JOURNAL STATS TAB (ui/journal_stats_assets.py) ═══ */
let _jstBook = 'LIVE', _jstData = null, _jstSeq = 0;
const _JST_FEW = 5;
const _JST_VERDICT = {
  positive: ['pos', 'Making money'], negative: ['neg', 'Losing money'],
  unclear: ['unc', 'Unclear'], not_enough: ['ne', 'Not enough yet'],
};

function _jstEsc(s) {
  return String(s == null ? '' : s).split('&').join('&amp;').split('<').join('&lt;')
    .split('>').join('&gt;').split('"').join('&quot;');
}
function _jstIsNum(v) { return v !== null && v !== undefined && v !== '' && isFinite(Number(v)); }
function _jstMoney(v) {
  if (!_jstIsNum(v)) return '—';
  const n = Number(v), a = Math.abs(n), dec = a < 100 ? 2 : 0;
  const body = '$' + a.toLocaleString('en-US', {minimumFractionDigits: dec, maximumFractionDigits: dec});
  return (n < 0 ? '-' : (n > 0 ? '+' : '')) + body;
}
function _jstPct(r) { return _jstIsNum(r) ? Math.round(Number(r) * 100) + '%' : '—'; }
function _jstCls(v) { return !_jstIsNum(v) || Number(v) === 0 ? 'flat' : (Number(v) > 0 ? 'pos' : 'neg'); }
function _jstN(b) { return Number((b && b.n) || 0); }
function _jstNText(b) {
  const n = _jstN(b);
  if (n === 0) return 'n=0';
  return n < _JST_FEW ? 'n=' + n + ', too few' : 'n=' + n + ' · ' + _jstPct(b.win_rate) + ' win';
}
function _jstScale(list) {
  let m = 0;
  (list || []).forEach(b => { if (b && _jstIsNum(b.avg)) m = Math.max(m, Math.abs(Number(b.avg))); });
  return m;
}

function _jstBarRow(b, scale, label) {
  const avg = b ? b.avg : null;
  let bar = '';
  if (_jstIsNum(avg) && scale > 0) {
    const w = Math.max(0.8, Math.min(50, Math.abs(Number(avg)) / scale * 50));
    const left = Number(avg) >= 0 ? 50 : 50 - w;
    bar = '<i class="' + _jstCls(avg) + '" style="left:' + left.toFixed(2) + '%;width:' + w.toFixed(2) + '%"></i>';
  }
  const name = label || b.label || b.key;
  const tip = name + ': ' + _jstN(b) + ' trades, avg ' + _jstMoney(avg) + ', net ' + _jstMoney(b.net);
  return '<div class="jst-row' + (_jstN(b) < _JST_FEW ? ' few' : '') + '" title="' + _jstEsc(tip) + '">'
    + '<span class="jst-row-l">' + _jstEsc(name) + '</span>'
    + '<span class="jst-bar" aria-hidden="true"><b></b>' + bar + '</span>'
    + '<span class="jst-row-v ' + _jstCls(avg) + '">' + _jstMoney(avg) + '</span>'
    + '<span class="jst-row-n">' + _jstEsc(_jstNText(b)) + '</span></div>';
}
function _jstBars(list, hideEmpty, scale) {
  const rows = (list || []).filter(b => b && (_jstN(b) > 0 || (hideEmpty || []).indexOf(b.key) === -1));
  if (!rows.some(b => _jstN(b) > 0)) return '<div class="jn-none">No trades here yet.</div>';
  const s = scale || _jstScale(rows);
  return '<div class="jst-rows">' + rows.map(b => _jstBarRow(b, s)).join('') + '</div>';
}
function _jstSection(title, meta, inner, cls) {
  return '<section class="jn-dash-panel jst-sec ' + (cls || '') + '"><div class="jn-sec-head"><h2>'
    + _jstEsc(title) + '</h2><span class="meta">' + _jstEsc(meta || '') + '</span></div>' + inner + '</section>';
}

function _jstCiBar(c) {
  const ci = c.ci;
  if (!Array.isArray(ci) || ci.length !== 2) {
    return '<div class="jst-ci none">Confidence range shows from ' + _JST_FEW + ' trades (have ' + _jstN(c) + ')</div>';
  }
  const lo = Number(ci[0]), hi = Number(ci[1]), avg = Number(c.avg);
  const m = Math.max(Math.abs(lo), Math.abs(hi), Math.abs(avg), 1) * 1.08;
  const pos = v => 50 + v / m * 50;
  return '<div class="jst-ci"><div class="jst-ci-track" title="95% bootstrap range of the average $ per trade">'
    + '<b></b><i style="left:' + pos(lo).toFixed(2) + '%;width:' + Math.max(0.6, pos(hi) - pos(lo)).toFixed(2) + '%"></i>'
    + '<u class="' + _jstCls(avg) + '" style="left:' + pos(avg).toFixed(2) + '%"></u></div>'
    + '<div class="jst-ci-lab"><span>' + _jstMoney(lo) + '</span><span>95% range of avg · $0 at centre</span><span>'
    + _jstMoney(hi) + '</span></div></div>';
}

function _jstCard(c, minN, untagged) {
  const n = _jstN(c);
  const v = _JST_VERDICT[c.verdict] || _JST_VERDICT.not_enough;
  const base = c.baseline;
  let baseHtml;
  if (base) {
    baseHtml = '<div class="jst-base"><span class="k">Mechanical rule · ' + _jstEsc(base.source) + ' backtest</span>'
      + '<span>n=' + _jstEsc(base.n) + ' · win ' + _jstPct(base.win_rate) + ' · avg ' + _jstMoney(base.avg_1mnq)
      + ' per 1 MNQ after costs</span><span class="t">' + _jstEsc(base.text) + '</span></div>';
  } else if (untagged) {
    baseHtml = '<div class="jst-base"><span class="t">These trades carry no setup, so they count toward no setup. '
      + 'Edit them in the Trade Log to tag one.</span></div>';
  } else {
    baseHtml = '<div class="jst-base"><span class="t">No mechanical backtest for this setup.</span></div>';
  }
  const prog = c.verdict === 'not_enough'
    ? '<div class="jst-prog" title="' + n + ' of ' + minN + ' trades for a verdict"><i style="width:' + Math.min(100, n / minN * 100).toFixed(1) + '%"></i></div>'
    : '';
  return '<article class="jst-card' + (n === 0 ? ' empty' : '') + '" data-setup="' + _jstEsc(c.code) + '">'
    + '<header><h3>' + _jstEsc(c.label) + '</h3><span class="jst-verdict ' + v[0] + '">' + v[1] + '</span></header>'
    + '<div class="jst-kpis">'
    + '<div><span class="l">Win rate</span><span class="v">' + _jstPct(c.win_rate) + '</span><span class="s">'
    + (n ? c.wins + ' of ' + n + ' won' : 'no trades') + '</span></div>'
    + '<div><span class="l">Avg / trade</span><span class="v ' + _jstCls(c.avg) + '">' + _jstMoney(c.avg) + '</span><span class="s">n=' + n + '</span></div>'
    + '<div><span class="l">Net</span><span class="v ' + (n ? _jstCls(c.net) : 'flat') + '">' + (n ? _jstMoney(c.net) : '—')
    + '</span><span class="s">' + (c.losses || 0) + ' lost · ' + (c.be || 0) + ' BE</span></div>'
    + '</div>' + _jstCiBar(c)
    + '<div class="jst-vtext">' + _jstEsc(c.verdict_text) + '</div>' + prog + baseHtml + '</article>';
}

function _jstScorecard(d) {
  const minN = Number(d.min_n || 20);
  const cards = (d.setups || []).map(c => _jstCard(c, minN, false));
  if (d.untagged && _jstN(d.untagged) > 0) cards.push(_jstCard(d.untagged, minN, true));
  return _jstSection('Setup scorecard', 'your trades · verdict from ' + minN + ' trades',
    '<div class="jst-cards">' + cards.join('') + '</div>');
}

function _jstWhen(d) {
  const news = d.news || {};
  const newsList = [news.news_day, news.quiet_day, news.unknown].filter(Boolean);
  const inner = '<div class="jst-sub">'
    + '<div><h3>Time of entry (ET)</h3>' + _jstBars(d.by_time, ['other', 'unknown']) + '</div>'
    + '<div><h3>Weekday</h3>' + _jstBars(d.by_weekday, ['unknown']) + '</div>'
    + '<div><h3>News day</h3>' + _jstBars(newsList, ['unknown'])
    + '<div class="jst-note">Set when you log a trade, from NOVA&#39;s cached calendar (a high-impact release that day). '
    + 'Older trades stay &ldquo;Not known&rdquo;.</div></div>'
    + '</div>';
  return _jstSection('When it works', 'avg $ per trade · faded = under ' + _JST_FEW + ' trades', inner);
}

function _jstBehaviour(d) {
  const b = d.behaviour || {};
  const pairs = [
    ['First trade of the day vs the rest', 'first_trade', 'later_trades'],
    ['After a win vs after a loss (same day)', 'after_win', 'after_loss'],
    ['Rules followed vs rules broken', 'rules_followed', 'rules_broken'],
  ];
  const all = [];
  pairs.forEach(p => { if (b[p[1]]) all.push(b[p[1]]); if (b[p[2]]) all.push(b[p[2]]); });
  (b.mistake_flags || []).forEach(m => all.push(m));
  const scale = _jstScale(all);
  let html = '<div class="jst-pairs">';
  pairs.forEach(p => {
    const x = b[p[1]], y = b[p[2]];
    if (!x || !y) return;
    let delta = '';
    if (_jstN(x) >= _JST_FEW && _jstN(y) >= _JST_FEW && _jstIsNum(x.avg) && _jstIsNum(y.avg)) {
      const dv = Number(x.avg) - Number(y.avg);
      delta = '<div class="jst-delta">Difference in avg: <span class="' + _jstCls(dv) + '">' + _jstMoney(dv) + '</span></div>';
    }
    html += '<div class="jst-pair"><h3>' + _jstEsc(p[0]) + '</h3><div class="jst-rows">'
      + _jstBarRow(x, scale) + _jstBarRow(y, scale) + '</div>' + delta + '</div>';
  });
  const flags = b.mistake_flags || [];
  html += '<div class="jst-pair"><h3>Mistakes you flagged</h3>'
    + (flags.length ? '<div class="jst-rows">' + flags.map(m => _jstBarRow(m, scale)).join('') + '</div>'
                    : '<div class="jst-note">No mistakes flagged on these trades.</div>')
    + '</div></div>';
  html += '<div class="jst-note">Rules followed = you ticked the rule checklist and flagged no mistake. '
    + 'Rules broken = any of FOMO, revenge, oversized, late entry, early exit, hesitation.</div>';
  return _jstSection('Your behaviour', 'same scale for every row', html);
}

function _jstConfluences(d) {
  const rows = (d.confluences || []).filter(c => c && c.with && _jstN(c.with) > 0);
  if (!rows.length) {
    return _jstSection('Confluences', 'with vs without',
      '<div class="jn-none">Pick &ldquo;Why this trade&rdquo; chips when you log a trade to fill this in.</div>');
  }
  const pool = _jstN(rows[0].with) + _jstN(rows[0].without);
  const cell = b => '<span class="' + _jstCls(b.avg) + '">' + _jstMoney(b.avg) + '</span><small>'
    + _jstEsc(_jstNText(b)) + '</small>';
  let html = '<table class="jst-table"><thead><tr><th scope="col">Confluence</th><th scope="col">With it</th>'
    + '<th scope="col">Without it</th><th scope="col">Difference</th></tr></thead><tbody>';
  rows.forEach(c => {
    const few = _jstN(c.with) < _JST_FEW || _jstN(c.without) < _JST_FEW;
    const delta = _jstIsNum(c.delta_avg)
      ? '<span class="' + _jstCls(c.delta_avg) + '">' + _jstMoney(c.delta_avg) + '</span>'
      : '<small>needs ' + _JST_FEW + ' each side</small>';
    html += '<tr class="' + (few ? 'few' : '') + '"><td>' + _jstEsc(c.label) + '</td><td>' + cell(c.with) + '</td><td>'
      + cell(c.without) + '</td><td>' + delta + '</td></tr>';
  });
  html += '</tbody></table><div class="jst-note">Compared only among the ' + pool
    + ' trades where you picked at least one &ldquo;Why this trade&rdquo; chip. Avg $ per trade.</div>';
  return _jstSection('Confluences', 'with vs without · ' + pool + ' tagged trades', html);
}

function _jstTargets(d) {
  const t = d.targets || {};
  const keys = [['STOP', 'Stopped'], ['T1', 'T1'], ['T2', 'T2'], ['T3', 'T3'], ['MANUAL', 'Manual exit']];
  if (!t.known) {
    return _jstSection('Targets reached', 'share of trades',
      '<div class="jn-none">Pick &ldquo;Target reached&rdquo; when you log a trade to fill this in.</div>');
  }
  let stack = '<div class="jst-stack" role="img" aria-label="Share of trades by target reached">';
  keys.forEach(k => {
    const b = t[k[0]] || {};
    const share = _jstIsNum(b.share) ? Number(b.share) : 0;
    if (share > 0) {
      stack += '<span class="jst-t-' + k[0] + '" style="width:' + (share * 100).toFixed(2) + '%" title="'
        + _jstEsc(k[1] + ': ' + _jstPct(share)) + '">' + (share >= 0.09 ? _jstEsc(k[1]) : '') + '</span>';
    }
  });
  stack += '</div>';
  let rows = '<table class="jst-table"><thead><tr><th scope="col">Target</th><th scope="col">Share</th>'
    + '<th scope="col">Trades</th><th scope="col">Avg $</th></tr></thead><tbody>';
  keys.forEach(k => {
    const b = t[k[0]] || {n: 0};
    rows += '<tr class="' + (_jstN(b) < _JST_FEW ? 'few' : '') + '"><td><span class="jst-key jst-t-' + k[0] + '"></span>'
      + _jstEsc(k[1]) + '</td><td>' + _jstPct(b.share) + '</td><td>' + _jstN(b) + '</td><td><span class="'
      + _jstCls(b.avg) + '">' + _jstMoney(b.avg) + '</span></td></tr>';
  });
  rows += '</tbody></table>';
  const unk = t.unknown ? _jstN(t.unknown) : 0;
  const note = unk ? '<div class="jst-note">' + unk + ' trade' + (unk === 1 ? '' : 's') + ' without a target recorded (not in the shares).</div>' : '';
  return _jstSection('Targets reached', t.known + ' trades with a target recorded', stack + rows + note);
}

function _jstStops(d) {
  const list = d.protected_stop || [];
  const known = list.filter(b => b.key !== 'unknown').reduce((a, b) => a + _jstN(b), 0);
  if (!known) {
    return _jstSection('Stop protection', 'what protected the stop',
      '<div class="jn-none">Pick &ldquo;Stop protected by&rdquo; when you log a trade to fill this in.</div>');
  }
  return _jstSection('Stop protection', 'avg $ per trade by what protected the stop',
    _jstBars(list, ['FVG', 'SWEEP_POINT', 'OTE_RANGE', 'HTF_LEVEL', 'SWING', 'OTHER', 'unknown'])
    + '<div class="jst-note">Your rule: the stop sits beyond real structure. This shows which structure has paid.</div>');
}

function jstMetaText(d) {
  if (!d) return '';
  let when = '';
  try { when = new Date(d.as_of).toLocaleString('en-US', {month: 'short', day: 'numeric', hour: 'numeric', minute: '2-digit', timeZone: 'America/New_York'}) + ' ET'; }
  catch (e) { when = String(d.as_of || ''); }
  return ({PAPER: 'Paper', EVAL: 'Eval'}[d.book] || 'Live') + ' book · ' + Number(d.n_closed || 0) + ' closed trades · '
    + 'a setup needs ' + Number(d.min_n || 20) + ' trades for a verdict · as of ' + when;
}

function jstRenderHTML(d) {
  if (!d || d.status !== 'ok') {
    return '<div class="jst-error">Stats could not be read.</div>';
  }
  if (!Number(d.n_closed || 0)) {
    return '<div class="jst-empty"><b>No closed ' + ({PAPER: 'paper', EVAL: 'eval'}[d.book] || 'live') + ' trades yet.</b>'
      + 'Log trades with a setup tag to fill this in.</div>';
  }
  const tagged = (d.setups || []).reduce((a, c) => a + _jstN(c), 0);
  const hint = tagged ? '' : '<div class="jst-hint">None of these trades has a setup tag yet. '
    + 'Log trades with a setup tag to fill this in.</div>';
  return hint + _jstScorecard(d) + _jstWhen(d)
    + '<div class="jst-grid2">' + _jstBehaviour(d) + _jstConfluences(d) + '</div>'
    + '<div class="jst-grid2">' + _jstTargets(d) + _jstStops(d) + '</div>';
}

async function jstLoad() {
  const body = document.getElementById('jStatsBody'), meta = document.getElementById('jStatsMeta');
  if (!body) return;
  const seq = ++_jstSeq;
  if (_jstData && _jstData.book === _jstBook) body.classList.add('refreshing');
  else body.innerHTML = '<div class="jn-none">Loading your stats&hellip;</div>';
  try {
    const res = await fetch('/journal/stats?book=' + encodeURIComponent(_jstBook), {cache: 'no-store'});
    const data = await res.json().catch(() => null);
    if (seq !== _jstSeq) return;
    if (!res.ok || !data || data.status !== 'ok') throw new Error((data && data.detail) || ('HTTP ' + res.status));
    _jstData = data;
    body.innerHTML = jstRenderHTML(data);
    if (meta) meta.textContent = jstMetaText(data);
  } catch (e) {
    if (seq !== _jstSeq) return;
    _jstData = null;
    if (meta) meta.textContent = '';
    body.innerHTML = '<div class="jst-error">Stats could not be loaded (' + _jstEsc((e && e.message) || 'network error')
      + '). <button type="button" class="jst-retry" onclick="jstLoad()">Try again</button></div>';
  } finally {
    if (seq === _jstSeq) body.classList.remove('refreshing');
  }
}
function jstOpen() { jstLoad(); }

function _jstSayTv(text, cls) {
  const msg = document.getElementById('jStatsTvMsg');
  if (!msg) return;
  msg.hidden = false;
  msg.className = 'jst-tv-msg' + (cls ? ' ' + cls : '');
  msg.textContent = text;
}
function _jstPollJob(id, tries) {
  if (!id) return;
  if (tries >= 15) { _jstSayTv('Still waiting on TradingView. Check your chart in a moment.', ''); return; }
  setTimeout(async () => {
    try {
      const res = await fetch('/companion/jobs/' + encodeURIComponent(id), {cache: 'no-store'});
      const raw = await res.json().catch(() => ({}));
      const job = (raw && raw.job) || raw || {};
      if (job.status === 'done') {
        const r = job.result || {};
        const text = typeof r === 'string' ? r : (r.message || r.text || 'NOVA Stats is on your chart (top right).');
        _jstSayTv(String(text), 'done');
        return;
      }
      if (job.status === 'error') {
        _jstSayTv('TradingView could not draw it: ' + String(job.error || (job.result && job.result.error) || 'unknown error'), 'off');
        return;
      }
    } catch (e) { /* keep waiting */ }
    _jstPollJob(id, tries + 1);
  }, 2000);
}
async function jstSendToChart() {
  const btn = document.getElementById('jStatsTvBtn');
  if (btn) btn.disabled = true;
  _jstSayTv('Asking the TradingView companion...', '');
  try {
    const res = await fetch('/companion/request', {method: 'POST', headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({kind: 'pine_stats', args: {}})});
    const data = await res.json().catch(() => ({}));
    if (res.status === 409 || res.status === 404 || res.status === 503) {
      _jstSayTv('TradingView companion is offline. Start it on your PC, then try again.', 'off');
    } else if (!res.ok || !data || data.status !== 'queued') {
      _jstSayTv('TradingView companion: ' + String((data && (data.detail || data.error)) || ('HTTP ' + res.status)), 'off');
    } else {
      _jstSayTv('Sent. Waiting for TradingView to draw the NOVA Stats table (live book)...', '');
      _jstPollJob(data.id, 0);
    }
  } catch (e) {
    _jstSayTv('TradingView companion is offline.', 'off');
  } finally {
    if (btn) btn.disabled = false;
  }
}

(function wireJournalStats() {
  const tv = document.getElementById('jStatsTvBtn');
  if (tv) tv.addEventListener('click', jstSendToChart);
  document.querySelectorAll('[data-stats-book]').forEach(b => {
    b.addEventListener('click', () => {
      const want = b.getAttribute('data-stats-book');
      _jstBook = (want === 'PAPER' || want === 'EVAL') ? want : 'LIVE';
      document.querySelectorAll('[data-stats-book]').forEach(x => {
        const on = x === b;
        x.classList.toggle('active', on);
        x.setAttribute('aria-pressed', on ? 'true' : 'false');
      });
      jstLoad();
    });
  });
  window.addEventListener('nova:trade-logged', () => {
    const panel = document.getElementById('jWorkView-stats');
    if (_jstData || (panel && panel.classList.contains('active'))) jstLoad();
  });
})();
'''
