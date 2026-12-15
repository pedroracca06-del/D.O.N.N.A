"""Auto-log of trades taken in TradingView (Pedro, 2026-12-11).

Every FILLS_EVERY cycles the companion runs companion/tv_fills.mjs, a fixed read-only script that
returns the executions of the account TradingView is trading on (Paper Trading or a connected
Tradovate account) and the order history (stop and limit orders, so NOVA knows each position's stop
and target). When the set of executions changed, they are posted to NOVA's
POST /companion/fills, which pairs them into round trips and logs the finished ones in the journal
(Paper book for paper trading, Live book for Tradovate). NOVA skips trades it already has, so the
whole visible history can be sent every time. Nothing here places, changes or cancels orders.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
from datetime import datetime, time as dtime
from pathlib import Path
from zoneinfo import ZoneInfo
from typing import Any

from companion.tv import CompanionError

SCRIPT = Path(__file__).resolve().parent / "tv_fills.mjs"
FILLS_EVERY = 3            # heartbeat cycles (about 30 s while TradingView is up)
BROKERS = {"paper": "paper", "tradovate": "tradovate"}


def broker_kind(broker_id: str, title: str) -> str | None:
    text = f"{broker_id} {title}".lower()
    for key, kind in BROKERS.items():
        if key in text:
            return kind
    return None


def read_executions(node_path: str = "node", timeout: int = 20) -> dict[str, Any]:
    try:
        done = subprocess.run([node_path, str(SCRIPT)], capture_output=True, text=True, encoding="utf-8",
                              errors="replace", timeout=timeout, check=False)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise CompanionError(f"reading TradingView fills failed: {exc}") from None
    try:
        out = json.loads(done.stdout.strip() or "{}")
    except json.JSONDecodeError:
        raise CompanionError("reading TradingView fills returned invalid JSON") from None
    if not isinstance(out, dict) or out.get("error"):
        raise CompanionError(str((out or {}).get("error") or "no fills"))
    return out


def to_payload(raw: dict[str, Any], since_ms: int = 0) -> dict[str, Any] | None:
    kind = broker_kind(str(raw.get("broker_id") or ""), str(raw.get("broker_title") or ""))
    if kind is None:
        return None
    fills = []
    for e in raw.get("executions") or []:
        if not isinstance(e, dict):
            continue
        try:
            if since_ms and float(e.get("time") or 0) < since_ms:
                continue   # older than the day auto-log was switched on: those were logged by hand
        except (TypeError, ValueError):
            continue
        side = e.get("side")
        fills.append({
            "id": str(e.get("id") or ""), "symbol": str(e.get("symbol") or ""),
            "side": "buy" if side in (1, "1", "buy", "Buy") else "sell",
            "qty": e.get("qty"), "price": e.get("price"), "time": e.get("time"),
            "commission": e.get("commission"),   # TradingView's own fee for this fill (paper: $2.50 a contract)
        })
    orders = []
    for o in raw.get("orders") or []:
        if not isinstance(o, dict):
            continue
        try:
            if since_ms and float(o.get("placed") or 0) < since_ms - 86_400_000:
                continue
        except (TypeError, ValueError):
            continue
        orders.append({k: o.get(k) for k in ("id", "symbol", "side", "type", "status", "stop_price", "limit_price", "placed")})
    account = str(raw.get("account") or "")
    label = ("TradingView Paper" if kind == "paper" else "Tradovate") + (f" {account}" if account else "")
    return {"broker": kind, "account": label, "fills": fills[:500], "orders": orders[-1000:]}


def signature(payload: dict[str, Any]) -> str:
    ids = sorted(f["id"] for f in payload.get("fills") or [])
    return hashlib.sha256((payload.get("broker", "") + "|" + payload.get("account", "") + "|" + ",".join(ids)).encode()).hexdigest()


class FillSync:
    def __init__(self, nova, logger, state_dir: Path, reader=read_executions, on_added=None):
        self.nova, self.logger, self.reader = nova, logger, reader
        self.on_added = on_added   # called with the journal indexes of new trades (chart screenshot, 2026-12-15)
        self.sig_file = Path(state_dir) / "fills.sig"
        self.since_file = Path(state_dir) / "fills.since"
        self.cycle = 0

    def since_ms(self) -> int:
        """Auto-log starts on the day it was switched on (midnight New York); earlier fills are left alone."""
        try:
            return int(self.since_file.read_text(encoding="ascii").strip())
        except (OSError, ValueError):
            et = ZoneInfo("America/New_York")
            start = datetime.combine(datetime.now(et).date(), dtime(0, 0), tzinfo=et)
            value = int(start.timestamp() * 1000)
            self.since_file.write_text(str(value) + "\n", encoding="ascii")
            return value

    def maybe_sync(self) -> dict | None:
        self.cycle += 1
        if self.cycle % FILLS_EVERY != 1:
            return None
        return self.sync()

    def sync(self) -> dict | None:
        payload = to_payload(self.reader(), self.since_ms())
        if payload is None or not payload["fills"]:
            return None
        sig = signature(payload)
        try:
            if self.sig_file.read_text(encoding="ascii").strip() == sig:
                return None
        except OSError:
            pass
        result = self.nova.post_json("/companion/fills", payload)
        self.sig_file.write_text(sig + "\n", encoding="ascii")
        if result.get("added"):
            self.logger.info("Logged %s new %s trade(s) in NOVA", result.get("added"), result.get("book", ""))
            indexes = [t.get("index") for t in result.get("trades") or [] if isinstance(t, dict) and isinstance(t.get("index"), int)]
            if indexes and self.on_added is not None:
                try:
                    self.on_added(indexes)
                except Exception as exc:   # a screenshot must never cost the log
                    self.logger.info("Trade screenshot skipped: %s", exc)
        return result
