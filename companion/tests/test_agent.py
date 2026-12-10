from __future__ import annotations

from datetime import datetime
from zoneinfo import ZoneInfo

from companion.agent import SetupWatch


ET = ZoneInfo("America/New_York")


def _bar(minute, open_, high, low, close):
    return {"time": f"2026-12-10T{minute}:00-05:00", "open": open_, "high": high, "low": low, "close": close}


def test_setup_watch_emits_heads_up_not_entry_language_and_rate_limits():
    bars = [
        _bar("09:50", 100, 101, 99, 100),
        _bar("10:00", 100, 101, 98, 99),
        _bar("10:01", 99, 101, 98.5, 100.5),
    ]
    watch = SetupWatch()
    now = datetime(2026, 12, 10, 10, 1, tzinfo=ET)
    first = watch.detect(bars, now)
    assert len(first) == 1
    text = first[0]["text"].lower()
    assert "possible" in text and "enter" not in text and "buy" not in text and "sell" not in text
    assert watch.detect(bars, now.replace(minute=9)) == []
    assert watch.detect(bars, now.replace(minute=12))


def test_setup_watch_is_inactive_outside_window_and_weekends():
    bars = [_bar("10:00", 100, 101, 98, 99), _bar("10:01", 99, 101, 98.5, 100.5)]
    watch = SetupWatch()
    assert watch.detect(bars, datetime(2026, 12, 10, 10, 21, tzinfo=ET)) == []
    assert watch.detect(bars, datetime(2026, 12, 12, 10, 1, tzinfo=ET)) == []

