"""ui/companion_api.py -- /companion/* routes for the TradingView companion (2026-12-10).

Three callers:
  * TradingView's alert webhook (2026-12-15), with ?key=...:  POST /companion/tv-alert (services/tv_alerts.py)
  * the PC agent (packet C2), with header X-Nova-Companion-Token:
      POST /companion/heartbeat, POST /companion/jobs/{id}/result
  * the dashboard (no token, same as the rest of the dashboard):
      GET /companion/status, POST /companion/request, GET /companion/jobs/{id}

Token handling is copied from POST /bot/status in ui/pocket_api.py: 503 when
NOVA_COMPANION_TOKEN is unset, 401 on mismatch, hmac.compare_digest. The token
is never logged, stored or returned. Nothing here talks to TradingView or
places, changes or cancels anything.
"""
from __future__ import annotations

import hmac
import json
import os
from typing import Any

from fastapi import APIRouter, Header, HTTPException, Request
from fastapi.responses import JSONResponse

from services import companion

router = APIRouter()


def _check_token(supplied: str | None) -> JSONResponse | None:
    expected = os.getenv('NOVA_COMPANION_TOKEN')
    if not expected:
        return JSONResponse({'error': 'companion not configured'}, status_code=503)
    if supplied is None or not hmac.compare_digest(supplied.encode('utf-8'), expected.encode('utf-8')):
        raise HTTPException(status_code=401, detail='unauthorized')
    return None


async def _json_body(request: Request, max_bytes: int) -> Any:
    content_length = request.headers.get('content-length')
    if content_length:
        try:
            if int(content_length) > max_bytes:
                raise HTTPException(status_code=413, detail='request body too large')
        except ValueError:
            raise HTTPException(status_code=400, detail='invalid content length')
    raw = await request.body()
    if len(raw) > max_bytes:
        raise HTTPException(status_code=413, detail='request body too large')
    try:
        return json.loads(raw)
    except (UnicodeDecodeError, json.JSONDecodeError, ValueError):
        raise HTTPException(status_code=400, detail='invalid JSON')


def _fail(exc: companion.CompanionError) -> HTTPException:
    return HTTPException(status_code=exc.status_code, detail=str(exc))


# ── PC agent (token) ──────────────────────────────────────────────────────

@router.post('/companion/heartbeat')
async def companion_heartbeat(request: Request, x_nova_companion_token: str | None = Header(default=None)):
    refused = _check_token(x_nova_companion_token)
    if refused is not None:
        return refused
    body = await _json_body(request, companion.MAX_HEARTBEAT_BYTES)
    try:
        clean = companion.validate_heartbeat(body)
    except companion.CompanionError as exc:
        raise _fail(exc)
    jobs = companion.STORE.heartbeat(clean)
    try:  # setup alerts for NOVA Pocket; never allowed to break the heartbeat
        from services import pocket_setup
        pocket_setup.on_heartbeat(clean.get('card'))
    except Exception:
        pass
    return {'status': 'ok', 'jobs': jobs}


@router.post('/companion/jobs/{job_id}/result')
async def companion_job_result(job_id: str, request: Request,
                               x_nova_companion_token: str | None = Header(default=None)):
    refused = _check_token(x_nova_companion_token)
    if refused is not None:
        return refused
    body = await _json_body(request, companion.MAX_RESULT_BYTES)
    try:
        job = companion.STORE.submit_result(job_id, body)
    except companion.CompanionError as exc:
        raise _fail(exc)
    return {'status': 'ok', 'id': job['id'], 'job_status': job['status']}


# ── TradingView alert webhook (key in the URL) ────────────────────────────

@router.post('/companion/tv-alert')
@router.post('/companion/tv-alert/{key}')
async def companion_tv_alert(request: Request, key: str | None = None):
    """TradingView sends the NOVA Companion alert text here; NOVA Pocket devices get it as a push.

    The key may be the last part of the path (2026-12-15: TradingView refused the ?key= link) or ?key=."""
    from services import tv_alerts
    if not tv_alerts.key_ok(key):
        raise HTTPException(status_code=401, detail='unauthorized')
    raw = await request.body()
    if len(raw) > tv_alerts.MAX_BYTES:
        raise HTTPException(status_code=413, detail='request body too large')
    return tv_alerts.receive(raw.decode('utf-8', errors='replace'))


@router.get('/companion/tv-alerts')
async def companion_tv_alerts():
    from services import tv_alerts
    return {'alerts': tv_alerts.list_alerts()}


@router.get('/companion/guard')
async def companion_guard():
    """Pedro's trade-rule notes (services/trade_guard.py), newest first, for the Today banner."""
    from services import trade_guard
    return {'notes': trade_guard.notes()}


# ── dashboard (no token) ──────────────────────────────────────────────────

@router.get('/companion/status')
async def companion_status():
    return companion.STORE.status()


@router.post('/companion/request')
async def companion_request(request: Request):
    body = await _json_body(request, companion.MAX_REQUEST_BYTES)
    if not isinstance(body, dict):
        raise HTTPException(status_code=400, detail='body must be a JSON object')
    try:
        job = companion.STORE.enqueue(body.get('kind'), body.get('args'))
    except companion.CompanionError as exc:
        raise _fail(exc)
    return {'status': 'queued', 'id': job['id']}


@router.get('/companion/jobs/{job_id}')
async def companion_job(job_id: str):
    job = companion.STORE.get_job(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail='job not found')
    return job
