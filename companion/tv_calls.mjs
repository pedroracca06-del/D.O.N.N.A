// NOVA companion: read what NOVA Companion called today from the chart (Pedro, 2026-12-15).
// READ ONLY: it reads the indicator's label texts / hover texts and the bar times of the active chart.
// It never clicks, draws, changes the chart or touches orders, and the code below is fixed.
import { pathToFileURL } from 'node:url';

const cliPath = process.env.NOVA_TV_CLI || 'C:/Users/pedro/D.O.N.N.A/mcp/tradingview/src/cli/index.js';
const connPath = cliPath.replace(/[\\/]cli[\\/]index\.js$/, '/connection.js');

const READ_CALLS = `(function () {
  var cw = window.TradingViewApi._activeChartWidgetWV.value();
  var model = cw._chartWidget.model();
  var sources = model.model().dataSources();
  var out = [];
  for (var i = 0; i < sources.length; i++) {
    var s = sources[i];
    if (!s.metaInfo) continue;
    var name = ''; try { var m = s.metaInfo(); name = m.description || m.shortDescription || ''; } catch (e) { continue; }
    if (name.indexOf('NOVA Companion') === -1) continue;
    var coll = null;
    try { coll = s._graphics._primitivesCollection.dwglabels.get('labels').get(false); } catch (e) { coll = null; }
    if (!coll || !coll._primitivesDataById) continue;
    coll._primitivesDataById.forEach(function (v) {
      var text = String(v.t || ''), tip = String(v.tt || '');
      if (!tip && text.indexOf('entry ') === -1) return;
      // the label's x is NOT a bar index we can turn into a date; its order is the order the marks were made in
      out.push({text: text, tip: tip, price: v.y, x: v.x, id: v.id});
    });
  }
  var sym = ''; try { sym = model.mainSeries().symbol(); } catch (e) {}
  var res = ''; try { res = model.mainSeries().interval(); } catch (e) {}
  return {symbol: String(sym), resolution: String(res), items: out};
})()`;

try {
  const conn = await import(pathToFileURL(connPath).href);
  const out = await conn.evaluate(READ_CALLS);
  console.log(JSON.stringify(out || {error: 'empty result'}));
  process.exit(out && !out.error ? 0 : 1);
} catch (e) {
  console.log(JSON.stringify({error: String((e && e.message) || e)}));
  process.exit(1);
}
