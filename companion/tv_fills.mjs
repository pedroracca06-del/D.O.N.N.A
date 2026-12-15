// NOVA companion: read the filled orders (executions) of the account TradingView is trading on,
// plus the order history (for the stop and target attached to each position).
// READ ONLY. It calls only metainfo(), currentAccount(), allExecutions() and ordersHistory() on TradingView's active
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
  try { var am = await b.accountsMetainfo(); (am || []).forEach(function (a) { if (String(a.id) === String(account) && a.name) account = a.name; }); } catch (e) {}
  var ex = await b.allExecutions();
  var hist = []; try { hist = (await b.ordersHistory()) || []; } catch (e) {}
  // Tradovate (2026-12-15): allExecutions() and ordersHistory() come back empty; the day's orders and each symbol's
  // executions are there
  if (!hist.length) { try { hist = (await b.orders()) || []; } catch (e) {} }
  if (!ex || !ex.length) {
    ex = [];
    var syms = {}; hist.forEach(function (o) { if (o && o.symbol) syms[String(o.symbol)] = 1; });
    var names = Object.keys(syms);
    for (var i = 0; i < names.length; i++) { try { ex = ex.concat((await b.executions(names[i])) || []); } catch (e) {} }
  }
  return {
    broker_id: String(mi.id || ''), broker_title: String(mi.title || ''), account: account == null ? '' : String(account),
    executions: (ex || []).map(function (e) {
      return {id: String(e.id), symbol: String(e.symbol), side: e.side, qty: e.qty, price: e.price, time: e.time,
              commission: e.commission == null ? null : e.commission};
    }),
    orders: hist.map(function (o) {
      var x = o.extra || {};
      return {id: String(o.id), symbol: String(o.symbol), side: o.side, type: o.type, status: o.status,
              stop_price: o.stopPrice == null ? null : o.stopPrice, limit_price: o.limitPrice == null ? null : o.limitPrice,
              placed: x.placingTime == null ? null : x.placingTime};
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
