"""Judgment test: do Pedro's logged trades have an edge, setup by setup?

Read-only. Reads a journal JSON file (a list of trade records, the same shape
NOVA's journal stores) and prints, per setup and for "rules followed" versus
"rules broken", the number of trades, average P&L per trade net of what was
logged, win rate, and a bootstrap 95% interval for the average.

Honesty gates, so a small sample cannot fake a result:
  * fewer than MIN_TRADES (20) trades  -> "too few to say anything"
  * 20 to 59 trades                    -> numbers shown, verdict "not enough yet"
  * 60 or more and the interval's lower bound is above zero -> "edge shown so far"
  * otherwise                          -> "no edge shown"
Even the best verdict is evidence about the past sample, not a promise.

Usage:  python tools/judgment_test.py path/to/journal.json [--mode LIVE]
No broker, execution or network code is involved.
"""
from __future__ import annotations

import argparse
import json
import random
import statistics
import sys
from collections import defaultdict
from typing import Any

MIN_TRADES = 20
CONFIDENT_TRADES = 60
BOOTSTRAP_DRAWS = 5000
SEED = 20261208
_CLOSED = {"WIN", "LOSS", "BREAKEVEN", "EOD_CLOSE"}
_RULE_BREAK_FLAGS = ("broke_rules", "rule_break", "revenge", "fomo", "oversized", "moved_stop", "overtraded", "no_plan")


def _setup(trade: dict[str, Any]) -> str:
    label = str(trade.get("setup_type") or trade.get("protocol") or "").strip().upper()
    if label == "POWELL_10AM":  # stored code for the 10 AM reversal; keep it in one bucket
        label = "10 AM REVERSAL"
    return label or "UNTAGGED"


def _broke_rules(trade: dict[str, Any]) -> bool:
    flags = trade.get("behavioral_flags") or []
    text = " ".join(str(f).lower().replace(" ", "_") for f in flags if isinstance(f, (str, int)))
    return any(flag in text for flag in _RULE_BREAK_FLAGS)


def _pnl(trade: dict[str, Any]) -> float | None:
    try:
        return float(trade.get("realized_pnl", trade.get("pnl")))
    except (TypeError, ValueError):
        return None


def bootstrap_ci(values: list[float], draws: int = BOOTSTRAP_DRAWS, seed: int = SEED) -> tuple[float, float]:
    rng = random.Random(seed)
    n = len(values)
    means = sorted(statistics.fmean(rng.choices(values, k=n)) for _ in range(draws))
    return means[int(0.025 * draws)], means[int(0.975 * draws) - 1]


def summarize(values: list[float]) -> dict[str, Any]:
    n = len(values)
    if n < MIN_TRADES:
        return {"n": n, "verdict": "too few to say anything", "avg": round(statistics.fmean(values), 2) if n else None}
    lo, hi = bootstrap_ci(values)
    avg = statistics.fmean(values)
    wins = sum(1 for v in values if v > 0)
    if n < CONFIDENT_TRADES:
        verdict = "not enough yet"
    elif lo > 0:
        verdict = "edge shown so far"
    else:
        verdict = "no edge shown"
    return {"n": n, "avg": round(avg, 2), "win_rate": round(wins / n, 3), "ci95": [round(lo, 2), round(hi, 2)],
            "total": round(sum(values), 2), "verdict": verdict}


def analyse(trades: list[dict[str, Any]], mode: str = "LIVE") -> dict[str, Any]:
    by_setup: dict[str, list[float]] = defaultdict(list)
    by_rules: dict[str, list[float]] = defaultdict(list)
    used = 0
    for trade in trades:
        if str(trade.get("trade_mode") or "LIVE").upper() != mode:
            continue
        if trade.get("outcome") not in _CLOSED:
            continue
        pnl = _pnl(trade)
        if pnl is None:
            continue
        used += 1
        by_setup[_setup(trade)].append(pnl)
        by_rules["rules broken" if _broke_rules(trade) else "rules followed"].append(pnl)
    all_values = [v for vals in by_setup.values() for v in vals]
    return {
        "trades_used": used,
        "overall": summarize(all_values),
        "by_setup": {k: summarize(v) for k, v in sorted(by_setup.items())},
        "by_rules": {k: summarize(v) for k, v in sorted(by_rules.items())},
    }


def render(result: dict[str, Any]) -> str:
    def line(name: str, s: dict[str, Any]) -> str:
        if s["n"] < MIN_TRADES:
            return f"  {name:<16} n={s['n']:<4} {s['verdict']}"
        return (f"  {name:<16} n={s['n']:<4} avg {s['avg']:>8} win {s['win_rate']:.0%} "
                f"CI95 [{s['ci95'][0]}, {s['ci95'][1]}]  {s['verdict']}")
    out = [f"Trades used: {result['trades_used']}", "Overall", line("all", result["overall"]), "By setup"]
    out += [line(k, v) for k, v in result["by_setup"].items()]
    out.append("Rules followed vs broken")
    out += [line(k, v) for k, v in result["by_rules"].items()]
    out.append("This describes your past sample only. It is not a prediction.")
    return "\n".join(out)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("journal", help="path to the journal JSON file")
    parser.add_argument("--mode", default="LIVE", choices=["LIVE", "PAPER"])
    args = parser.parse_args(argv)
    with open(args.journal, encoding="utf-8") as handle:
        data = json.load(handle)
    trades = data.get("trades", data) if isinstance(data, dict) else data
    if not isinstance(trades, list):
        print("The file does not contain a list of trades.", file=sys.stderr)
        return 2
    print(render(analyse(trades, args.mode.upper())))
    return 0


if __name__ == "__main__":
    sys.exit(main())
