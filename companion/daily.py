"""End-of-day "you vs NOVA" (Pedro, 2026-12-15).

After the close the companion reads what NOVA Companion called today from the chart (companion/tv_calls.mjs,
read-only) and today's Live + Eval trades from the journal, puts them side by side and saves the result as a
"You vs NOVA" day review in the Journal (Reflections). Facts only: which calls reached TP1 or were stopped, which of
them you took, early or late, and which you did not. Nothing here trades or changes the chart.
"""
from __future__ import annotations

import json
import re
import subprocess
from datetime import datetime, time as dtime
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

from companion.tv import CompanionError

ET = ZoneInfo("America/New_York")
SCRIPT = Path(__file__).resolve().parent / "tv_calls.mjs"
REPORT_AFTER = dtime(16, 15)
MATCH_BEFORE_MIN = 10   # you can be in up to 10 min before NOVA calls it
MATCH_AFTER_MIN = 20    # ... or up to 20 min after
_TIP = re.compile(r"^(?P<name>.+?) (?P<dir>long|short)\s*·\s*(?P<tf>\S+)\s*·\s*called (?P<called>\d\d:\d\d)\n"
                  r"entry (?P<entry>[\d.,]+)\s+stop (?P<stop>[\d.,]+)\s+TP1 (?P<tp1>[\d.,]+)\n"
                  r"(?P<res>TP1 hit|stopped) (?P<at>\d\d:\d\d)")


def read_calls(node_path: str = "node", timeout: int = 30) -> dict[str, Any]:
    try:
        done = subprocess.run([node_path, str(SCRIPT)], capture_output=True, text=True, encoding="utf-8",
                              errors="replace", timeout=timeout, check=False)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise CompanionError(f"reading NOVA's calls failed: {exc}") from None
    try:
        out = json.loads(done.stdout.strip() or "{}")
    except json.JSONDecodeError:
        raise CompanionError("reading NOVA's calls returned invalid JSON") from None
    if not isinstance(out, dict) or out.get("error"):
        raise CompanionError(str((out or {}).get("error") or "no calls"))
    return out


def _f(text: str) -> float:
    return float(text.replace(",", ""))


def calls_for_day(raw: dict, day, now_hhmm: str | None = None) -> list[dict]:
    """One row per NOVA call on `day` (New York), from the hover text of its ✓ / ✗ marks.

    The hover text has times but no date. The marks are made in time order (x, then id), so walking back from the
    newest one, a mark whose time is LATER than the one after it means midnight was crossed: from there on it is an
    earlier day. Only the marks after the last midnight count (and only if the newest is not later than now)."""
    marks = []
    for item in raw.get("items") or []:
        m = _TIP.match(str(item.get("tip") or ""))
        if m:
            marks.append((item.get("x") or 0, item.get("id") or 0, m))
    marks.sort(key=lambda t: (t[0], t[1]))
    today: list = []
    later = None
    for _x, _id, m in reversed(marks):
        at = _mins(m["at"])
        if later is None and now_hhmm is not None and at > _mins(now_hhmm):
            break                      # the newest mark is from an earlier day: nothing today
        if later is not None and at > later:
            break                      # midnight crossed
        today.append(m)
        later = at
    calls: dict[tuple, dict] = {}
    for m in reversed(today):
        key = (m["name"], m["dir"], m["tf"], m["called"])
        row = calls.setdefault(key, {"name": m["name"], "direction": "LONG" if m["dir"] == "long" else "SHORT",
                                     "tf": m["tf"], "called": m["called"], "entry": _f(m["entry"]),
                                     "stop": _f(m["stop"]), "tp1": _f(m["tp1"]), "result": None, "at": None})
        if m["res"] == "stopped" and row["result"] is None:
            row["result"], row["at"] = "stopped", m["at"]
        elif m["res"] == "TP1 hit":
            row["result"], row["at"] = "TP1", m["at"]
    # a setup called before midnight whose result came after it is yesterday's call
    return sorted((c for c in calls.values() if _mins(c["called"]) <= _mins(c["at"] or c["called"])),
                  key=lambda c: c["called"])


def _mins(hhmm: str) -> int:
    h, m = str(hhmm)[:5].split(":")
    return int(h) * 60 + int(m)


def match(trades: list[dict], calls: list[dict]) -> list[tuple[dict, dict | None]]:
    out = []
    for t in trades:
        best = None
        for c in calls:
            if c["direction"] != str(t.get("direction") or "").upper():
                continue
            gap = _mins(t.get("entry_time") or "00:00") - _mins(c["called"])
            if -MATCH_BEFORE_MIN <= gap <= MATCH_AFTER_MIN and (best is None or abs(gap) < abs(best[1])):
                best = (c, gap)
        out.append((t, best))
    return out


def _money(v: Any) -> str:
    try:
        n = float(v)
    except (TypeError, ValueError):
        return "?"
    return ("-$" if n < 0 else "+$") + f"{abs(n):,.2f}"


def report(day, calls: list[dict], trades: list[dict]) -> dict:
    lines = []
    res_txt = {"TP1": "✓ reached TP1", "stopped": "✗ stopped", None: "no result yet"}
    if calls:
        lines.append(f"NOVA called {len(calls)} setup{'s' if len(calls) != 1 else ''} on your chart:")
        for c in calls:
            lines.append(f"  {c['called']} {c['name']} {c['direction'].lower()} ({c['tf']}) - {res_txt[c['result']]}"
                         + (f" at {c['at']}" if c["at"] else ""))
    else:
        lines.append("NOVA called no setups on your chart today (or the chart was not on MNQ / NOVA was off).")
    pairs = match(trades, calls)
    total = sum(float(t.get("pnl") or t.get("realized_pnl") or 0) for t in trades)
    taken = set()
    if trades:
        lines.append("")
        lines.append(f"You: {len(trades)} trade{'s' if len(trades) != 1 else ''}, {_money(total)}")
        for t, best in pairs:
            head = (f"  {t.get('entry_time')} {str(t.get('direction', '')).lower()} {t.get('size')} {t.get('ticker') or ''} "
                    f"{t.get('entry_price')} -> {t.get('exit_price')}, {_money(t.get('pnl') or t.get('realized_pnl'))}")
            if best:
                c, gap = best
                taken.add(id(c))
                when = "before NOVA called it" if gap < 0 else "when NOVA called it" if gap == 0 else "after NOVA called it"
                head += f" - NOVA's {c['called']} {c['name']} {c['direction'].lower()} ({abs(gap)} min {when})" if gap else f" - NOVA's {c['called']} {c['name']} {c['direction'].lower()} ({when})"
            else:
                head += " - your own idea (no NOVA call that way within 20 min)"
            lines.append(head)
    else:
        lines.append("")
        lines.append("You: no trades today.")
    missed = [c for c in calls if id(c) not in taken]
    if missed and trades is not None:
        lines.append("")
        lines.append("NOVA calls you did not take: " + "; ".join(
            f"{c['called']} {c['name']} {c['direction'].lower()} ({res_txt[c['result']]})" for c in missed))
    books = [str(t.get("trade_mode") or "LIVE").upper() for t in trades]
    return {"period": "daily", "date": day.isoformat(), "title": "You vs NOVA",
            "summary": "\n".join(lines), "pnl": round(total, 2),
            "book": max(set(books), key=books.count) if books else "LIVE"}


class DailyReport:
    """Writes the day's "You vs NOVA" once, after 16:15 New York on weekdays."""

    def __init__(self, nova, logger, state_dir: Path, reader=read_calls, now=None):
        self.nova, self.logger, self.reader = nova, logger, reader
        self.done_file = Path(state_dir) / "daily.last"
        self.now = now or (lambda: datetime.now(ET))

    def due(self) -> bool:
        now = self.now()
        if now.weekday() >= 5 or now.time() < REPORT_AFTER:
            return False
        try:
            return self.done_file.read_text(encoding="ascii").strip() != now.date().isoformat()
        except OSError:
            return True

    def maybe_run(self) -> dict | None:
        if not self.due():
            return None
        now = self.now()
        day = now.date()
        calls = calls_for_day(self.reader(), day, now.strftime("%H:%M"))
        trades = [t for t in (self.nova.get_json("/journal/data").get("trades") or [])
                  if isinstance(t, dict) and t.get("trade_date") == day.isoformat()
                  and str(t.get("trade_mode") or "LIVE").upper() in ("LIVE", "EVAL")]
        trades.sort(key=lambda t: str(t.get("entry_time") or ""))
        body = report(day, calls, trades)
        body["id"] = "you-vs-nova-" + day.isoformat()
        self.nova.post_json("/journal/workspace/reflections", body)
        self.done_file.write_text(day.isoformat() + "\n", encoding="ascii")
        self.logger.info("Saved today's You vs NOVA review (%s calls, %s trades)", len(calls), len(trades))
        return body
