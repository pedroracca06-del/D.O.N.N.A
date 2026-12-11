// NOVA companion: read the filled orders (executions) of the account TradingView is trading on.
// READ ONLY. It calls only metainfo(), currentAccount() and allExecutions() on TradingView's active
// broker (Paper Trading or a connected broker such as Tradovate). It never places, modifies or
// cancels anything, and the code below is fixed: nothing from outside is evaluated.
import { pathToFileURL } from 'node:url';

const cliPath = process.env.NOVA_TV_CLI || 'C:/Users/pedro/D.O.N.N.A/mcp/tradingview/src/cli/index.js';
const connPath = cliPath.replace(/[\\/]cli[\\/]index\.js$/, '/connection.js');

const READ_EXECUTIONS = `(async function () {
  var t = window.TradingViewApi && window.TradingViewApi.trading && window.TradingViewApi.trading();
  if (!t) return {error: 'trading is not available in this TradingView window'};
  var b = t.activeBroker(); if (b && typeof b.value === 'function') b = b.value();
  if (!b) return {error: 'no broker is connected in TradingView'};
  var mi = b.metainfo() || {};
  var account = null; try { account = await b.currentAccount(); } catch (e) {}
  var ex = await b.allExecutions();
  return {
    broker_id: String(mi.id || ''), broker_title: String(mi.title || ''), account: account == null ? '' : String(account),
    executions: (ex || []).map(function (e) {
      return {id: String(e.id), symbol: String(e.symbol), side: e.side, qty: e.qty, price: e.price, time: e.time,
              commission: e.commission == null ? null : e.commission};
    })
  };
})()`;

try {
  const conn = await import(pathToFileURL(connPath).href);
  const out = await (conn.evaluateAsync || conn.evaluate)(READ_EXECUTIONS);
  console.log(JSON.stringify(out || {error: 'empty result'}));
  process.exit(out && !out.error ? 0 : 1);
} catch (e) {
  console.log(JSON.stringify({error: String((e && e.message) || e)}));
  process.exit(1);
}
