from __future__ import annotations

import hmac
import json
import math
import os
import re
import tempfile
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Header, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse

from core.config import DATA_DIR
from core.state import load_journal, with_journal_trading_dates


router = APIRouter()
POCKET_DIR = Path(__file__).resolve().parent / "static" / "pocket"
BOT_STATUS_FILE = "bot_status.json"
EVAL_ACCOUNTS_FILE = "eval_accounts.json"
MAX_BODY_BYTES = 16 * 1024

_BOT_KEYS = {
    "as_of",
    "combine_number",
    "combine_status",
    "balance",
    "floor",
    "target",
    "best_day",
    "consistency_cap",
    "session_pnl",
    "trading_days",
    "today_trades",
    "replay_agreement",
    "data_gaps",
    "alignment_errors",
    "parity_mismatches",
    "data_mode",
    "observed_delay_seconds",
    "collector_alive",
    "gateway_ok",
    "next_roll",
    "results",
}
_EVAL_KEYS = {
    "name",
    "journal_account",
    "start_balance",
    "trailing_drawdown",
    "target_balance",
    "daily_loss_limit",
    "active",
}
_DEFAULT_EVAL_ACCOUNTS = [
    {
        "name": "Lucid 25K Eval 1",
        "journal_account": "LUCID 25K EVALUATION 1",
        "start_balance": 25_000,
        "trailing_drawdown": 1_000,
        "target_balance": 26_395,
        "daily_loss_limit": 600,
        "active": True,
    }
]


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _atomic_json_write(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temp_name = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            json.dump(value, stream, indent=2, allow_nan=False)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temp_name, path)
    except BaseException:
        try:
            os.unlink(temp_name)
        except FileNotFoundError:
            pass
        raise


async def _json_body(request: Request, *, max_bytes: int = MAX_BODY_BYTES) -> Any:
    content_length = request.headers.get("content-length")
    if content_length:
        try:
            if int(content_length) > max_bytes:
                raise HTTPException(status_code=400, detail="request body too large")
        except ValueError:
            raise HTTPException(status_code=400, detail="invalid content length")
    raw = await request.body()
    if len(raw) > max_bytes:
        raise HTTPException(status_code=400, detail="request body too large")
    try:
        return json.loads(raw)
    except (UnicodeDecodeError, json.JSONDecodeError, ValueError):
        raise HTTPException(status_code=400, detail="invalid JSON")


def _require_exact_keys(value: dict[str, Any], keys: set[str], label: str) -> None:
    if set(value) != keys:
        missing = sorted(keys - set(value))
        extra = sorted(set(value) - keys)
        raise HTTPException(
            status_code=400,
            detail=f"invalid {label} fields; missing={missing}, extra={extra}",
        )


def _number(value: Any, label: str, *, minimum: float = -1e12, maximum: float = 1e12) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise HTTPException(status_code=400, detail=f"{label} must be a number")
    result = float(value)
    if not math.isfinite(result) or not minimum <= result <= maximum:
        raise HTTPException(status_code=400, detail=f"{label} is out of range")
    return result


def _integer(value: Any, label: str, *, maximum: int = 1_000_000_000) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or not 0 <= value <= maximum:
        raise HTTPException(status_code=400, detail=f"{label} must be a bounded integer")
    return value


def _string(value: Any, label: str, *, maximum: int, allow_empty: bool = False) -> str:
    if not isinstance(value, str) or len(value) > maximum or (not allow_empty and not value):
        raise HTTPException(status_code=400, detail=f"{label} must be a bounded string")
    return value


def _iso_datetime(value: Any, label: str) -> str:
    text = _string(value, label, maximum=64)
    try:
        datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        raise HTTPException(status_code=400, detail=f"{label} must be an ISO datetime")
    return text


def _iso_date_or_empty(value: Any, label: str) -> str:
    text = _string(value, label, maximum=10, allow_empty=True)
    if text:
        try:
            date.fromisoformat(text)
        except ValueError:
            raise HTTPException(status_code=400, detail=f"{label} must be YYYY-MM-DD or empty")
    return text


def _validated_bot_payload(value: Any) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise HTTPException(status_code=400, detail="body must be a JSON object")
    _require_exact_keys(value, _BOT_KEYS, "bot status")

    if value["combine_status"] not in {"IN_PROGRESS", "PASS", "FAIL_MLL"}:
        raise HTTPException(status_code=400, detail="invalid combine_status")
    if not isinstance(value["collector_alive"], bool) or not isinstance(value["gateway_ok"], bool):
        raise HTTPException(status_code=400, detail="health flags must be booleans")
    if not isinstance(value["replay_agreement"], str) or not re.fullmatch(
        r"\d{1,9}/\d{1,9}", value["replay_agreement"]
    ):
        raise HTTPException(status_code=400, detail="invalid replay_agreement")

    results = value["results"]
    if not isinstance(results, list) or len(results) > 50:
        raise HTTPException(status_code=400, detail="results must be a list of at most 50 items")
    clean_results = []
    result_keys = {"combine_number", "status", "completed_date", "balance"}
    for index, result in enumerate(results):
        if not isinstance(result, dict):
            raise HTTPException(status_code=400, detail=f"results[{index}] must be an object")
        _require_exact_keys(result, result_keys, f"results[{index}]")
        clean_results.append(
            {
                "combine_number": _integer(result["combine_number"], f"results[{index}].combine_number"),
                "status": _string(result["status"], f"results[{index}].status", maximum=32),
                "completed_date": _string(
                    result["completed_date"], f"results[{index}].completed_date", maximum=32, allow_empty=True
                ),
                "balance": _number(result["balance"], f"results[{index}].balance"),
            }
        )

    clean = {
        "as_of": _iso_datetime(value["as_of"], "as_of"),
        "combine_number": _integer(value["combine_number"], "combine_number"),
        "combine_status": value["combine_status"],
        "balance": _number(value["balance"], "balance"),
        "floor": _number(value["floor"], "floor"),
        "target": _number(value["target"], "target"),
        "best_day": _number(value["best_day"], "best_day"),
        "consistency_cap": _number(value["consistency_cap"], "consistency_cap"),
        "session_pnl": _number(value["session_pnl"], "session_pnl"),
        "trading_days": _integer(value["trading_days"], "trading_days"),
        "today_trades": _integer(value["today_trades"], "today_trades"),
        "replay_agreement": value["replay_agreement"],
        "data_gaps": _integer(value["data_gaps"], "data_gaps"),
        "alignment_errors": _integer(value["alignment_errors"], "alignment_errors"),
        "parity_mismatches": _integer(value["parity_mismatches"], "parity_mismatches"),
        "data_mode": _string(value["data_mode"], "data_mode", maximum=16),
        "observed_delay_seconds": _number(
            value["observed_delay_seconds"], "observed_delay_seconds", minimum=0, maximum=31_536_000
        ),
        "collector_alive": value["collector_alive"],
        "gateway_ok": value["gateway_ok"],
        "next_roll": _iso_date_or_empty(value["next_roll"], "next_roll"),
        "results": clean_results,
    }
    return clean


@router.get("/pocket")
async def pocket_app():
    return FileResponse(POCKET_DIR / "index.html", headers={"Cache-Control": "no-cache"})


@router.get("/manifest.webmanifest")
async def pocket_manifest():
    return JSONResponse(
        {
            "name": "NOVA Pocket",
            "short_name": "NOVA",
            "id": "/pocket",
            "start_url": "/pocket",
            "scope": "/",
            "display": "standalone",
            "orientation": "any",
            "background_color": "#000000",
            "theme_color": "#000000",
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
        },
        media_type="application/manifest+json",
    )


@router.get("/sw.js")
async def pocket_service_worker():
    return FileResponse(
        POCKET_DIR / "sw.js",
        media_type="application/javascript",
        headers={"Service-Worker-Allowed": "/", "Cache-Control": "no-cache"},
    )


@router.post("/bot/status")
async def receive_bot_status(request: Request, x_nova_bot_token: str | None = Header(default=None)):
    expected = os.getenv("NOVA_BOT_STATUS_TOKEN")
    if not expected:
        return JSONResponse({"error": "bot status not configured"}, status_code=503)
    if x_nova_bot_token is None or not hmac.compare_digest(x_nova_bot_token, expected):
        raise HTTPException(status_code=401, detail="unauthorized")

    payload = _validated_bot_payload(await _json_body(request))
    payload["received_at"] = _utc_now().isoformat()
    _atomic_json_write(DATA_DIR / BOT_STATUS_FILE, payload)
    return {"status": "ok"}


@router.get("/bot/status")
async def bot_status():
    path = DATA_DIR / BOT_STATUS_FILE
    if not path.exists():
        return {"status": "none"}
    try:
        stored = json.loads(path.read_text(encoding="utf-8"))
        received_at = datetime.fromisoformat(str(stored["received_at"]).replace("Z", "+00:00"))
        if received_at.tzinfo is None:
            received_at = received_at.replace(tzinfo=timezone.utc)
    except (OSError, ValueError, TypeError, KeyError, json.JSONDecodeError):
        return {"status": "none"}
    bot = dict(stored)
    bot["stale"] = (_utc_now() - received_at.astimezone(timezone.utc)).total_seconds() > 20 * 60
    return {"status": "ok", "bot": bot}


def _validated_eval_account(value: Any, index: int) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise HTTPException(status_code=400, detail=f"accounts[{index}] must be an object")
    _require_exact_keys(value, _EVAL_KEYS, f"accounts[{index}]")
    if not isinstance(value["active"], bool):
        raise HTTPException(status_code=400, detail=f"accounts[{index}].active must be a boolean")
    return {
        "name": _string(value["name"], f"accounts[{index}].name", maximum=120),
        "journal_account": _string(
            value["journal_account"], f"accounts[{index}].journal_account", maximum=120
        ),
        "start_balance": _number(
            value["start_balance"], f"accounts[{index}].start_balance", minimum=0, maximum=1e9
        ),
        "trailing_drawdown": _number(
            value["trailing_drawdown"], f"accounts[{index}].trailing_drawdown", minimum=0, maximum=1e9
        ),
        "target_balance": _number(
            value["target_balance"], f"accounts[{index}].target_balance", minimum=0, maximum=1e9
        ),
        "daily_loss_limit": _number(
            value["daily_loss_limit"], f"accounts[{index}].daily_loss_limit", minimum=0, maximum=1e9
        ),
        "active": value["active"],
    }


def _load_eval_accounts() -> list[dict[str, Any]]:
    path = DATA_DIR / EVAL_ACCOUNTS_FILE
    if not path.exists():
        seeded = [dict(account) for account in _DEFAULT_EVAL_ACCOUNTS]
        _atomic_json_write(path, seeded)
        return seeded
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise HTTPException(status_code=500, detail="eval account config is unreadable") from exc
    if not isinstance(value, list) or len(value) > 10:
        raise HTTPException(status_code=500, detail="eval account config is invalid")
    try:
        return [_validated_eval_account(account, index) for index, account in enumerate(value)]
    except HTTPException as exc:
        raise HTTPException(status_code=500, detail="eval account config is invalid") from exc


def _eval_payload(accounts: list[dict[str, Any]]) -> dict[str, Any]:
    trades = with_journal_trading_dates(load_journal())
    output = []
    for account in accounts:
        daily: dict[str, float] = {}
        for trade in trades:
            if trade.get("account") != account["journal_account"] or trade.get("realized_pnl") is None:
                continue
            trade_date = str(trade.get("trade_date") or "")
            try:
                date.fromisoformat(trade_date)
                pnl = float(trade["realized_pnl"])
            except (TypeError, ValueError):
                continue
            if math.isfinite(pnl):
                daily[trade_date] = daily.get(trade_date, 0.0) + pnl

        running = float(account["start_balance"])
        eod_high = running
        days = []
        for trade_date in sorted(daily):
            pnl = daily[trade_date]
            running += pnl
            eod_high = max(eod_high, running)
            days.append({"date": trade_date, "pnl": round(pnl, 2)})

        start = float(account["start_balance"])
        drawdown = float(account["trailing_drawdown"])
        floor = min(start, max(start - drawdown, eod_high - drawdown))
        computed = {
            **account,
            "balance": round(running, 2),
            "pnl": round(running - start, 2),
            "trading_days": len(days),
            "eod_high": round(eod_high, 2),
            "floor": round(floor, 2),
            "cushion": round(running - floor, 2),
            "to_target": round(max(0.0, float(account["target_balance"]) - running), 2),
            "last_trade_date": days[-1]["date"] if days else "",
            "days": days,
        }
        output.append(computed)
    return {"accounts": output}


@router.get("/pocket/eval-accounts")
async def get_eval_accounts():
    return _eval_payload(_load_eval_accounts())


@router.post("/pocket/eval-accounts")
async def replace_eval_accounts(request: Request):
    body = await _json_body(request)
    if isinstance(body, dict) and set(body) == {"accounts"}:
        raw_accounts = body["accounts"]
    elif isinstance(body, list):
        raw_accounts = body
    else:
        raise HTTPException(status_code=400, detail="body must be an accounts list or object")
    if not isinstance(raw_accounts, list) or len(raw_accounts) > 10:
        raise HTTPException(status_code=400, detail="accounts must be a list of at most 10 items")
    accounts = [_validated_eval_account(account, index) for index, account in enumerate(raw_accounts)]
    _atomic_json_write(DATA_DIR / EVAL_ACCOUNTS_FILE, accounts)
    return _eval_payload(accounts)


# ── Today's setup + setup alerts (2026-12-12) ─────────────────────────────
# Read-only: the setup comes from the NOVA Companion card that the PC companion reads off
# the TradingView chart. Alerts are Web Push notifications to devices that opted in.

_last_test_push = 0.0


@router.get("/pocket/setup")
async def pocket_setup_today():
    from services import companion, pocket_setup

    snap = companion.STORE.card()
    card = snap.pop("card") or {}
    parsed = pocket_setup.parse_card(card.get("rows"), card.get("labels"))
    return {
        "status": "ok",
        **snap,
        **parsed,
        "key": pocket_setup.setup_key(parsed),
        "ote_key": pocket_setup.setup_key(parsed, "ote"),
        "alerts_available": pocket_setup.push_available(),
        "alert_devices": len(pocket_setup.subscriptions()),
    }


@router.get("/pocket/push/key")
async def pocket_push_key():
    from services import pocket_setup

    if not pocket_setup.push_available():
        return JSONResponse({"error": "setup alerts are not installed on the server"}, status_code=503)
    return {"public_key": pocket_setup.public_key()}


@router.post("/pocket/push/subscribe")
async def pocket_push_subscribe(request: Request):
    from services import pocket_setup

    if not pocket_setup.push_available():
        return JSONResponse({"error": "setup alerts are not installed on the server"}, status_code=503)
    try:
        sub = pocket_setup.clean_subscription(await _json_body(request, max_bytes=4096))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    return {"status": "ok", "devices": pocket_setup.add_subscription(sub)}


@router.post("/pocket/push/unsubscribe")
async def pocket_push_unsubscribe(request: Request):
    from services import pocket_setup

    body = await _json_body(request, max_bytes=4096)
    endpoint = body.get("endpoint") if isinstance(body, dict) else None
    if not pocket_setup.valid_endpoint(endpoint):
        raise HTTPException(status_code=400, detail="unknown endpoint")
    return {"status": "ok", "devices": pocket_setup.remove_subscription(endpoint)}


@router.post("/pocket/push/test")
async def pocket_push_test():
    import asyncio
    import time

    from services import pocket_setup

    global _last_test_push
    if not pocket_setup.push_available():
        return JSONResponse({"error": "setup alerts are not installed on the server"}, status_code=503)
    if time.monotonic() - _last_test_push < 20:
        raise HTTPException(status_code=429, detail="wait a few seconds between test alerts")
    _last_test_push = time.monotonic()
    result = await asyncio.to_thread(pocket_setup.send_to_all, {
        "title": "NOVA · setup alerts are on",
        "body": "You'll get a ping here when NOVA Companion calls a new setup.",
        "tag": "nova-test", "url": "/pocket",
    })
    return {"status": "ok", **result}
