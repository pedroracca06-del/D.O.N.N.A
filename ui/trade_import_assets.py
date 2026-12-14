"""ui/trade_import_assets.py -- the Journal's "Import trades" modal.

Tradovate gives no API to prop/evaluation accounts, so the journal takes the
daily CSV instead: drop the Performance (or Orders) report on the modal, check
the preview, press "Add N trades". The server (POST /journal/import/preview,
POST /journal/import/commit in ui/import_api.py) parses it, skips duplicates and
saves through the same validation as "+ Log Trade". Afterwards only the setup
and notes are left to add, so the result line offers "Needs setup (N)", which
opens the Trade Log where those rows read "Untagged".

Self-contained: IMPORT_MODAL_HTML, IMPORT_CSS and IMPORT_JS are spliced into
DASHBOARD_HTML by with_trade_import() (called once at the end of ui/html.py) at
fixed anchors. The only page markup outside
this file is the #jImportOpen button beside "+ Log Trade" (ui/pages/journal.py).

Rules kept here: no setInterval (nothing polls), no backslashes in IMPORT_JS
(it lives in a Python string), CSS uses the theme variables (green/red only for
money), and the modal never trades or calls a broker.
"""

IMPORT_MODAL_HTML = '''
  <!-- IMPORT TRADES MODAL (ui/trade_import_assets.py) -->
  <div class="j-modal-backdrop ti-backdrop" id="jImportBackdrop" style="display:none">
    <div class="j-modal ti-modal" role="dialog" aria-modal="true" aria-labelledby="jImportTitle">
      <div class="j-modal-header">
        <div class="ti-title" id="jImportTitle">Import trades</div>
        <button class="j-modal-close" id="jImportClose" type="button" aria-label="Close import">&#10005;</button>
      </div>
      <p class="ti-help">In Tradovate: <b>Accounts</b> &rarr; settings icon next to your account &rarr; <b>Performance</b> &rarr; choose dates &rarr; <b>Go</b> &rarr; <b>Download CSV</b>. The <b>Orders</b> report works too.</p>
      <label class="ti-drop" id="jImportDrop" for="jImportFile">
        <input type="file" id="jImportFile" accept=".csv,text/csv" />
        <span class="ti-drop-main" id="jImportDropMain">Drop the CSV here</span>
        <span class="ti-drop-sub" id="jImportDropSub">or click to choose a file &middot; up to 2 MB</span>
      </label>
      <div class="ti-opts">
        <div class="ti-seg" role="group" aria-label="Book">
          <button type="button" class="active" data-tibook="LIVE" aria-pressed="true">Live</button>
          <button type="button" data-tibook="EVAL" aria-pressed="false">Eval</button>
          <button type="button" data-tibook="PAPER" aria-pressed="false">Paper</button>
        </div>
        <input class="ti-account" id="jImportAccount" type="text" maxlength="120" placeholder="Account (optional, else the file's)" aria-label="Account" />
      </div>
      <div class="ti-summary" id="jImportSummary" aria-live="polite"></div>
      <div class="ti-table-wrap" id="jImportPreview"></div>
      <div class="ti-rejected" id="jImportRejected"></div>
      <div class="ti-actions">
        <button class="jn-action" id="jImportCommit" type="button" disabled>Add trades</button>
        <div class="ti-result" id="jImportResult" aria-live="polite"></div>
      </div>
    </div>
  </div>
'''

IMPORT_CSS = '''
/* ═══ Import trades (ui/trade_import_assets.py) ═══ */
.jn-page-id .jn-import-btn{background:transparent;border-color:var(--line);color:var(--muted)}
.jn-page-id .jn-import-btn:hover{border-color:var(--blue);color:var(--blue-text);background:rgba(var(--accent-rgb),.08)}
#jImportBackdrop .ti-modal{max-width:860px;padding:24px 26px}
#jImportBackdrop .j-modal-header{margin-bottom:10px}
.ti-title{font-family:var(--font-display);font-size:20px;font-weight:700;letter-spacing:.4px;color:var(--text)}
.ti-help{margin:0 0 14px;font-size:12.5px;line-height:1.5;color:var(--muted)}
.ti-help b{color:var(--text);font-weight:600}
.ti-drop{display:flex;flex-direction:column;align-items:center;justify-content:center;gap:4px;min-height:96px;padding:16px;
  border:1px dashed var(--line);border-radius:6px;background:var(--panel2);cursor:pointer;text-align:center;transition:border-color .15s,background .15s}
.ti-drop:hover,.ti-drop.over{border-color:var(--blue);background:rgba(var(--accent-rgb),.08)}
.ti-drop input{position:absolute;width:1px;height:1px;opacity:0;pointer-events:none}
.ti-drop-main{font-family:var(--font-display);font-size:15px;color:var(--text)}
.ti-drop-sub{font-family:var(--font-mono);font-size:11px;letter-spacing:.4px;color:var(--muted2)}
.ti-opts{display:flex;gap:10px;align-items:center;margin:12px 0 4px;flex-wrap:wrap}
.ti-seg{display:inline-flex;border:1px solid var(--line);border-radius:4px;overflow:hidden}
.ti-seg button{border:0;border-radius:0;background:transparent;color:var(--muted2);font-family:var(--font-mono);font-size:11px;
  letter-spacing:1px;text-transform:uppercase;padding:8px 14px;cursor:pointer;min-height:34px}
.ti-seg button.active{background:rgba(var(--accent-rgb),.16);color:var(--blue-text)}
.ti-account{flex:1;min-width:200px;min-height:34px;padding:7px 10px;border:1px solid var(--line);border-radius:4px;background:var(--panel2);color:var(--text);font-size:13px}
.ti-summary{margin-top:12px;font-size:12.5px;color:var(--muted)}
.ti-summary:empty{display:none}
.ti-counts{display:flex;gap:14px;flex-wrap:wrap;align-items:center}
.ti-counts b{color:var(--text);font-weight:600}
.ti-fmt{font-family:var(--font-mono);font-size:10.5px;letter-spacing:1px;text-transform:uppercase;color:var(--blue-text);
  border:1px solid rgba(var(--accent-rgb),.45);border-radius:3px;padding:3px 7px}
.ti-notes{margin:8px 0 0;padding:0;list-style:none;font-size:11.5px;color:var(--muted2);line-height:1.5}
.ti-notes li::before{content:"•  ";color:var(--muted2)}
.ti-error{color:var(--text);border-left:2px solid var(--blue);padding:6px 10px;background:rgba(var(--accent-rgb),.06)}
.ti-table-wrap{margin-top:12px;max-height:320px;overflow:auto;border:1px solid var(--line2);border-radius:4px}
.ti-table-wrap:empty{display:none}
.ti-table{width:100%;border-collapse:collapse;font-size:12.5px;font-variant-numeric:tabular-nums}
.ti-table th{position:sticky;top:0;background:var(--panel2);font-family:var(--font-mono);font-size:10px;letter-spacing:1px;
  text-transform:uppercase;color:var(--muted2);font-weight:600;text-align:left;padding:8px 10px;border-bottom:1px solid var(--line)}
.ti-table td{padding:7px 10px;border-bottom:1px solid var(--line2);color:var(--text);white-space:nowrap}
.ti-table .num{text-align:right}
.ti-table tr.dup td{color:var(--muted2)}
.ti-table tr.added td{background:rgba(var(--accent-rgb),.05)}
.ti-table .pos{color:var(--green)}.ti-table .neg{color:var(--red)}
.ti-table tr.dup .pos,.ti-table tr.dup .neg{opacity:.55}
.ti-badge{font-family:var(--font-mono);font-size:9.5px;letter-spacing:.8px;text-transform:uppercase;color:var(--muted);
  border:1px solid var(--line);border-radius:3px;padding:2px 6px}
.ti-new{font-family:var(--font-mono);font-size:9.5px;letter-spacing:.8px;text-transform:uppercase;color:var(--blue-text)}
.ti-rejected{margin-top:10px;font-size:11.5px;color:var(--muted)}
.ti-rejected:empty{display:none}
.ti-rejected summary{cursor:pointer;color:var(--text)}
.ti-rejected ul{margin:6px 0 0;padding-left:16px;line-height:1.55}
.ti-actions{display:flex;align-items:center;gap:14px;margin-top:16px;flex-wrap:wrap}
.ti-actions .jn-action[disabled]{opacity:.45;cursor:not-allowed}
.ti-result{font-size:12.5px;color:var(--muted);display:flex;gap:10px;align-items:center;flex-wrap:wrap}
.ti-result b{color:var(--text)}
.ti-chip{font-family:var(--font-mono);font-size:10.5px;letter-spacing:.8px;text-transform:uppercase;cursor:pointer;
  border:1px solid var(--gold);color:var(--gold);background:transparent;border-radius:999px;padding:5px 11px}
.ti-chip:hover{background:rgba(var(--accent-rgb),.12)}
@media (max-width:720px){#jImportBackdrop .ti-modal{padding:18px 14px}.ti-table td,.ti-table th{padding:6px 7px}}
'''

IMPORT_JS = '''
// ════════ IMPORT TRADES (ui/trade_import_assets.py) ════════
// Tradovate CSV -> preview (POST /journal/import/preview, writes nothing) ->
// "Add N trades" (POST /journal/import/commit). No polling.
(function () {
  const $ = id => document.getElementById(id);
  const st = {text: '', name: '', preview: null, book: 'LIVE', busy: false};
  const esc = v => String(v == null ? '' : v).replace(/[&<>"']/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'})[c]);
  const plural = (n, word) => n + ' ' + word + (n === 1 ? '' : 's');
  const money = v => {
    const n = Number(v);
    if (!isFinite(n)) return '&mdash;';
    const s = '$' + Math.abs(n).toLocaleString('en-US', {minimumFractionDigits: 2, maximumFractionDigits: 2});
    return n < 0 ? '-' + s : (n > 0 ? '+' + s : s);
  };
  const price = v => (v == null || v === '') ? '&mdash;' : esc(Number(v).toLocaleString('en-US', {minimumFractionDigits: 2, maximumFractionDigits: 6}));

  function setBook(book) {
    st.book = (book === 'PAPER' || book === 'EVAL') ? book : 'LIVE';
    document.querySelectorAll('#jImportBackdrop [data-tibook]').forEach(b => {
      const on = b.dataset.tibook === st.book;
      b.classList.toggle('active', on);
      b.setAttribute('aria-pressed', on ? 'true' : 'false');
    });
  }

  function reset() {
    st.text = ''; st.name = ''; st.preview = null;
    $('jImportFile').value = '';
    $('jImportDropMain').textContent = 'Drop the CSV here';
    $('jImportDropSub').innerHTML = 'or click to choose a file &middot; up to 2 MB';
    ['jImportSummary', 'jImportPreview', 'jImportRejected', 'jImportResult'].forEach(id => { $(id).innerHTML = ''; });
    setCommit(0);
  }

  function setCommit(n) {
    const btn = $('jImportCommit');
    btn.disabled = !n || st.busy;
    btn.textContent = n ? 'Add ' + plural(n, 'trade') : 'Add trades';
    btn.dataset.count = String(n || 0);
  }

  function openImport() {
    reset();
    setBook(typeof _jnMode !== 'undefined' ? _jnMode : 'LIVE');
    const acct = $('jImportAccount');
    const picked = (typeof _jnAccount !== 'undefined' && _jnAccount !== 'all' && _jnAccount !== 'Unassigned') ? _jnAccount : '';
    acct.value = picked || '';
    $('jImportBackdrop').style.display = 'flex';
  }
  function closeImport() { $('jImportBackdrop').style.display = 'none'; }

  function showError(msg) {
    $('jImportSummary').innerHTML = '<div class="ti-error">' + esc(msg) + '</div>';
    $('jImportPreview').innerHTML = '';
    $('jImportRejected').innerHTML = '';
    setCommit(0);
  }

  function renderRejected(list) {
    if (!list || !list.length) { $('jImportRejected').innerHTML = ''; return; }
    const items = list.slice(0, 50).map(r => '<li>' + (r.row ? 'Line ' + esc(r.row) + ': ' : '') + esc(r.reason) + '</li>').join('');
    const more = list.length > 50 ? '<li>&hellip; and ' + (list.length - 50) + ' more</li>' : '';
    $('jImportRejected').innerHTML = '<details><summary>' + plural(list.length, 'row') + ' not imported (reasons)</summary><ul>' + items + more + '</ul></details>';
  }

  function renderPreview(data) {
    st.preview = data;
    const rows = data.rows || [];
    const fresh = rows.filter(r => !r.duplicate).length;
    const dup = rows.length - fresh;
    const rej = (data.rejected || []).length;
    const notes = (data.notes || []).map(n => '<li>' + esc(n) + '</li>').join('');
    $('jImportSummary').innerHTML = '<div class="ti-counts"><span class="ti-fmt">' + esc(data.format_label || data.format || 'CSV') + '</span>'
      + '<span><b>' + fresh + '</b> new</span><span><b>' + dup + '</b> already in journal</span><span><b>' + rej + '</b> not imported</span></div>'
      + (notes ? '<ul class="ti-notes">' + notes + '</ul>' : '');
    if (!rows.length) {
      $('jImportPreview').innerHTML = '';
    } else {
      const body = rows.map(r => {
        const pnl = Number(r.realized_pnl);
        const cls = pnl > 0 ? 'pos' : (pnl < 0 ? 'neg' : '');
        return '<tr' + (r.added ? ' class="added"' : (r.duplicate ? ' class="dup"' : '')) + '>'
          + '<td>' + esc(r.trade_date) + '</td><td>' + esc(r.entry_time || '') + (r.exit_time ? '&ndash;' + esc(r.exit_time) : '') + '</td>'
          + '<td>' + esc(r.ticker) + '</td><td>' + (r.direction === 'SHORT' ? 'S' : 'L') + '</td>'
          + '<td class="num">' + esc(Number(r.size)) + '</td><td class="num">' + price(r.entry_price) + '</td><td class="num">' + price(r.exit_price) + '</td>'
          + '<td class="num ' + cls + '">' + money(r.realized_pnl) + '</td>'
          + '<td>' + (r.added ? '<span class="ti-new">added</span>' : (r.duplicate ? '<span class="ti-badge">duplicate</span>' : '<span class="ti-new">new</span>')) + '</td></tr>';
      }).join('');
      $('jImportPreview').innerHTML = '<table class="ti-table"><thead><tr><th>Date</th><th>Time (ET)</th><th>Ticker</th><th>L/S</th>'
        + '<th class="num">Size</th><th class="num">Entry</th><th class="num">Exit</th><th class="num">P&amp;L</th><th></th></tr></thead><tbody>' + body + '</tbody></table>';
    }
    renderRejected(data.rejected);
    setCommit(fresh);
  }

  async function readFile(file) {
    if (!file) return;
    $('jImportResult').innerHTML = '';
    if (file.size > 2 * 1024 * 1024) { showError('That file is over 2 MB. Export a shorter date range.'); return; }
    st.name = file.name;
    $('jImportDropMain').textContent = file.name;
    $('jImportDropSub').textContent = (file.size / 1024).toFixed(1) + ' KB · drop another file to replace';
    try { st.text = await file.text(); } catch (e) { showError('Could not read the file.'); return; }
    $('jImportSummary').innerHTML = '<span>Reading&hellip;</span>';
    let res, data;
    try {
      res = await fetch('/journal/import/preview', {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({csv: st.text})});
      data = await res.json();
    } catch (e) { showError('Preview unavailable: the server could not be reached.'); return; }
    if (!res.ok) { showError((data && data.detail) || ('Preview failed (' + res.status + ').')); return; }
    if (data.error) { showError(data.error); return; }
    renderPreview(data);
  }

  async function commit() {
    const n = Number($('jImportCommit').dataset.count || 0);
    if (!st.text || !n || st.busy) return;
    st.busy = true; setCommit(n);
    $('jImportCommit').textContent = 'Adding…';
    let res, data;
    try {
      res = await fetch('/journal/import/commit', {method: 'POST', headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({csv: st.text, book: st.book, account: $('jImportAccount').value.trim()})});
      data = await res.json();
    } catch (e) { data = null; }
    st.busy = false;
    if (!res || !res.ok || !data) {
      setCommit(n);
      $('jImportResult').innerHTML = '<span>' + esc((data && data.detail) || 'Import failed; nothing was saved.') + '</span>';
      return;
    }
    const added = Number(data.added) || 0;
    const parts = ['<b>Added ' + plural(added, 'trade') + '</b>'];
    if (data.skipped_duplicates) parts.push(plural(data.skipped_duplicates, 'duplicate') + ' skipped');
    if ((data.rejected || []).length) parts.push(plural(data.rejected.length, 'row') + ' not imported');
    const need = Number(data.needs_setup) || 0;
    const chip = need ? '<button type="button" class="ti-chip" id="jImportNeedsSetup">Needs setup (' + need + ')</button>' : '';
    $('jImportResult').innerHTML = '<span>' + parts.join(' &middot; ') + '</span>' + chip;
    renderRejected(data.rejected);
    // Mark the rows that went in. If the journal refused some, the server's
    // reasons are listed instead of guessing which rows those were.
    if (st.preview && added && added === n) {
      st.preview.rows.forEach(r => { if (!r.duplicate) r.added = true; });
      renderPreview(st.preview);
      renderRejected(data.rejected);
    }
    setCommit(0);
    const needBtn = $('jImportNeedsSetup');
    if (needBtn) needBtn.addEventListener('click', () => {
      closeImport();
      if (typeof switchJournalView === 'function') switchJournalView('trades');
    });
    if (added) {
      if (typeof refreshJournal === 'function') refreshJournal();
      window.dispatchEvent(new CustomEvent('nova:trade-logged', {detail: {index: null, imported: added}}));
    }
  }

  function init() {
    const open = $('jImportOpen'), back = $('jImportBackdrop');
    if (!open || !back) return;
    open.addEventListener('click', openImport);
    $('jImportClose').addEventListener('click', closeImport);
    back.addEventListener('click', e => { if (e.target === back) closeImport(); });
    document.addEventListener('keydown', e => { if (e.key === 'Escape' && back.style.display === 'flex') closeImport(); });
    $('jImportFile').addEventListener('change', e => readFile(e.target.files && e.target.files[0]));
    const drop = $('jImportDrop');
    ['dragenter', 'dragover'].forEach(t => drop.addEventListener(t, e => { e.preventDefault(); drop.classList.add('over'); }));
    ['dragleave', 'drop'].forEach(t => drop.addEventListener(t, e => { e.preventDefault(); drop.classList.remove('over'); }));
    drop.addEventListener('drop', e => readFile(e.dataTransfer && e.dataTransfer.files && e.dataTransfer.files[0]));
    document.querySelectorAll('#jImportBackdrop [data-tibook]').forEach(b => b.addEventListener('click', () => setBook(b.dataset.tibook)));
    $('jImportCommit').addEventListener('click', commit);
  }
  init();
})();
'''


def _splice(html: str, anchor: str, insert: str) -> str:
    if html.count(anchor) != 1:
        raise ValueError(f'trade import: anchor {anchor!r} must occur exactly once in DASHBOARD_HTML')
    return html.replace(anchor, insert + anchor)


def with_trade_import(html: str) -> str:
    """Append the import CSS to the stylesheet, the modal before the script, the JS to the script."""
    html = _splice(html, '</style>' + chr(10) + '</head>', IMPORT_CSS)
    html = _splice(html, chr(10) + '<script>' + chr(10), IMPORT_MODAL_HTML)
    return _splice(html, '</script>' + chr(10) + '</body>', IMPORT_JS)
