"""Turn a broker or journal trades CSV into rows shaped like /journal/add bodies.

Pure and read-only: it parses text and returns dictionaries. It writes nothing,
calls no network and never touches trading code. The caller decides what to
save, and every row still goes through the journal's own validation.

Headers are matched by loose aliases (TopstepX, Alltra and generic exports use
different names), so an unknown column is ignored rather than guessed at. A row
that cannot be understood is reported in ``rejected`` with a reason instead of
being silently dropped or half-imported.
"""
from __future__ import annotations

import csv
import io
import re
from datetime import datetime
from typing import Any, Iterable

MAX_ROWS = 2000
MAX_CHARS = 2_000_000

_ALIASES: dict[str, tuple[str, ...]] = {
    "ticker": ("contractname", "contract", "symbol", "instrument", "ticker", "market"),
    "direction": ("type", "side", "direction", "position", "tradetype"),
    "entry_price": ("entryprice", "entry", "avgentry", "openprice", "entryfillprice"),
    "exit_price": ("exitprice", "exit", "avgexit", "closeprice", "exitfillprice"),
    "size": ("size", "qty", "quantity", "contracts", "lots"),
    "realized_pnl": ("pnl", "netpnl", "realizedpnl", "profit", "netprofit", "netpl", "pl"),
    "commission": ("fees", "commissions", "commission", "fee"),
    "entry_at": ("enteredat", "entrytime", "opentime", "entrydate", "openedat", "opendate", "entrytimestamp"),
    "exit_at": ("exitedat", "exittime", "closetime", "exitdate", "closedat", "closedate", "exittimestamp"),
    "trade_date": ("tradeday", "tradedate", "date", "day"),
    "account": ("account", "accountname", "accountid"),
}


def _norm(header: str) -> str:
    return re.sub(r"[^a-z0-9]", "", header.lower())


def _num(value: Any) -> float | None:
    if value is None:
        return None
    text = str(value).strip()
    if not text:
        return None
    negative = text.startswith("(") and text.endswith(")")
    text = re.sub(r"[()$,\s]", "", text)
    try:
        number = float(text)
    except ValueError:
        return None
    return -abs(number) if negative else number


def _direction(value: Any) -> str | None:
    text = str(value or "").strip().upper()
    if text in {"LONG", "BUY", "B", "L"}:
        return "LONG"
    if text in {"SHORT", "SELL", "S"}:
        return "SHORT"
    return None


def _stamp(value: Any) -> tuple[str, str]:
    """Return (YYYY-MM-DD, HH:MM) from a timestamp string, or ('', '')."""
    text = str(value or "").strip()
    if not text:
        return "", ""
    cleaned = text.replace("Z", "+00:00")
    for candidate in (cleaned, cleaned.replace("/", "-")):
        try:
            parsed = datetime.fromisoformat(candidate)
            return parsed.strftime("%Y-%m-%d"), parsed.strftime("%H:%M")
        except ValueError:
            pass
    for fmt in ("%m/%d/%Y %H:%M:%S", "%m/%d/%Y %H:%M", "%m/%d/%Y", "%Y-%m-%d"):
        try:
            parsed = datetime.strptime(text, fmt)
            return parsed.strftime("%Y-%m-%d"), parsed.strftime("%H:%M") if "H" in fmt else ""
        except ValueError:
            pass
    return "", ""


def _root_symbol(contract: str) -> str:
    """CON.F.US.MNQ.Z25 -> MNQ, MNQZ5 -> MNQ, NQ 12-26 -> NQ."""
    text = contract.strip().upper()
    if "." in text:
        parts = [p for p in text.split(".") if p]
        for part in parts:
            if re.fullmatch(r"[A-Z]{1,4}", part) and part not in {"CON", "F", "US"}:
                return part
    match = re.match(r"^([A-Z]{1,4}?)([FGHJKMNQUVXZ]\d{1,2})?(?:\s.*)?$", text)
    return match.group(1) if match else text


def trade_key(row: dict[str, Any]) -> str:
    """Stable identity used to skip trades that are already in the journal."""
    return "|".join(
        str(row.get(k, "")) for k in ("trade_date", "ticker", "direction", "entry_time", "entry_price", "exit_price", "size")
    )


def parse_trades_csv(text: str) -> dict[str, Any]:
    if not isinstance(text, str) or not text.strip():
        return {"rows": [], "rejected": [], "error": "The file is empty."}
    if len(text) > MAX_CHARS:
        return {"rows": [], "rejected": [], "error": "The file is too large."}
    text = text.lstrip("﻿")
    try:
        dialect = csv.Sniffer().sniff(text[:4096], delimiters=",;\t")
    except csv.Error:
        dialect = csv.excel
    reader = csv.DictReader(io.StringIO(text), dialect=dialect)
    if not reader.fieldnames:
        return {"rows": [], "rejected": [], "error": "No header row found."}

    by_norm = {_norm(h): h for h in reader.fieldnames if h}
    column: dict[str, str] = {}
    for field, aliases in _ALIASES.items():
        for alias in aliases:
            if alias in by_norm:
                column[field] = by_norm[alias]
                break
    if "ticker" not in column or "direction" not in column or not (
        "realized_pnl" in column or ("entry_price" in column and "exit_price" in column)
    ):
        return {
            "rows": [], "rejected": [],
            "error": "Could not find the needed columns (instrument, side, and P&L or entry/exit prices).",
            "columns_seen": list(reader.fieldnames),
        }

    rows: list[dict[str, Any]] = []
    rejected: list[dict[str, Any]] = []
    for index, raw in enumerate(reader, start=2):
        if len(rows) + len(rejected) >= MAX_ROWS:
            rejected.append({"line": index, "reason": f"stopped after {MAX_ROWS} rows"})
            break
        get = lambda f: (raw.get(column[f]) if f in column else None)  # noqa: E731
        direction = _direction(get("direction"))
        if not direction:
            rejected.append({"line": index, "reason": "side is not long or short"})
            continue
        entry, exit_, size = _num(get("entry_price")), _num(get("exit_price")), _num(get("size"))
        pnl = _num(get("realized_pnl"))
        commission = _num(get("commission")) or 0.0
        if pnl is None and (entry is None or exit_ is None):
            rejected.append({"line": index, "reason": "no P&L and no entry/exit prices"})
            continue
        entry_date, entry_time = _stamp(get("entry_at"))
        _, exit_time = _stamp(get("exit_at"))
        day = _stamp(get("trade_date"))[0] or entry_date
        if not day:
            rejected.append({"line": index, "reason": "no usable date"})
            continue
        row: dict[str, Any] = {
            "ticker": _root_symbol(str(get("ticker") or "")) or "UNKNOWN",
            "direction": direction,
            "trade_mode": "LIVE",
            "trade_date": day,
            "trade_date_explicit": True,
            "entry_time": entry_time,
            "exit_time": exit_time,
            "entry_price": entry,
            "exit_price": exit_,
            "size": size if size else 1.0,
            "commission": abs(commission),
            "account": str(get("account") or "").strip(),
            "notes": "Imported from CSV",
        }
        if pnl is not None:
            row["realized_pnl"] = pnl
        rows.append(row)
    return {"rows": rows, "rejected": rejected, "error": None}


def mark_duplicates(rows: Iterable[dict[str, Any]], existing: Iterable[dict[str, Any]]) -> list[dict[str, Any]]:
    seen = {trade_key(t) for t in existing}
    out = []
    for row in rows:
        marked = dict(row)
        key = trade_key(row)
        marked["duplicate"] = key in seen
        seen.add(key)
        out.append(marked)
    return out
