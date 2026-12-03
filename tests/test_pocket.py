from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient

import main
from ui import pocket_api


def _client(monkeypatch, tmp_path):
    monkeypatch.setattr(pocket_api, "DATA_DIR", tmp_path)
    return TestClient(main.app)


def _valid_bot_payload():
    return {
        "as_of": "2026-12-03T12:00:00+00:00",
        "combine_number": 1,
        "combine_status": "IN_PROGRESS",
        "balance": 50_100.0,
        "floor": 48_000.0,
        "target": 53_000.0,
        "best_day": 250.0,
        "consistency_cap": 1_650.0,
        "session_pnl": 100.0,
        "trading_days": 2,
        "today_trades": 1,
        "replay_agreement": "19/19",
        "data_gaps": 0,
        "alignment_errors": 0,
        "parity_mismatches": 0,
        "data_mode": "DELAYED",
        "observed_delay_seconds": 388.5,
        "collector_alive": True,
        "gateway_ok": True,
        "next_roll": "2026-12-10",
        "results": [
            {
                "combine_number": 0,
                "status": "PASS",
                "completed_date": "2026-11-30",
                "balance": 53_100.0,
            }
        ],
    }


def test_pocket_and_service_worker_file_routes(monkeypatch, tmp_path):
    pocket_dir = tmp_path / "pocket"
    pocket_dir.mkdir()
    (pocket_dir / "index.html").write_text("pocket fixture", encoding="utf-8")
    (pocket_dir / "sw.js").write_text("self.fixture = true", encoding="utf-8")
    monkeypatch.setattr(pocket_api, "POCKET_DIR", pocket_dir)

    client = TestClient(main.app)
    pocket = client.get("/pocket")
    worker = client.get("/sw.js")

    assert pocket.status_code == 200
    assert pocket.text == "pocket fixture"
    assert pocket.headers["cache-control"] == "no-cache"
    assert worker.status_code == 200
    assert worker.headers["content-type"].startswith("application/javascript")
    assert worker.headers["service-worker-allowed"] == "/"
    assert worker.headers["cache-control"] == "no-cache"


def test_manifest_has_installable_pocket_contract():
    response = TestClient(main.app).get("/manifest.webmanifest")

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("application/manifest+json")
    assert response.json() == {
        "name": "NOVA Pocket",
        "short_name": "NOVA",
        "id": "/pocket",
        "start_url": "/pocket",
        "scope": "/",
        "display": "standalone",
        "orientation": "portrait",
        "background_color": "#070b11",
        "theme_color": "#070b11",
        "icons": [
            {"src": "/static/pocket/icon-192.png", "sizes": "192x192", "type": "image/png"},
            {"src": "/static/pocket/icon-512.png", "sizes": "512x512", "type": "image/png"},
            {
                "src": "/static/pocket/icon-maskable-512.png",
                "sizes": "512x512",
                "type": "image/png",
                "purpose": "maskable",
            },
        ],
    }


def test_bot_status_auth_configuration_and_round_trip(monkeypatch, tmp_path):
    client = _client(monkeypatch, tmp_path)
    payload = _valid_bot_payload()

    monkeypatch.delenv("NOVA_BOT_STATUS_TOKEN", raising=False)
    response = client.post("/bot/status", json=payload)
    assert response.status_code == 503
    assert response.json() == {"error": "bot status not configured"}

    monkeypatch.setenv("NOVA_BOT_STATUS_TOKEN", "fixture-token")
    assert client.post("/bot/status", json=payload).status_code == 401
    assert client.post(
        "/bot/status", json=payload, headers={"X-NOVA-Bot-Token": "wrong"}
    ).status_code == 401

    accepted = client.post(
        "/bot/status", json=payload, headers={"X-NOVA-Bot-Token": "fixture-token"}
    )
    assert accepted.status_code == 200
    assert accepted.json() == {"status": "ok"}

    stored = json.loads((tmp_path / "bot_status.json").read_text(encoding="utf-8"))
    assert stored["combine_number"] == 1
    assert "received_at" in stored
    assert "fixture-token" not in json.dumps(stored)

    fetched = client.get("/bot/status").json()
    assert fetched["status"] == "ok"
    assert fetched["bot"]["stale"] is False
    assert "fixture-token" not in json.dumps(fetched)


def test_bot_status_get_none_and_stale(monkeypatch, tmp_path):
    client = _client(monkeypatch, tmp_path)
    assert client.get("/bot/status").json() == {"status": "none"}

    now = datetime(2026, 12, 3, 15, 0, tzinfo=timezone.utc)
    (tmp_path / "bot_status.json").write_text(
        json.dumps({"received_at": (now - timedelta(minutes=21)).isoformat()}),
        encoding="utf-8",
    )
    monkeypatch.setattr(pocket_api, "_utc_now", lambda: now)

    assert client.get("/bot/status").json()["bot"]["stale"] is True


def test_bot_status_rejects_oversized_and_invalid_schemas(monkeypatch, tmp_path):
    client = _client(monkeypatch, tmp_path)
    monkeypatch.setenv("NOVA_BOT_STATUS_TOKEN", "fixture-token")
    headers = {"X-NOVA-Bot-Token": "fixture-token"}

    unknown = _valid_bot_payload() | {"token": "must-not-be-accepted"}
    assert client.post("/bot/status", json=unknown, headers=headers).status_code == 400

    wrong_type = _valid_bot_payload() | {"trading_days": True}
    assert client.post("/bot/status", json=wrong_type, headers=headers).status_code == 400

    invalid_date = _valid_bot_payload() | {"next_roll": "03/12/2026"}
    assert client.post("/bot/status", json=invalid_date, headers=headers).status_code == 400

    too_many_results = _valid_bot_payload() | {
        "results": _valid_bot_payload()["results"] * 51
    }
    assert client.post("/bot/status", json=too_many_results, headers=headers).status_code == 400

    oversized = json.dumps(_valid_bot_payload() | {"data_mode": "x" * 17_000})
    assert client.post(
        "/bot/status",
        content=oversized,
        headers={**headers, "Content-Type": "application/json"},
    ).status_code == 400


def test_eval_accounts_seed_default_config(monkeypatch, tmp_path):
    monkeypatch.setattr(pocket_api, "load_journal", lambda: [])
    response = _client(monkeypatch, tmp_path).get("/pocket/eval-accounts")

    assert response.status_code == 200
    account = response.json()["accounts"][0]
    assert account["name"] == "Lucid 25K Eval 1"
    assert account["balance"] == 25_000.0
    assert account["floor"] == 24_000.0
    assert json.loads((tmp_path / "eval_accounts.json").read_text(encoding="utf-8"))[0][
        "journal_account"
    ] == "LUCID 25K EVALUATION 1"


def test_lucid_fixture_matches_live_screen(monkeypatch, tmp_path):
    daily_pnl = [100, 50, 50, 50, 50, 50, 50, 50, 50, 84, -100, -55]
    trades = [
        {
            "account": "LUCID 25K EVALUATION 1",
            "trade_date": f"2026-11-{day:02d}",
            "trade_date_explicit": True,
            "realized_pnl": pnl,
        }
        for day, pnl in enumerate(daily_pnl, start=1)
    ]
    monkeypatch.setattr(pocket_api, "load_journal", lambda: trades)

    account = _client(monkeypatch, tmp_path).get("/pocket/eval-accounts").json()["accounts"][0]

    assert account["balance"] == 25_429.0
    assert account["pnl"] == 429.0
    assert account["trading_days"] == 12
    assert account["eod_high"] == 25_584.0
    assert account["floor"] == 24_584.0
    assert account["to_target"] == 966.0
    assert account["last_trade_date"] == "2026-11-12"
    assert len(account["days"]) == 12


def test_eval_accounts_post_replaces_config_and_rejects_bad_schema(monkeypatch, tmp_path):
    monkeypatch.setattr(pocket_api, "load_journal", lambda: [])
    client = _client(monkeypatch, tmp_path)
    account = {
        "name": "Manual Eval",
        "journal_account": "MANUAL",
        "start_balance": 50_000,
        "trailing_drawdown": 2_000,
        "target_balance": 53_000,
        "daily_loss_limit": 1_000,
        "active": True,
    }

    response = client.post("/pocket/eval-accounts", json={"accounts": [account]})
    assert response.status_code == 200
    assert response.json()["accounts"][0]["name"] == "Manual Eval"

    assert client.post(
        "/pocket/eval-accounts", json={"accounts": [account | {"extra": 1}]}
    ).status_code == 400
    assert client.post(
        "/pocket/eval-accounts", json={"accounts": [account] * 11}
    ).status_code == 400
    assert client.post(
        "/pocket/eval-accounts",
        content='{"accounts":[{"name":"x","start_balance":NaN}]}',
        headers={"Content-Type": "application/json"},
    ).status_code == 400
