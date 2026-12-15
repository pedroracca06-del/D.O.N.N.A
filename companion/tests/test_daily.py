"""You vs NOVA (companion/daily.py, 2026-12-15): facts only, read-only."""
from datetime import date, datetime
from zoneinfo import ZoneInfo

from companion import daily

ET = ZoneInfo("America/New_York")
DAY = date(2026, 12, 15)


RAW = {"items": [
    {"text": "✗", "x": 10, "id": 1, "tip": "IFVG long  ·  1m  ·  called 21:50\nentry 1   stop 0   TP1 3\nstopped 23:59"},
    {"text": "✗", "x": 11, "id": 2, "tip": "OTE short  ·  1m  ·  called 23:40\nentry 5   stop 6   TP1 3\nstopped 00:20"},
    {"text": "✓", "x": 398, "id": 6431, "tip": "OTE short  ·  1m  ·  called 09:40\nentry 26483.25   stop 26514.50   TP1 26398.25\nTP1 hit 09:48"},
    {"text": "✗", "x": 405, "id": 6465, "tip": "IFVG long  ·  1m  ·  called 10:27\nentry 26302.25   stop 26220.50   TP1 26545.00\nstopped 10:47"},
    {"text": "IFVG long  ·  1m\nentry 26302.25   stop 26220.50   TP 26545.00", "tip": "", "x": 400, "id": 6440},
]}
TRADES = [
    {"entry_time": "10:26", "direction": "LONG", "size": 4, "ticker": "MNQ", "entry_price": 26312.25, "exit_price": 26283.5, "pnl": -234.0, "trade_mode": "EVAL"},
    {"entry_time": "10:31", "direction": "LONG", "size": 3, "ticker": "MNQ", "entry_price": 26288.75, "exit_price": 26254.5, "pnl": -208.5, "trade_mode": "EVAL"},
]


def test_calls_read_from_the_marks_of_today_only():
    calls = daily.calls_for_day(RAW, DAY, "16:20")
    # 21:50 is yesterday (before midnight); 23:40 was called yesterday, stopped after midnight: yesterday's call
    assert [(c["called"], c["name"], c["direction"], c["result"]) for c in calls] == [
        ("09:40", "OTE", "SHORT", "TP1"), ("10:27", "IFVG", "LONG", "stopped")]


def test_report_matches_your_trades_to_nova_calls():
    r = daily.report(DAY, daily.calls_for_day(RAW, DAY, "16:20"), TRADES)
    s = r["summary"]
    assert "NOVA called 2 setups" in s and "09:40 OTE short (1m) - ✓ reached TP1 at 09:48" in s
    assert "You: 2 trades, -$442.50" in s
    assert "NOVA's 10:27 IFVG long (1 min before NOVA called it)" in s
    assert "NOVA's 10:27 IFVG long (4 min after NOVA called it)" in s
    assert "NOVA calls you did not take: 09:40 OTE short (✓ reached TP1)" in s
    assert r["book"] == "EVAL" and r["pnl"] == -442.5 and r["title"] == "You vs NOVA"


def test_runs_once_after_the_close_on_weekdays(tmp_path):
    posted = []

    class Nova:
        def get_json(self, path):
            return {"trades": [dict(t, trade_date="2026-12-15") for t in TRADES]}

        def post_json(self, path, body):
            posted.append((path, body))
            return {"status": "ok"}

    class Log:
        def info(self, *a):
            pass

    clock = {"now": datetime(2026, 12, 15, 15, 0, tzinfo=ET)}
    d = daily.DailyReport(Nova(), Log(), tmp_path, reader=lambda: RAW, now=lambda: clock["now"])
    assert d.maybe_run() is None
    clock["now"] = datetime(2026, 12, 15, 16, 20, tzinfo=ET)
    assert d.maybe_run()["date"] == "2026-12-15" and posted[0][0] == "/journal/workspace/reflections"
    assert d.maybe_run() is None and len(posted) == 1


def test_companion_never_writes_to_tradingview():
    from companion import tv
    import pytest
    for cap in ("draw_shape", "alert_create", "replay_start", "pine_set_source", "pine_save"):
        with pytest.raises(tv.CompanionError):
            tv.TvRunner().run(cap)


def test_nothing_today_when_the_newest_mark_is_later_than_now():
    assert daily.calls_for_day(RAW, DAY, "09:00") == []
