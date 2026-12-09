import random

from tools.judgment_test import CONFIDENT_TRADES, MIN_TRADES, analyse, render, summarize


def _trade(pnl, setup="IFVG", flags=None, mode="LIVE"):
    return {"realized_pnl": pnl, "outcome": "WIN" if pnl > 0 else "LOSS", "protocol": setup,
            "behavioral_flags": flags or [], "trade_mode": mode}


def test_small_samples_say_nothing_even_when_every_trade_wins():
    out = summarize([100.0] * (MIN_TRADES - 1))
    assert out["verdict"] == "too few to say anything" and "ci95" not in out


def test_middle_samples_are_never_called_an_edge():
    out = summarize([50.0] * (MIN_TRADES + 5))
    assert out["verdict"] == "not enough yet"


def test_large_clear_edge_and_large_noise_are_told_apart():
    rng = random.Random(1)
    edge = summarize([rng.gauss(40, 30) for _ in range(CONFIDENT_TRADES + 40)])
    noise = summarize([rng.gauss(0, 60) for _ in range(CONFIDENT_TRADES + 40)])
    assert edge["verdict"] == "edge shown so far"
    assert noise["verdict"] == "no edge shown"


def test_groups_by_setup_and_rules_and_skips_paper_and_open_trades():
    trades = [_trade(10, "IFVG"), _trade(-5, "OTE", ["FOMO"]), _trade(7, "IFVG", mode="PAPER"),
              {"realized_pnl": 3, "outcome": "OPEN", "protocol": "OTE"}, _trade(4, "")]
    out = analyse(trades)
    assert out["trades_used"] == 3
    assert set(out["by_setup"]) == {"IFVG", "OTE", "UNTAGGED"}
    assert out["by_rules"]["rules broken"]["n"] == 1
    assert "not a prediction" in render(out)


def test_result_is_repeatable():
    vals = [float(i % 7 - 3) for i in range(80)]
    assert summarize(vals) == summarize(vals)
