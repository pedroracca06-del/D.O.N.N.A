"""Turn a broker or journal trades CSV into rows shaped like /journal/add bodies.

Pure and read-only: it parses text and returns dictionaries. It writes nothing,
calls no network and never touches trading code. The caller decides what to
save, and every row still goes through the journal's own validation.

The format is detected from the header row:

  tradovate_performance  Tradovate "Performance" report (Accounts -> settings
                         icon -> Performance -> dates -> Go -> Download CSV).
                         Columns relied on: symbol, qty, buyPrice, sellPrice,
                         pnl, boughtTimestamp, soldTimestamp, buyFillId,
                         sellFillId. Each row is one FIFO-matched lot (a buy fill
                         against a sell fill); rows of one direction that share a
                         fill are one position and are merged into one trade
                         (scale-ins / scale-outs).
  tradovate_orders       Tradovate "Orders" report. Columns relied on: B/S,
                         Contract, Product, avgPrice (or Avg Fill Price),
                         filledQty (or Filled Qty), Fill Time (or Timestamp),
                         Status, Account. Filled quantities are paired FIFO per
                         account and contract into flat-to-flat round trips; P&L
                         is points x the contract's point value.
  topstepx / generic     Loose header aliases (TopstepX, Alltra, hand-made).

Times with an explicit offset (ISO "+00:00"/"Z", Unix epoch numbers, or a
trailing ET/CT/UTC label) are converted to New York time. Times without one are
read as America/New_York and the result's ``notes`` says so.

A row that cannot be understood is reported in ``rejected`` with a reason
instead of being silently dropped, guessed at or half-imported.
"""
from __future__ import annotations

import csv
import io
import re
from collections import deque
from datetime import datetime, timedelta, timezone
from typing import Any, Iterable
from zoneinfo import ZoneInfo

MAX_ROWS = 2000
MAX_CHARS = 2_000_000
MAX_BYTES = 2 * 1024 * 1024

NY = ZoneInfo("America/New_York")

# Dollars per 1.0 point, per contract. A root that is not here is rejected when
# its P&L would have to be computed: we never guess a multiplier.
POINT_VALUES: dict[str, float] = {
    "MNQ": 2.0, "NQ": 20.0,
    "MES": 5.0, "ES": 50.0,
    "M2K": 5.0, "RTY": 50.0,
    "MYM": 0.5, "YM": 5.0,
    "MGC": 10.0, "GC": 100.0,
    "MCL": 100.0, "CL": 1000.0,
}

FORMAT_LABELS = {
    "tradovate_performance": "Tradovate Performance",
    "tradovate_orders": "Tradovate Orders",
    "topstepx": "TopstepX",
    "generic": "Generic CSV",
}
SOURCES = {
    "tradovate_performance": "import:tradovate",
    "tradovate_orders": "import:tradovate",
    "topstepx": "import:topstepx",
    "generic": "import:csv",
}

NAIVE_TIME_NOTE = "The file's times carry no timezone, so they were read as New York time (America/New_York)."
NO_COMMISSION_NOTE = "Tradovate leaves commissions out of this report, so commission is 0 on these trades."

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


# ── small parsers ─────────────────────────────────────────────────────────

def _norm(header: str) -> str:
    return re.sub(r"[^a-z0-9]", "", str(header or "").lower())


def _num(value: Any) -> float | None:
    """'1,234.50' -> 1234.5; '$(1,234.50)', '($5)', '-$5', '$-5' -> negative."""
    if value is None:
        return None
    text = re.sub(r"[$,\s]", "", str(value))
    if not text:
        return None
    negative = False
    if text.startswith("(") and text.endswith(")"):
        negative, text = True, text[1:-1]
    try:
        number = float(text)
    except ValueError:
        return None
    if number != number or number in (float("inf"), float("-inf")):
        return None
    return -abs(number) if negative else number


def _direction(value: Any) -> str | None:
    text = str(value or "").strip().upper()
    if text in {"LONG", "BUY", "B", "L", "BOT", "BOUGHT"}:
        return "LONG"
    if text in {"SHORT", "SELL", "S", "SLD", "SOLD"}:
        return "SHORT"
    return None


_CHICAGO = ZoneInfo("America/Chicago")
_TZ_LABELS = {
    "ET": NY, "EST": NY, "EDT": NY,
    "CT": _CHICAGO, "CST": _CHICAGO, "CDT": _CHICAGO,
    "UTC": timezone.utc, "GMT": timezone.utc,
}
_NAIVE_FORMATS = (
    "%m/%d/%Y %H:%M:%S", "%m/%d/%Y %H:%M", "%m/%d/%Y %I:%M:%S %p", "%m/%d/%Y %I:%M %p",
    "%m/%d/%y %H:%M:%S", "%m/%d/%y %H:%M", "%m/%d/%y %I:%M:%S %p",
    "%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y/%m/%d %H:%M:%S",
)


def parse_time(value: Any) -> tuple[datetime | None, bool]:
    """Return (New York datetime, had_explicit_zone) or (None, False)."""
    text = str(value or "").strip()
    if not text:
        return None, False
    if re.fullmatch(r"\d{10}(\d{3})?(\.\d+)?", text):
        seconds = float(text) / (1000.0 if len(text.split(".")[0]) == 13 else 1.0)
        return datetime.fromtimestamp(seconds, tz=timezone.utc).astimezone(NY), True
    zone = None
    parts = text.rsplit(" ", 1)
    if len(parts) == 2 and parts[1].upper() in _TZ_LABELS:
        zone, text = _TZ_LABELS[parts[1].upper()], parts[0].strip()
    parsed = None
    iso = text[:-1] + "+00:00" if text.endswith("Z") else text
    try:
        parsed = datetime.fromisoformat(iso)
    except ValueError:
        for fmt in _NAIVE_FORMATS:
            try:
                parsed = datetime.strptime(text, fmt)
                break
            except ValueError:
                continue
    if parsed is None:
        return None, False
    if parsed.tzinfo is not None:
        return parsed.astimezone(NY), True
    if zone is not None:
        return parsed.replace(tzinfo=zone).astimezone(NY), True
    return parsed.replace(tzinfo=NY), False


def _stamp(value: Any) -> tuple[str, str]:
    """(YYYY-MM-DD, HH:MM) in New York time, or ('', ''). A date alone gives (date, '')."""
    text = str(value or "").strip()
    for fmt in ("%m/%d/%Y", "%Y-%m-%d", "%m/%d/%y"):
        try:
            return datetime.strptime(text, fmt).strftime("%Y-%m-%d"), ""
        except ValueError:
            pass
    moment, _ = parse_time(text)
    if moment is not None:
        return moment.strftime("%Y-%m-%d"), moment.strftime("%H:%M")
    return "", ""


def trading_date(moment: datetime) -> str:
    """CME trade date: Globex reopens at 18:00 ET, so evening fills belong to the next day."""
    ny = moment.astimezone(NY)
    return (ny.date() + timedelta(days=1) if ny.hour >= 18 else ny.date()).isoformat()


def _root_symbol(contract: str) -> str:
    """CON.F.US.MNQ.Z25 -> MNQ, MNQZ6 -> MNQ, M2KH7 -> M2K, NQ 12-26 -> NQ."""
    text = str(contract or "").strip().upper()
    if "." in text:
        for part in (p for p in text.split(".") if p):
            if re.fullmatch(r"[A-Z][A-Z0-9]{0,3}", part) and part not in {"CON", "F", "US"}:
                return part
    text = text.split(" ")[0]
    match = re.fullmatch(r"([A-Z][A-Z0-9]{0,3}?)([FGHJKMNQUVXZ]\d{1,2})", text)
    return match.group(1) if match else text


def _num_key(value: Any) -> str:
    if value in (None, ""):
        return ""
    try:
        return f"{float(value):.4f}"
    except (TypeError, ValueError):
        return str(value)


def trade_key(row: dict[str, Any]) -> str:
    """Stable identity used to skip trades that are already in the journal."""
    return "|".join((
        str(row.get("trade_date", "") or ""),
        str(row.get("ticker", "") or "").upper(),
        str(row.get("direction", "") or "").upper(),
        str(row.get("entry_time", "") or ""),
        _num_key(row.get("entry_price")),
        _num_key(row.get("exit_price")),
        _num_key(row.get("size")),
    ))


class _Cols:
    """Header lookup by normalized name. Tradovate's Orders report carries pairs
    that normalize alike (filledQty / Filled Qty), so the first non-empty wins."""

    def __init__(self, fieldnames: list[str]):
        self.by_norm: dict[str, list[str]] = {}
        for name in fieldnames:
            if name:
                self.by_norm.setdefault(_norm(name), []).append(name)

    def has(self, *names: str) -> bool:
        return all(_norm(n) in self.by_norm for n in names)

    def get(self, raw: dict[str, Any], *names: str) -> str:
        for name in names:
            for header in self.by_norm.get(_norm(name), []):
                value = raw.get(header)
                if value is not None and str(value).strip() != "":
                    return str(value).strip()
        return ""


def detect_format(fieldnames: Iterable[str]) -> str:
    cols = _Cols(list(fieldnames or []))
    if cols.has("symbol", "buyPrice", "sellPrice", "boughtTimestamp", "soldTimestamp", "qty"):
        return "tradovate_performance"
    if cols.has("B/S", "Contract", "filledQty") and (cols.has("avgPrice") or cols.has("Avg Fill Price")) \
            and (cols.has("Fill Time") or cols.has("Timestamp")):
        return "tradovate_orders"
    if cols.has("ContractName", "EnteredAt", "ExitedAt"):
        return "topstepx"
    return "generic"


def _base_row(**fields: Any) -> dict[str, Any]:
    row = {
        "ticker": "", "direction": "", "trade_mode": "LIVE", "trade_date": "",
        "trade_date_explicit": True, "entry_time": "", "exit_time": "",
        "entry_price": None, "exit_price": None, "size": 1.0, "commission": 0.0,
        "account": "", "notes": "",
    }
    row.update(fields)
    return row


def _reject(line: Any, reason: str) -> dict[str, Any]:
    # "row" is the line number in the file (the header is line 1).
    return {"row": line, "reason": reason}


def _wavg(pairs: list[tuple[float, float]]) -> float:
    qty = sum(q for q, _ in pairs)
    return round(sum(q * p for q, p in pairs) / qty, 6) if qty else 0.0


# ── Tradovate Performance ─────────────────────────────────────────────────

def _parse_performance(records: list[tuple[int, dict]], cols: _Cols) -> dict[str, Any]:
    lots: list[dict[str, Any]] = []
    rejected: list[dict[str, Any]] = []
    naive = False
    for line, raw in records:
        symbol = cols.get(raw, "symbol")
        root = _root_symbol(symbol)
        qty = _num(cols.get(raw, "qty"))
        buy, sell = _num(cols.get(raw, "buyPrice")), _num(cols.get(raw, "sellPrice"))
        pnl = _num(cols.get(raw, "pnl"))
        bought, b_explicit = parse_time(cols.get(raw, "boughtTimestamp"))
        sold, s_explicit = parse_time(cols.get(raw, "soldTimestamp"))
        if not symbol:
            rejected.append(_reject(line, "no symbol"))
            continue
        if not qty or qty <= 0:
            rejected.append(_reject(line, "quantity is missing or not a positive number"))
            continue
        if buy is None or sell is None:
            rejected.append(_reject(line, f"price {cols.get(raw, 'buyPrice')} / {cols.get(raw, 'sellPrice')} "
                                          "is not a plain decimal number (fractional quotes are not supported)"))
            continue
        if bought is None or sold is None:
            rejected.append(_reject(line, "bought or sold time is missing or unreadable"))
            continue
        naive = naive or not b_explicit or not s_explicit
        buy_id, sell_id = cols.get(raw, "buyFillId"), cols.get(raw, "sellFillId")
        if bought != sold:
            long = bought < sold
        elif buy_id.isdigit() and sell_id.isdigit() and buy_id != sell_id:
            long = int(buy_id) < int(sell_id)  # fill ids increase over time
        else:
            rejected.append(_reject(line, "bought and sold at the same moment; cannot tell long from short"))
            continue
        if pnl is None:
            if root not in POINT_VALUES:
                rejected.append(_reject(line, f"no P&L and unknown contract {root or symbol} (no point value)"))
                continue
            pnl = (sell - buy) * qty * POINT_VALUES[root]
        lots.append({
            "line": line, "root": root, "qty": qty, "pnl": pnl,
            "direction": "LONG" if long else "SHORT",
            "entry_price": buy if long else sell, "exit_price": sell if long else buy,
            "entry_at": bought if long else sold, "exit_at": sold if long else bought,
            "fills": {f"b{buy_id}" if buy_id else f"b@{line}", f"s{sell_id}" if sell_id else f"s@{line}"},
        })

    # Group lots of one position: same root and direction, sharing a fill id.
    groups: list[list[dict[str, Any]]] = []
    owner: dict[tuple[str, str, str], int] = {}
    for lot in lots:
        keys = [(lot["root"], lot["direction"], f) for f in lot["fills"]]
        hits = sorted({owner[k] for k in keys if k in owner})
        if not hits:
            groups.append([])
            target = len(groups) - 1
        else:
            target = hits[0]
            for other in hits[1:]:
                for member in groups[other]:
                    groups[target].append(member)
                    for f in member["fills"]:
                        owner[(member["root"], member["direction"], f)] = target
                groups[other] = []
        groups[target].append(lot)
        for k in keys:
            owner[k] = target

    rows: list[dict[str, Any]] = []
    merged = 0
    for group in groups:
        if not group:
            continue
        merged += len(group) - 1
        entry_at = min(g["entry_at"] for g in group)
        exit_at = max(g["exit_at"] for g in group)
        rows.append(_base_row(
            ticker=group[0]["root"], direction=group[0]["direction"],
            trade_date=trading_date(entry_at),
            entry_time=entry_at.strftime("%H:%M"), exit_time=exit_at.strftime("%H:%M"),
            entry_price=_wavg([(g["qty"], g["entry_price"]) for g in group]),
            exit_price=_wavg([(g["qty"], g["exit_price"]) for g in group]),
            size=float(sum(g["qty"] for g in group)),
            realized_pnl=round(sum(g["pnl"] for g in group), 2),
            lines=sorted(g["line"] for g in group), _sort=entry_at,
        ))
    rows.sort(key=lambda r: r.pop("_sort"))
    notes = [NO_COMMISSION_NOTE]
    if merged:
        notes.append(f"{merged} report row(s) sharing fills with another row were merged into one trade (scale-ins/outs).")
    if naive:
        notes.insert(0, NAIVE_TIME_NOTE)
    return {"rows": rows, "rejected": rejected, "notes": notes}


# ── Tradovate Orders ──────────────────────────────────────────────────────

def match_fills(fills: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Pair fills into round-trip trades (FIFO, scale-ins and scale-outs, reversals).

    Each fill: {line, sign (+1 buy / -1 sell), qty, price, at (aware datetime), root, contract, account}.
    Returns (trade rows, still-open positions as {contract, account, qty, lines}).
    """
    rows: list[dict[str, Any]] = []
    fills.sort(key=lambda f: (f["at"], f["line"]))
    books: dict[tuple[str, str], dict[str, Any]] = {}
    for fill in fills:
        book = books.setdefault((fill["account"], fill["contract"]), {"pos": 0.0, "lots": deque(), "trade": None})
        remaining = fill["qty"]
        while remaining > 1e-9:
            trade = book["trade"]
            if trade is None or (book["pos"] > 0) == (fill["sign"] > 0):
                # Opening or adding (scale-in).
                if trade is None:
                    trade = book["trade"] = {
                        "direction": "LONG" if fill["sign"] > 0 else "SHORT", "root": fill["root"],
                        "account": fill["account"], "entries": [], "exits": [], "points": 0.0, "lines": set(),
                    }
                book["lots"].append([remaining, fill["price"]])
                trade["entries"].append((remaining, fill["price"], fill["at"]))
                trade["lines"].add(fill["line"])
                book["pos"] += fill["sign"] * remaining
                remaining = 0.0
                continue
            # Closing against the oldest open lot (FIFO); scale-outs close in pieces.
            lot = book["lots"][0]
            matched = min(lot[0], remaining)
            trade["points"] += (fill["price"] - lot[1]) * matched * (1 if trade["direction"] == "LONG" else -1)
            trade["exits"].append((matched, fill["price"], fill["at"]))
            trade["lines"].add(fill["line"])
            lot[0] -= matched
            remaining -= matched
            book["pos"] += fill["sign"] * matched
            if lot[0] <= 1e-9:
                book["lots"].popleft()
            if abs(book["pos"]) <= 1e-9:
                book["pos"] = 0.0
                rows.append(_orders_trade(trade))
                book["trade"] = None  # any remainder reverses into a new trade

    still_open = []
    for (account, contract), book in books.items():
        if book["trade"] is not None:
            still_open.append({"contract": contract, "account": account, "qty": abs(book["pos"]),
                               "lines": sorted(book["trade"]["lines"])})
    rows.sort(key=lambda r: r.pop("_sort"))
    return rows, still_open


def _parse_orders(records: list[tuple[int, dict]], cols: _Cols) -> dict[str, Any]:
    fills: list[dict[str, Any]] = []
    rejected: list[dict[str, Any]] = []
    ignored = 0
    naive = False
    for line, raw in records:
        qty = _num(cols.get(raw, "filledQty", "Filled Qty"))
        if not qty or qty <= 0 or cols.get(raw, "Status").upper() == "REJECTED":
            ignored += 1  # cancelled / working / rejected order with nothing filled
            continue
        side = _direction(cols.get(raw, "B/S"))
        contract = cols.get(raw, "Contract")
        root = _root_symbol(cols.get(raw, "Product") or contract)
        price = _num(cols.get(raw, "avgPrice", "Avg Fill Price"))
        moment, explicit = parse_time(cols.get(raw, "Fill Time", "Timestamp"))
        if side is None:
            rejected.append(_reject(line, "B/S is not Buy or Sell"))
        elif not contract:
            rejected.append(_reject(line, "no contract"))
        elif price is None:
            rejected.append(_reject(line, "fill price is not a number"))
        elif moment is None:
            rejected.append(_reject(line, "fill time is missing or unreadable"))
        elif root not in POINT_VALUES:
            rejected.append(_reject(line, f"unknown contract {root} (no point value), so its P&L can't be computed"))
        else:
            naive = naive or not explicit
            fills.append({
                "line": line, "sign": 1 if side == "LONG" else -1, "qty": qty, "price": price,
                "at": moment, "root": root, "contract": contract.upper(),
                "account": cols.get(raw, "Account"),
            })

    rows, still_open = match_fills(fills)
    for pos in still_open:
        for line in pos["lines"]:
            rejected.append(_reject(line, f"{pos['contract']} position still open at the end of the file "
                                          f"({pos['qty']:g} contract(s)); export a range that includes the exit"))
    rejected.sort(key=lambda r: r["row"])
    notes = [NO_COMMISSION_NOTE]
    if ignored:
        notes.append(f"{ignored} order(s) with nothing filled (cancelled, rejected or working) were ignored.")
    if naive:
        notes.insert(0, NAIVE_TIME_NOTE)
    return {"rows": rows, "rejected": rejected, "notes": notes}


def _orders_trade(trade: dict[str, Any]) -> dict[str, Any]:
    entry_at = trade["entries"][0][2]
    exit_at = trade["exits"][-1][2]
    return _base_row(
        ticker=trade["root"], direction=trade["direction"], trade_date=trading_date(entry_at),
        entry_time=entry_at.strftime("%H:%M"), exit_time=exit_at.strftime("%H:%M"),
        entry_price=_wavg([(q, p) for q, p, _ in trade["entries"]]),
        exit_price=_wavg([(q, p) for q, p, _ in trade["exits"]]),
        size=float(sum(q for q, _, _ in trade["entries"])),
        realized_pnl=round(trade["points"] * POINT_VALUES[trade["root"]], 2),
        account=trade["account"], lines=sorted(trade["lines"]), _sort=entry_at,
    )


# ── generic / TopstepX ────────────────────────────────────────────────────

def _parse_generic(records: list[tuple[int, dict]], fieldnames: list[str]) -> dict[str, Any]:
    by_norm = {_norm(h): h for h in fieldnames if h}
    column: dict[str, str] = {}
    for field, aliases in _ALIASES.items():
        for alias in aliases:
            if alias in by_norm:
                column[field] = by_norm[alias]
                break
    if "ticker" not in column or "direction" not in column or not (
        "realized_pnl" in column or ("entry_price" in column and "exit_price" in column)
    ):
        return {"error": "Could not find the needed columns (instrument, side, and P&L or entry/exit prices).",
                "columns_seen": list(fieldnames)}
    rows: list[dict[str, Any]] = []
    rejected: list[dict[str, Any]] = []
    naive = False
    for index, raw in records:
        get = lambda f: (raw.get(column[f]) if f in column else None)  # noqa: E731
        direction = _direction(get("direction"))
        if not direction:
            rejected.append(_reject(index, "side is not long or short"))
            continue
        entry, exit_, size = _num(get("entry_price")), _num(get("exit_price")), _num(get("size"))
        pnl = _num(get("realized_pnl"))
        commission = _num(get("commission")) or 0.0
        if pnl is None and (entry is None or exit_ is None):
            rejected.append(_reject(index, "no P&L and no entry/exit prices"))
            continue
        entry_date, entry_time = _stamp(get("entry_at"))
        _, exit_time = _stamp(get("exit_at"))
        if entry_time and not parse_time(get("entry_at"))[1]:
            naive = True
        day = _stamp(get("trade_date"))[0] or entry_date
        if not day:
            rejected.append(_reject(index, "no usable date"))
            continue
        row = _base_row(
            ticker=_root_symbol(str(get("ticker") or "")) or "UNKNOWN", direction=direction,
            trade_date=day, entry_time=entry_time, exit_time=exit_time,
            entry_price=entry, exit_price=exit_, size=size if size else 1.0,
            commission=abs(commission), account=str(get("account") or "").strip(), lines=[index],
        )
        if pnl is not None:
            row["realized_pnl"] = pnl
        rows.append(row)
    return {"rows": rows, "rejected": rejected, "notes": [NAIVE_TIME_NOTE] if naive else []}


# ── entry point ───────────────────────────────────────────────────────────

def parse_trades_csv(text: str) -> dict[str, Any]:
    empty: dict[str, Any] = {"rows": [], "rejected": [], "notes": [], "format": None, "format_label": None}
    if not isinstance(text, str) or not text.strip():
        return {**empty, "error": "The file is empty."}
    if len(text) > MAX_CHARS:
        return {**empty, "error": "The file is too large (2 MB at most)."}
    text = text.lstrip("﻿")
    # Delimiter from the header line alone: data cells ("S&P 500", "$(1,234.50)")
    # can fool a sniffer, a header row cannot.
    header_line = text.split("\n", 1)[0]
    delimiter = max((",", ";", "\t"), key=header_line.count)
    reader = csv.DictReader(io.StringIO(text), delimiter=delimiter)
    fieldnames = [str(h or "").strip() for h in (reader.fieldnames or [])]
    if not any(fieldnames):
        return {**empty, "error": "No header row found."}
    reader.fieldnames = fieldnames

    records: list[tuple[int, dict]] = []
    over = None
    for index, raw in enumerate(reader, start=2):
        if not any(str(v or "").strip() for k, v in raw.items() if k is not None and isinstance(v, str)):
            continue
        if len(records) >= MAX_ROWS:
            over = _reject(index, f"stopped after {MAX_ROWS} rows; split the file")
            break
        records.append((index, raw))

    fmt = detect_format(fieldnames)
    if fmt == "tradovate_performance":
        out = _parse_performance(records, _Cols(fieldnames))
    elif fmt == "tradovate_orders":
        out = _parse_orders(records, _Cols(fieldnames))
    else:
        out = _parse_generic(records, fieldnames)
        if out.get("error"):
            return {**empty, "format": fmt, "format_label": FORMAT_LABELS[fmt], **out}
    for row in out["rows"]:
        row["source"] = SOURCES[fmt]
    if over:
        out["rejected"].append(over)
    return {
        "rows": out["rows"], "rejected": out["rejected"], "notes": out["notes"],
        "format": fmt, "format_label": FORMAT_LABELS[fmt], "error": None,
    }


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
