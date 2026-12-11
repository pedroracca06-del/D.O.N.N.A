from __future__ import annotations

import base64
from pathlib import Path

from companion.jobs import JobHandlers


class FakeTv:
    def __init__(self, replies=None):
        self.replies = replies or {}
        self.calls = []

    def run(self, capability, *args, **kwargs):
        self.calls.append((capability, args, kwargs))
        reply = self.replies.get(capability, {"success": True})
        return reply() if callable(reply) else reply


class FakeNova:
    def __init__(self, journal=None, pine="//@version=6\nindicator('NOVA Companion')\n"):
        self.journal = journal or {"trades": []}
        self.pine = pine
        self.posts = []

    def get_json(self, path):
        assert path == "/journal/data"
        return self.journal

    def get_text(self, path):
        assert path == "/companion/indicator.pine"
        return self.pine

    def post_json(self, path, body):
        self.posts.append((path, body))
        return {"status": "ok", "url": "/journal/screenshot?file=fake.png"}


STATE = Path("companion/state")


def test_unknown_job_is_refused_without_tv_call():
    tv = FakeTv()
    result = JobHandlers(tv, FakeNova(), state_dir=STATE).handle("replay_trade", {})
    assert result == {"ok": False, "error": "unknown job kind"}
    assert tv.calls == []


def test_screenshot_uploads_base64_to_existing_route():
    png = Path("ui/static/pocket/icon-192.png")
    tv = FakeTv({"capture_screenshot": {"success": True, "file_path": str(png)}})
    nova = FakeNova()
    result = JobHandlers(tv, nova, state_dir=STATE).handle("screenshot", {"trade_index": 3})
    assert result["ok"] is True
    path, body = nova.posts[0]
    assert path == "/journal/screenshot/upload"
    assert body["index"] == 3 and body["mime_type"] == "image/png"
    assert base64.b64decode(body["data_base64"]).startswith(b"\x89PNG")


def test_clear_marks_removes_only_ids_created_by_agent(monkeypatch):
    tv = FakeTv({"draw_shape": {"success": True, "entity_id": "nova-1"}})
    handlers = JobHandlers(tv, FakeNova(), state_dir=STATE, now=lambda: 1_700_000_000)
    saved = []
    monkeypatch.setattr(handlers, "_load_mark_ids", lambda: list(saved))
    monkeypatch.setattr(handlers, "_save_mark_ids", lambda ids: saved.__setitem__(slice(None), ids))
    assert handlers.handle("mark_done", {"text": "reviewed"})["ok"] is True
    tv.replies["draw_list"] = {"success": True, "shapes": [
        {"id": "nova-1", "name": "Text"}, {"id": "pedro-1", "name": "Horizontal Line"},
    ]}
    assert handlers.handle("clear_marks", {}) == {"ok": True, "result": {"removed": ["nova-1"]}}
    remove_calls = [call for call in tv.calls if call[0] == "draw_remove"]
    assert [call[1] for call in remove_calls] == [("nova-1",)]


def test_set_alerts_names_nova_alerts_and_skips_duplicates():
    tv = FakeTv({"alert_list": {"success": True, "alerts": [
        {"alert_id": "1", "message": "NOVA PDH"}, {"alert_id": "2", "message": "Pedro alert"},
    ]}})
    result = JobHandlers(tv, FakeNova(), state_dir=STATE).handle("set_alerts", {"levels": [
        {"price": 22000, "label": "PDH"}, {"price": 21800, "label": "PDL"},
    ]})
    assert result["ok"] is True
    creates = [c for c in tv.calls if c[0] == "alert_create"]
    assert len(creates) == 1
    assert creates[0][1][-1] == "NOVA PDL"


def test_level_map_calculates_session_levels_and_uses_price_bearing_drawings():
    bars = [
        {"time": "2026-12-09T20:00:00-05:00", "high": 100, "low": 90},
        {"time": "2026-12-10T08:00:00-05:00", "high": 105, "low": 89},
        {"time": "2026-12-10T09:30:00-05:00", "high": 110, "low": 95},
        {"time": "2026-12-10T10:00:00-05:00", "high": 115, "low": 94},
    ]
    tv = FakeTv({
        "data_ohlcv": {"success": True, "bars": bars},
        "draw_list": {"success": True, "shapes": [
            {"id": "p1", "name": "Horizontal Line", "price": 112.5, "text": "Pedro level"},
        ]},
    })
    result = JobHandlers(tv, FakeNova(), state_dir=STATE).handle("level_map", {})
    levels = {item["label"]: item["price"] for item in result["result"]}
    assert levels == {"PDH": 100.0, "PDL": 90.0, "Session high": 115.0,
                      "Session low": 94.0, "Overnight high": 105.0,
                      "Overnight low": 89.0, "Pedro level": 112.5}


def test_fill_details_returns_bar_closes_and_never_posts_journal_update():
    journal = {"trades": [{"trade_date": "2026-12-10", "entry_time": "10:01", "exit_time": "10:03"}]}
    bars = [
        {"time": "2026-12-10T10:01:00-05:00", "close": 101.25},
        {"time": "2026-12-10T10:03:00-05:00", "close": 103.5},
    ]
    nova = FakeNova(journal=journal)
    result = JobHandlers(FakeTv({"data_ohlcv": {"bars": bars}}), nova, state_dir=STATE).handle(
        "fill_details", {"trade_index": 0})
    assert result == {"ok": True, "result": {"trade_index": 0, "entry_price": 101.25, "exit_price": 103.5}}
    assert nova.posts == []


def test_pine_stats_only_sets_nova_companion_source():
    tv = FakeTv({
        "pine_list": {"success": True, "scripts": []},
        "pine_compile": {"success": True, "errors": [], "warnings": []},
    })
    result = JobHandlers(tv, FakeNova(), state_dir=STATE).handle("pine_stats", {})
    assert result["ok"] is True
    caps = [c[0] for c in tv.calls]
    assert caps == ["pine_list", "pine_new", "pine_set_source", "pine_compile", "pine_save"]
    set_call = tv.calls[2]
    assert "NOVA Companion" in set_call[2]["input_text"]


def test_token_never_appears_in_handler_error():
    token = "never-leak-this-token"

    class FailingTv(FakeTv):
        def run(self, capability, *args, **kwargs):
            raise RuntimeError(token)

    result = JobHandlers(FailingTv(), FakeNova(), state_dir=STATE, secrets=(token,)).handle("level_map", {})
    assert result["ok"] is False and token not in result["error"]
