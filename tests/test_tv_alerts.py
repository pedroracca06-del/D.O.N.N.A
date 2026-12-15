"""TradingView alert webhook -> NOVA Pocket push (2026-12-15). Notifications only."""
from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient

import main
from services import pocket_setup, tv_alerts

MSG = 'NOVA · IFVG long 1m 10:27 · entry 26302.25 · stop 26220.50 · TP1 26545.00 (3.0R) · MNQ1!'


@pytest.fixture
def data_dir(monkeypatch, tmp_path):
    monkeypatch.setattr(pocket_setup, "DATA_DIR", tmp_path)
    monkeypatch.setenv("NOVA_TV_ALERT_KEY", "k3y")
    return tmp_path


def test_parse_lines():
    got = tv_alerts.parse(MSG + "\n" + MSG.replace("IFVG long", "OTE short"))
    assert got[0]["title"] == "NOVA · IFVG long 1m 10:27"
    assert got[0]["body"].startswith("entry 26302.25  ·  stop 26220.50  ·  TP1 26545.00 (3.0R)")
    assert got[1]["title"] == "NOVA · OTE short 1m 10:27"
    assert tv_alerts.parse("hello") == [{"title": "NOVA", "body": "hello"}] and tv_alerts.parse("  ") == []


def test_key(monkeypatch):
    monkeypatch.delenv("NOVA_TV_ALERT_KEY", raising=False)
    assert not tv_alerts.key_ok(None) and not tv_alerts.key_ok("nope")
    monkeypatch.setenv("NOVA_TV_ALERT_KEY", "k3y")
    assert tv_alerts.key_ok("k3y") and not tv_alerts.key_ok("k3")


def test_webhook_pushes_once_and_keeps_a_list(monkeypatch, data_dir):
    sent = []
    monkeypatch.setattr(pocket_setup, "SENDER", lambda sub, payload: sent.append(json.loads(payload)) or 201)
    monkeypatch.setattr(pocket_setup, "BACKGROUND", False)
    pocket_setup.add_subscription({"endpoint": "https://web.push.apple.com/abc", "keys": {"p256dh": "BKx", "auth": "q1"}})
    client = TestClient(main.app)
    assert client.post("/companion/tv-alert?key=wrong", content=MSG).status_code == 401
    r = client.post("/companion/tv-alert?key=k3y", content=MSG.encode("utf-8"), headers={"Content-Type": "text/plain"})
    assert r.status_code == 200 and r.json()["sent"] is True
    assert sent and sent[0]["title"] == "NOVA · IFVG long 1m 10:27" and sent[0]["url"] == "/pocket"
    # TradingView retries / the same candle twice: one ping
    assert client.post("/companion/tv-alert?key=k3y", content=MSG.encode("utf-8")).json()["status"] == "repeat"
    assert len(sent) == 1
    alerts = client.get("/companion/tv-alerts").json()["alerts"]
    assert alerts[0]["items"][0]["title"] == "NOVA · IFVG long 1m 10:27"


def test_heartbeat_stays_quiet_while_tradingview_alerts_flow(data_dir):
    assert not tv_alerts.active()
    tv_alerts.receive(MSG, background=False)
    assert tv_alerts.active()
    assert not tv_alerts.active(datetime.now(timezone.utc) + timedelta(hours=25))
    assert pocket_setup.on_heartbeat({"rows": ["NOVA | 4H BEARISH ▼"]}) is False


def test_key_in_the_path_works_too(monkeypatch, data_dir):
    monkeypatch.setattr(pocket_setup, "BACKGROUND", False)
    client = TestClient(main.app)
    assert client.post("/companion/tv-alert/wrong", content=MSG.encode("utf-8")).status_code == 401
    assert client.post("/companion/tv-alert/k3y", content=MSG.encode("utf-8")).json()["status"] == "ok"


def test_old_webhook_address_takes_nova_alert_text(monkeypatch, data_dir):
    # TradingView kept Pedro's saved /webhook address on the NOVA alert: NOVA's text goes to Pocket from there too,
    # and never into the bot-signal path
    sent = []
    monkeypatch.setattr(pocket_setup, "SENDER", lambda sub, payload: sent.append(json.loads(payload)) or 201)
    monkeypatch.setattr(pocket_setup, "BACKGROUND", False)
    pocket_setup.add_subscription({"endpoint": "https://web.push.apple.com/abc", "keys": {"p256dh": "BKx", "auth": "q1"}})
    called = []
    monkeypatch.setattr(main, "process_signal", lambda payload: called.append(payload) or {"status": "ok", "data": {}})
    r = TestClient(main.app).post("/webhook", content=MSG.encode("utf-8"), headers={"Content-Type": "text/plain"})
    assert r.status_code == 200 and r.json()["status"] == "ok"
    assert sent and sent[0]["title"] == "NOVA · IFVG long 1m 10:27" and called == []
    # anything else that is not JSON is still refused, as before
    assert TestClient(main.app).post("/webhook", content=b"hello").status_code == 400
