"""NOVA Pocket "Today's setup" + setup alerts (2026-12-12). Display and notifications only."""
from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient

import main
from services import companion, pocket_setup

ROWS_DONE = [
    "NOVA | 4H BEARISH ▼",
    "flips above 27071.50   ·   setups read on 5m",
    "IFVG long  ·  10:25  ·  hit TP2 · done  ·  against 4H",
    "entry 26189.50   stop 26143.75   TP1 26400.25   4.6R",
    "your odds 49% win  ·  +1.74R per trade  (rough, 3 trades)",
    "YOUR STATS · as of 12-12",
    "Setup | n | Win | Avg",
    "All trades | 33 | 52% | +$191",
    "NOVA record on this chart: 96 ✓   205 ✗   1 no result  ·  32% win  ·  -0.03R avg",
]
ROWS_LIVE = list(ROWS_DONE)
ROWS_LIVE[2] = "10 AM reversal short SMT  ·  10:05  ·  LIVE"
ROWS_LIVE[4] = "⚠ PDH just broke against this trade  ·  your odds 40% win"
LABELS = [{"text": "TP2  26500.00  ·  6.0R", "price": 26500.0}, {"text": "TP3  26600.00", "price": 26600.0},
          {"text": "entry  26189.50", "price": 26189.5}]


@pytest.fixture
def data_dir(monkeypatch, tmp_path):
    monkeypatch.setattr(pocket_setup, "DATA_DIR", tmp_path)
    return tmp_path


def test_parse_finished_setup():
    p = pocket_setup.parse_card(ROWS_DONE)
    assert p["bias"] == "BEARISH" and p["flip"] == "flips above 27071.50"
    s = p["setup"]
    assert (s["name"], s["direction"], s["time"], s["state"]) == ("IFVG", "long", "10:25", "done")
    assert s["status"] == "hit TP2 · done"
    assert (s["entry"], s["stop"], s["tp1"], s["rr"]) == (26189.5, 26143.75, 26400.25, 4.6)
    assert s["tp2"] is None and s["against_4h"] is True
    assert p["warnings"] == ["Against the 4H bias"]
    assert p["record"].startswith("96 ✓")


def test_parse_live_setup_with_labels_and_warning():
    p = pocket_setup.parse_card(ROWS_LIVE, LABELS)
    s = p["setup"]
    assert (s["name"], s["direction"], s["smt"], s["state"]) == ("10 AM reversal", "short", True, "live")
    assert (s["tp2"], s["tp3"]) == (26500.0, 26600.0)
    assert p["warnings"] == ["PDH just broke against this trade"]
    assert p["odds"] == "your odds 40% win"
    note = pocket_setup.notification_for(p)
    assert note["title"] == "NOVA · 10 AM reversal short at 10:05"
    assert "entry 26,189.50" in note["body"] and "PDH just broke" in note["body"]


def test_parse_no_setup_and_empty():
    rows = ROWS_DONE[:2] + ["no setup yet today"]
    p = pocket_setup.parse_card(rows)
    assert p["found"] and p["setup"] is None and p["bias"] == "BEARISH"
    assert pocket_setup.parse_card([])["found"] is False
    assert pocket_setup.setup_key(p) is None


def test_notify_once_per_live_setup(data_dir):
    live = pocket_setup.parse_card(ROWS_LIVE)
    now = datetime(2026, 12, 14, 15, 5, tzinfo=timezone.utc)
    assert pocket_setup.should_notify(live, now) is True
    assert pocket_setup.should_notify(live, now + timedelta(minutes=1)) is False
    assert pocket_setup.should_notify(pocket_setup.parse_card(ROWS_DONE), now) is False
    assert pocket_setup.should_notify(live, now + timedelta(hours=21)) is True


def test_ote_rows_are_their_own_setup(data_dir):
    rows = ROWS_DONE[:5] + ["OTE short  ·  04:00  ·  LIVE  ·  with 4H  ·  IFVG BE",
                            "entry 25691.25   stop 25670.50   TP1 25796.25   5.1R"] + ROWS_DONE[5:] + [
        "OTE record: 3 ✓   1 ✗  ·  75% win  ·  +1.2R avg"]
    p = pocket_setup.parse_card(rows)
    o = p["ote"]
    assert (o["name"], o["direction"], o["state"], o["with_4h"], o["ifvg_be"]) == ("OTE", "short", "live", True, True)
    assert (o["entry"], o["stop"], o["tp1"], o["rr"]) == (25691.25, 25670.5, 25796.25, 5.1)
    assert p["setup"]["name"] == "IFVG" and p["ote_record"].startswith("3 ✓")
    # the OTE pings on its own, once
    now = datetime(2026, 12, 14, 9, 0, tzinfo=timezone.utc)
    assert pocket_setup.should_notify(p, now, kind="ote") is True
    assert pocket_setup.should_notify(p, now, kind="ote") is False
    assert pocket_setup.notification_for(p, "ote")["tag"] == "nova-ote"
    none = ROWS_DONE[:5] + ["OTE · none on this timeframe today"] + ROWS_DONE[5:]
    assert pocket_setup.parse_card(none)["ote"] is None


def test_endpoint_allowlist():
    assert pocket_setup.valid_endpoint("https://fcm.googleapis.com/fcm/send/abc")
    assert pocket_setup.valid_endpoint("https://web.push.apple.com/QW1")
    assert not pocket_setup.valid_endpoint("https://evil.example.com/push")
    assert not pocket_setup.valid_endpoint("http://fcm.googleapis.com/x")
    assert not pocket_setup.valid_endpoint("https://user@fcm.googleapis.com/x")
    assert not pocket_setup.valid_endpoint("https://fcm.googleapis.com:8443/x")
    with pytest.raises(ValueError):
        pocket_setup.clean_subscription({"endpoint": "https://fcm.googleapis.com/x", "keys": {"p256dh": "a b", "auth": "x"}})


def test_heartbeat_sends_alert_to_subscribed_devices(monkeypatch, data_dir, tmp_path):
    monkeypatch.setenv("NOVA_COMPANION_TOKEN", "t0k")
    monkeypatch.setattr(companion, "STORE", companion.CompanionStore(data_dir=tmp_path))
    sent = []
    monkeypatch.setattr(pocket_setup, "SENDER", lambda sub, payload: sent.append((sub["endpoint"], json.loads(payload))) or 201)
    monkeypatch.setattr(pocket_setup, "BACKGROUND", False)
    pocket_setup.add_subscription({"endpoint": "https://fcm.googleapis.com/fcm/send/abc", "keys": {"p256dh": "BKx", "auth": "q1"}})
    client = TestClient(main.app)
    hb = {"as_of": datetime.now(timezone.utc).isoformat(), "tv_ok": True, "symbol": "CME_MINI:MNQ1!", "timeframe": "1",
          "card": {"rows": ROWS_LIVE, "labels": LABELS}}
    assert client.post("/companion/heartbeat", json=hb, headers={"X-Nova-Companion-Token": "t0k"}).status_code == 200
    assert len(sent) == 1 and sent[0][1]["title"].startswith("NOVA · 10 AM reversal short")
    # the same setup on the next heartbeat does not ping again
    client.post("/companion/heartbeat", json=hb, headers={"X-Nova-Companion-Token": "t0k"})
    assert len(sent) == 1

    got = client.get("/pocket/setup").json()
    assert got["online"] is True and got["setup"]["tp3"] == 26600.0 and got["key"] == "10 AM reversal|short|10:05"
    assert got["alert_devices"] == 1


def test_bad_card_never_costs_the_heartbeat(monkeypatch, tmp_path):
    monkeypatch.setenv("NOVA_COMPANION_TOKEN", "t0k")
    monkeypatch.setattr(companion, "STORE", companion.CompanionStore(data_dir=tmp_path))
    hb = {"as_of": datetime.now(timezone.utc).isoformat(), "tv_ok": True, "card": {"rows": "nope"}}
    r = TestClient(main.app).post("/companion/heartbeat", json=hb, headers={"X-Nova-Companion-Token": "t0k"})
    assert r.status_code == 200
    assert companion.STORE.card()["card"] is None


def test_push_routes_validate(monkeypatch, data_dir):
    monkeypatch.setattr(pocket_setup, "push_available", lambda: True)
    client = TestClient(main.app)
    bad = client.post("/pocket/push/subscribe", json={"endpoint": "https://evil.example.com/x", "keys": {"p256dh": "a", "auth": "b"}})
    assert bad.status_code == 400
    ok = client.post("/pocket/push/subscribe", json={"endpoint": "https://web.push.apple.com/abc", "keys": {"p256dh": "BKx", "auth": "q1"}})
    assert ok.status_code == 200 and ok.json()["devices"] == 1
    assert client.post("/pocket/push/unsubscribe", json={"endpoint": "https://web.push.apple.com/abc"}).json()["devices"] == 0


def test_agent_reads_card_read_only():
    from companion.agent import _card_labels, _nova_card
    tables = {"studies": [{"name": "HTF PO3", "tables": [{"rows": ["x"]}]}, {"name": "NOVA Companion", "tables": [{"rows": ROWS_LIVE}]}]}
    assert _nova_card(tables)["rows"][2].endswith("LIVE")
    labels = {"studies": [{"name": "NOVA Companion", "labels": LABELS + [{"text": "1H high swept", "price": 1.0}]}]}
    assert [l["text"][:3] for l in _card_labels(labels)] == ["TP2", "TP3", "ent"]
