from __future__ import annotations

import asyncio
import inspect
import json
import os
from datetime import datetime
from pathlib import Path

import requests

from fastapi import FastAPI, Request, HTTPException, Response
from fastapi.responses import HTMLResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles

from core.config import (
    ANTHROPIC_API_KEY, ANTHROPIC_MODEL, ANTHROPIC_ASSISTANT_MODEL,
    TELEGRAM_BOT_TOKEN, TELEGRAM_ALERT_MODE, FOREX_FACTORY_NOTES_URL,
    FINNHUB_API_KEY, FMP_API_KEY, ALPHA_VANTAGE_API_KEY,
    RISK_STATE_FILE, ALERTS_FILE, ASSISTANT_FILE, SETTINGS_FILE, MACRO_EVENTS_FILE,
    NY_TZ,
    CACHE, now_ny, utc_now_iso, session_label, safe_float,
    send_telegram_message,
    NOVA_TRADING_SUBSYSTEM_ENABLED,
)
from core.state import (
    ensure_files,
    load_risk_state, save_risk_state,
    load_alert_history, save_alert_history,
    load_assistant_state, save_assistant_state,
    load_settings,
    load_macro_events,
    load_journal, save_journal, compute_journal_stats,
    load_journal_workspace, save_journal_workspace,
    journal_trading_date, with_journal_trading_dates,
    read_json_file, write_json_file,
)
from engines.engines import (
    build_harvey_payload, build_dashboard_payload,
    build_performance_memory,
    build_market_driver_engine, build_morning_edge, build_session_significance,
    get_live_major_indexes, get_live_market_data, get_live_movers,
    get_live_calendar, get_live_earnings, get_live_news, get_live_futures_macro_pulse,
    get_quote_with_fallback,
)
from engines.signals import process_signal

try:
    from delivery.alert_engine import (
        deliver_alert, AlertData, get_alert_status, start_setup_monitor,
        HEADS_UP, EXECUTION_READY, INVALIDATION, NO_TRADE,
    )
    _ALERT_ENGINE_AVAILABLE = True
except Exception:
    _ALERT_ENGINE_AVAILABLE = False
    def deliver_alert(data, **kw):  return {'delivered': False, 'error': 'alert engine unavailable'}
    def get_alert_status():         return {}
    def start_setup_monitor(**kw):  pass

try:
    from services.execution_safety import run_execution_safety_check, get_latest_safety_status
    _EXECUTION_SAFETY_AVAILABLE = True
except Exception as _ese:
    print(f'[main] execution_safety unavailable: {_ese}')
    _EXECUTION_SAFETY_AVAILABLE = False
    def run_execution_safety_check(**kw): return {'status': 'UNAVAILABLE'}
    def get_latest_safety_status():       return {'status': 'UNAVAILABLE'}

try:
    from services.execution import (
        execute_signal,
        get_account, get_positions,
        close_position, close_all_positions, close_all_positions_eod,
        cancel_all_orders, has_open_journal_match,
        check_execution_governance, log_governance_rejection,
        get_today_trade_count,
        get_execution_status,
        check_position_outcomes,
        sync_positions_from_alpaca,
        reconcile_positions_from_alpaca,
        set_macro_lock, set_red_folder_lock,
        disable_trade_permission, enable_trade_permission,
        get_rejections,
    )
    _EXECUTION_AVAILABLE = True
except Exception as _exec_err:
    print(f'[main] services.execution unavailable — EXECUTION PATH will show ERROR: {_exec_err}')
    _EXECUTION_AVAILABLE = False
    def execute_signal(r):                  return {'status': 'unavailable'}
    def get_account():                      return {'available': False}
    def get_positions():                    return []
    def cancel_all_orders():                return {'status': 'unavailable', 'cancelled': 0}
    def has_open_journal_match(symbol):     return False
    def check_execution_governance(d, p, i): return {'allowed': False, 'code': 'EXECUTION_UNAVAILABLE', 'reason': 'execution not loaded'}
    def log_governance_rejection(c, r, d, p=None): pass
    def close_position(s):                  return {'status': 'unavailable'}
    def close_all_positions():              return {'status': 'unavailable'}
    def close_all_positions_eod():          return 0
    def get_today_trade_count():            return 0
    def get_execution_status():             return {'available': False}
    def check_position_outcomes():          return 0
    def sync_positions_from_alpaca():       pass
    def reconcile_positions_from_alpaca():  pass
    def get_rejections(limit=50):           return []
    def set_macro_lock(a, r=''):            pass
    def set_red_folder_lock(a, e=''):       pass
    def disable_trade_permission(r=''):     pass
    def enable_trade_permission():          pass

from engines.analytics import compute_analytics, validate_trade

from services.assistant import (
    call_assistant_llm, apply_assistant_action,
)
from voice.transcribe import transcribe
from voice.command import CommandUnavailable, CommandValidationError, understand_command
from voice.speak import SpeechUnavailable, is_configured as tts_configured, synthesize as speak_text
from intelligence.gateway import request_intelligence
from intelligence.errors import IntelligenceErrorCode
from ui.html import DASHBOARD_HTML
from ui.pocket_api import router as pocket_router
from ui.stats_api import router as stats_router
from ui.companion_api import router as companion_router
from ui.import_api import router as import_router
from intelligence.market_scanner import (
    XAI_API_KEY as SCANNER_API_KEY,
    claim_manual_run as claim_market_scan_run,
    get_status as get_market_scan_status,
    run_scan as run_market_scan,
    scanner_loop,
)
from market_calendar import calendar_loop, get_calendar_payload

try:
    from services.news import process_news_guard_cycle
except Exception as _news_err:
    # Observable failure, never a silent no-op: if the real News Guard
    # import ever breaks again, this must be visible in logs, not hidden
    # behind a fallback that looks healthy. The fallback itself starts no
    # AI provider and makes no external request -- it only logs and skips.
    print(f'[main] services.news unavailable -- News Guard will NOT run: {_news_err}')
    def process_news_guard_cycle():
        print('[main] process_news_guard_cycle() fallback invoked -- real News Guard failed to import')
        return None

try:
    from engines.risk_engine import (
        build_risk_engine_payload, reset_stop_trading,
        update_re_settings, load_re_state,
    )
    _RISK_ENGINE_AVAILABLE = True
except Exception:
    _RISK_ENGINE_AVAILABLE = False
    def build_risk_engine_payload(*a, **kw):
        return {'stop_trading': False, 'stop_reason': '', 'position_size': {}, 'rr': {}, 'drawdown': {}, 'session_losses': {}}
    def reset_stop_trading():
        return {'status': 'ok', 'stop_trading': False}
    def update_re_settings(**kw):
        return {}
    def load_re_state():
        return {'account_size': 25000.0, 'risk_pct': 1.0}

try:
    from services.headlines import process_headlines_cycle, check_todays_breaking_events
except Exception:
    def process_headlines_cycle():
        return None
    def check_todays_breaking_events():
        return {'events_found': 0, 'high_events': [], 'risk_escalated': False,
                'red_folder': False, 'error': 'donna_headlines not available'}

try:
    from services.finnhub import process_finnhub_cycle
except Exception:
    def process_finnhub_cycle():
        return None

try:
    from delivery.macro_discord import (
        run_macro_calendar_check,
        run_macro_morning_brief,
        run_breaking_news_check,
    )
    _MACRO_DISCORD_AVAILABLE = True
except Exception as _mde:
    print(f'[main] donna_macro_discord unavailable: {_mde}')
    _MACRO_DISCORD_AVAILABLE = False

try:
    from core.state_engine import state as _donna_state
    _STATE_ENGINE_AVAILABLE = True
except Exception as _se_err:
    print(f'[main] donna_state_engine unavailable: {_se_err}')
    _STATE_ENGINE_AVAILABLE = False
    class _FallbackState:
        def get_state(self):   return {}
        def get(self, k, d=None): return d
        def get_trade_count(self): return 0
    _donna_state = _FallbackState()  # type: ignore[assignment]

# Newer FastAPI releases ship built-in OpenTelemetry. NOVA exports no telemetry,
# and on Render a fresh build paired it with an incompatible opentelemetry
# package, so every request died with "TypeError: get_logger() takes 1
# positional argument" (2026-12-04, whole site returned HTTP 500). Turning the
# three signals off makes FastAPI skip that code path entirely. Older FastAPI
# releases have no such option, so it is only passed when it exists.
_FASTAPI_KWARGS: dict = {}
if 'telemetry' in inspect.signature(FastAPI.__init__).parameters:
    _FASTAPI_KWARGS['telemetry'] = {'tracing': False, 'metrics': False, 'logs': False}

# Models a live trade may be tagged with. POWELL_10AM is the stored code for "10 AM reversal".
LIVE_MODELS = {'KLR', 'OTE', 'ORB', 'POWELL_10AM', 'IFVG'}
LIVE_MODEL_ERROR = 'Live model must be 10 AM reversal (POWELL_10AM), IFVG, OTE, KLR, or ORB'

app = FastAPI(title='NOVA v5.0 Live Market Core', version='5.0', **_FASTAPI_KWARGS)
app.mount('/static', StaticFiles(directory=str(Path(__file__).parent / 'ui' / 'static')), name='static')
app.include_router(pocket_router)
app.include_router(stats_router)
app.include_router(companion_router)
app.include_router(import_router)
from ui.companion_fills import router as companion_fills_router  # noqa: E402
app.include_router(companion_fills_router)
_sse_clients: list[asyncio.Queue] = []

# ── Background loops ───────────────────────────────────────────

async def position_outcomes_loop():
    """Every 60 s during NY session (+30 min buffer), check Alpaca for closed
    bracket legs and update journal entries with P&L / outcome."""
    while True:
        try:
            ny = now_ny()
            m  = ny.hour * 60 + ny.minute
            if ny.weekday() < 5 and 9 * 60 + 30 <= m <= 16 * 60 + 30:
                await asyncio.to_thread(reconcile_positions_from_alpaca)
                await asyncio.to_thread(sync_positions_from_alpaca)
                n = await asyncio.to_thread(check_position_outcomes)
                if n:
                    print(f'[position_outcomes] Updated {n} journal entry/entries')
        except Exception as e:
            print(f'Position outcomes loop error: {e}')
        await asyncio.sleep(60)


async def eod_close_loop():
    closed_today = False
    while True:
        try:
            now        = now_ny()
            is_weekday = now.weekday() < 5
            # Reset flag at start of new day
            if now.hour < 15:
                closed_today = False
            # No new trades after 3:30 PM — guard runs once (only while permission is still on)
            if is_weekday and now.hour == 15 and now.minute >= 30:
                if _EXECUTION_AVAILABLE:
                    from core.state_engine import state as _st
                    if not _st.get('eod_lock') and _st.get('trade_permission'):
                        disable_trade_permission('EOD_NO_NEW_ENTRIES_AFTER_1530')
                        print(f'[EOD] {now.strftime("%H:%M ET")} — no new entries after 3:30 PM')
            # Force close all at 3:45 PM — retry every 60s until flat (up to 4:30 PM)
            _eod_hour = now.hour * 60 + now.minute
            if is_weekday and 15 * 60 + 45 <= _eod_hour <= 16 * 60 + 30 and not closed_today:
                if _EXECUTION_AVAILABLE:
                    from core.state_engine import state as _st
                    try:
                        positions = get_positions()
                    except Exception as pos_err:
                        print(f'[EOD] get_positions failed — will retry: {pos_err}')
                        positions = None
                    if positions is None:
                        pass  # Alpaca unreachable — leave closed_today=False so we retry next tick
                    elif positions:
                        print(f'[EOD] {now.strftime("%H:%M ET")} — closing {len(positions)} positions')
                        closed = close_all_positions_eod()
                        print(f'[EOD] Closed {closed} positions — eod_lock=True')
                        if closed > 0:
                            closed_today = True
                    else:
                        print(f'[EOD] {now.strftime("%H:%M ET")} — already flat, setting eod_lock')
                        _st.set('eod_lock', True)
                        closed_today = True
        except Exception as e:
            print(f'[EOD loop error] {e}')
        await asyncio.sleep(60)


async def morning_brief_loop():
    while True:
        try:
            ny = now_ny()
            # AI-generated Morning Brief (generate_morning_brief/send_morning_brief)
            # is deferred per NOVA Intelligence V1 spec §4 -- disconnected from this
            # loop. Only the deterministic compact brief below remains scheduled.
            # Compact intelligence brief -- fires 9:00-9:25 AM, once per day
            if ny.weekday() < 5 and ny.hour == 9 and ny.minute < 25:
                try:
                    from engines.morning_brief import compute_and_deliver_morning_brief
                    await asyncio.to_thread(compute_and_deliver_morning_brief)
                except Exception as _be:
                    print(f'[morning_brief] compact brief error: {_be}')
        except Exception as e:
            print(f'Morning brief loop error: {e}')
        await asyncio.sleep(60)


def _news_sleep_seconds() -> int:
    """60s during market hours (09:00–16:30 ET weekdays), 300s otherwise."""
    ny = now_ny()
    m  = ny.hour * 60 + ny.minute
    if ny.weekday() < 5 and 9 * 60 <= m <= 16 * 60 + 30:
        return 60
    return 300


async def news_loop():
    while True:
        try:
            await asyncio.to_thread(process_news_guard_cycle)
            if _MACRO_DISCORD_AVAILABLE:
                await asyncio.to_thread(run_breaking_news_check)
        except Exception as e:
            print('Donna News loop error:', str(e))
        await asyncio.sleep(_news_sleep_seconds())


async def headline_loop():
    while True:
        try:
            await asyncio.to_thread(process_headlines_cycle)
        except Exception as e:
            print('Headline loop error:', str(e))
        await asyncio.sleep(_news_sleep_seconds())


async def finnhub_loop():
    # The startup warmup performs the first cycle. Avoid immediately making
    # the same provider calls twice, which wastes quota during deploys.
    await asyncio.sleep(300)
    while True:
        try:
            await asyncio.to_thread(process_finnhub_cycle)
        except Exception as e:
            print('Finnhub loop error:', str(e))
        await asyncio.sleep(300)


async def macro_discord_loop():
    """
    Every 5 min: check macro calendar phases, VIX, and breaking news.
    Delivers high-signal events exclusively to #macro-risk.
    Morning brief fires once per day at 09:00–09:20 ET.
    """
    if not _MACRO_DISCORD_AVAILABLE:
        return
    while True:
        try:
            ny = now_ny()
            # Morning brief window: 09:00–09:20 ET, weekdays only
            if ny.weekday() < 5 and ny.hour == 9 and ny.minute < 20:
                await asyncio.to_thread(run_macro_morning_brief)
            # Core checks — all active during market hours
            if ny.weekday() < 5:
                await asyncio.to_thread(run_macro_calendar_check)
                await asyncio.to_thread(run_breaking_news_check)
        except Exception as e:
            print(f'[macro_discord_loop] error: {e}')
        await asyncio.sleep(_news_sleep_seconds())


def _safety_sleep_seconds() -> int:
    """60s during market hours (09:00–16:30 ET weekdays), 120s otherwise."""
    ny = now_ny()
    m  = ny.hour * 60 + ny.minute
    if ny.weekday() < 5 and 9 * 60 <= m <= 16 * 60 + 30:
        return 60
    return 120


async def execution_safety_loop():
    """
    Periodic execution safety monitor (Phase 5 + 5.1).
    Every 60s during market hours, 120s outside.
    Reads broker/journal state, detects unprotected positions.
    Discord delivery controlled by NOVA_EXECUTION_SAFETY_DISCORD_ENABLED (default OFF).
    Monitor can be paused via NOVA_EXECUTION_SAFETY_MONITOR_ENABLED=false.
    Read-only — never modifies broker state.
    """
    if not _EXECUTION_SAFETY_AVAILABLE:
        return
    while True:
        try:
            # Respect monitor-enabled flag (still sleeps when disabled)
            try:
                from core.config import NOVA_EXECUTION_SAFETY_MONITOR_ENABLED
                monitor_on = NOVA_EXECUTION_SAFETY_MONITOR_ENABLED
            except Exception:
                monitor_on = True
            if not monitor_on:
                await asyncio.sleep(_safety_sleep_seconds())
                continue

            result = await asyncio.to_thread(run_execution_safety_check)
            status = result.get('status', 'UNKNOWN')
            discord_on = result.get('discord_enabled', False)
            if status == 'UNPROTECTED_POSITIONS_DETECTED':
                n = len(result.get('unprotected_positions', []))
                disc_note = '' if discord_on else ' [Discord OFF — set NOVA_EXECUTION_SAFETY_DISCORD_ENABLED=true to alert]'
                print(f'[execution_safety] CRITICAL — {n} unprotected position(s) detected{disc_note}')
            elif status not in ('NO_OPEN_POSITIONS', 'ALL_POSITIONS_PROTECTED', 'UNAVAILABLE'):
                print(f'[execution_safety] status={status}')
        except Exception as e:
            print(f'[execution_safety_loop] error: {e}')
        await asyncio.sleep(_safety_sleep_seconds())


# ── Startup ────────────────────────────────────────────────────

async def _initial_data_warmup() -> None:
    """Refresh external data after the web server has become available."""
    try:
        await asyncio.to_thread(check_todays_breaking_events)
    except Exception as e:
        print(f'[startup] Initial breaking-events check failed: {e}')
    try:
        await asyncio.to_thread(process_finnhub_cycle)
        print('[startup] Initial finnhub cycle complete')
    except Exception as e:
        print(f'[startup] Initial finnhub cycle failed: {e}')

def _init_settings_from_bundle() -> None:
    """
    On Render, DONNA_DATA_DIR=/data so SETTINGS_FILE lives on the persistent disk.
    The disk may be an old version missing execution_mode / execution_profiles.
    Copy those fields from the bundled repo copy (data/donna_settings.json next to
    main.py) so a fresh disk or a disk that pre-dates these fields always arms correctly.
    """
    try:
        from core.config import BASE_DIR
        bundled = BASE_DIR / 'data' / 'donna_settings.json'
        if not bundled.exists() or bundled == SETTINGS_FILE:
            return
        b = json.loads(bundled.read_text(encoding='utf-8'))
        disk: dict = json.loads(SETTINGS_FILE.read_text(encoding='utf-8')) if SETTINGS_FILE.exists() else {}
        changed = False
        for key in ('execution_mode', 'execution_profiles'):
            if key not in disk or not disk[key]:
                disk[key] = b.get(key)
                changed = True
        if changed:
            SETTINGS_FILE.write_text(json.dumps(disk, indent=2, ensure_ascii=False), encoding='utf-8')
            print(f'[startup] donna_settings.json patched from bundled copy: execution_mode={disk.get("execution_mode")}')
    except Exception as _e:
        print(f'[startup] _init_settings_from_bundle error: {_e}')


@app.on_event('startup')
async def startup():
    _init_settings_from_bundle()
    ensure_files()
    if _STATE_ENGINE_AVAILABLE:
        print(
            f'State engine loaded — '
            f'date: {_donna_state.get("state_date")}, '
            f'trades today: {_donna_state.get_trade_count()}'
        )
    # Execution audit -- detect and repair any ghost trade gaps from prior sessions
    try:
        from services.audit import reconcile_execution_audit
        await asyncio.to_thread(reconcile_execution_audit)
    except Exception as e:
        print(f'[startup] audit reconciliation error: {e}')
    # Provider availability must never determine application availability.
    # Warm external data in the background so Render can mark the service
    # healthy even when a market-data provider is slow or rate-limiting us.
    asyncio.create_task(_initial_data_warmup())
    asyncio.create_task(news_loop())
    asyncio.create_task(headline_loop())
    asyncio.create_task(finnhub_loop())
    asyncio.create_task(morning_brief_loop())
    asyncio.create_task(macro_discord_loop())
    asyncio.create_task(calendar_loop())
    if SCANNER_API_KEY:
        asyncio.create_task(scanner_loop())
    if _EXECUTION_AVAILABLE:
        await asyncio.to_thread(sync_positions_from_alpaca)
        await asyncio.to_thread(reconcile_positions_from_alpaca)
        asyncio.create_task(position_outcomes_loop())
        asyncio.create_task(eod_close_loop())
    # The retired setup-monitor thread (delivery.alert_engine.start_setup_monitor)
    # polled TradingView/MCP every 60s and, when a chart was reachable, ran the
    # legacy Claude setup-grading pipeline (engines.reasoning.evaluate_with_claude)
    # independently of NOVA_TRADING_SUBSYSTEM_ENABLED -- the trading kill switch
    # only ever guarded broker writes, never this reasoning/alert loop. Disabled
    # here per the NOVA Intelligence Rebuild Phase 0 safety audit: normal startup
    # must never reactivate legacy Claude grading or Discord setup alerts, even
    # with TradingView/CDP open locally. start_setup_monitor() and the reasoning
    # pipeline it calls remain intact and importable -- archived, not deleted.
    if _EXECUTION_SAFETY_AVAILABLE:
        asyncio.create_task(execution_safety_loop())
        print('[startup] Execution safety monitor started (60s market / 120s off-hours)')


# ── Health / meta ──────────────────────────────────────────────

@app.get('/')
async def root():
    return {'status': 'NOVA is online', 'version': app.version}


@app.get('/debug-paths')
async def debug_paths():
    import os
    from core.config import DATA_DIR, JOURNAL_FILE
    data_dir_str = str(DATA_DIR)
    journal_str  = str(JOURNAL_FILE)
    env_nova      = os.getenv('NOVA_DATA_DIR', 'NOT_SET')
    env_donna     = os.getenv('DONNA_DATA_DIR', 'NOT_SET')
    data_dir_exists   = DATA_DIR.exists()
    journal_exists    = JOURNAL_FILE.exists()
    journal_bytes     = JOURNAL_FILE.stat().st_size if journal_exists else -1
    data_dir_contents = sorted([f.name for f in DATA_DIR.iterdir()]) if data_dir_exists else []
    return {
        'env_NOVA_DATA_DIR':  env_nova,
        'env_DONNA_DATA_DIR': env_donna,
        'DATA_DIR':           data_dir_str,
        'JOURNAL_FILE':       journal_str,
        'data_dir_exists':    data_dir_exists,
        'journal_exists':     journal_exists,
        'journal_bytes':      journal_bytes,
        'data_dir_contents':  data_dir_contents,
    }


@app.get('/debug-grok')
async def debug_grok():
    """Grok is permanently retired from NOVA V1 (Intelligence V1 commit #8).
    Disabled from active runtime -- never makes a provider request, never
    reads GROK_API_KEY, never exposes a key prefix, never reads any file."""
    return {'status': 'GROK_DISABLED'}


@app.head('/')
async def root_head():
    return Response(status_code=200)


@app.get('/check-env')
async def check_env():
    return {
        'anthropic_key_found':         bool(ANTHROPIC_API_KEY),
        'telegram_found':              bool(TELEGRAM_BOT_TOKEN),
        'finnhub_found':               bool(FINNHUB_API_KEY),
        'fmp_found':                   bool(FMP_API_KEY),
        'alpha_vantage_found':         bool(ALPHA_VANTAGE_API_KEY),
        'openai_stt_configured':       bool(os.getenv('OPENAI_API_KEY', '')),
        'gemini_tts_configured':       tts_configured(),
        'forex_factory_notes_url_set': bool(FOREX_FACTORY_NOTES_URL),
        'risk_file_exists':            RISK_STATE_FILE.exists(),
        'alerts_file_exists':          ALERTS_FILE.exists(),
        'assistant_file_exists':       ASSISTANT_FILE.exists(),
        'settings_file_exists':        SETTINGS_FILE.exists(),
        'macro_events_file_exists':    MACRO_EVENTS_FILE.exists(),
        'discord_macro_channel_set':   bool(os.getenv('DISCORD_CHANNEL_MACRO', '')),
        'macro_discord_available':     _MACRO_DISCORD_AVAILABLE,
        'telegram_alert_mode':         TELEGRAM_ALERT_MODE,
        'chat_model':                  ANTHROPIC_ASSISTANT_MODEL,
        'fast_model':                  ANTHROPIC_MODEL,
        'trading_subsystem_enabled':   NOVA_TRADING_SUBSYSTEM_ENABLED,
    }


@app.get('/state-engine')
async def state_engine_endpoint():
    """Return the full DONNA state engine snapshot."""
    return _donna_state.get_state()


@app.get('/system-health')
async def system_health():
    return {
        'status': 'ok',
        'cache_keys': list(CACHE.keys()),
        'finnhub_configured': bool(FINNHUB_API_KEY),
        'fmp_configured': bool(FMP_API_KEY),
        'alpha_vantage_configured': bool(ALPHA_VANTAGE_API_KEY),
        'forex_factory_macro_layer': load_macro_events().get('source', 'unknown'),
        'last_time_ny': now_ny().isoformat(),
    }


@app.get('/test-telegram')
async def test_telegram():
    return send_telegram_message('NOVA TEST MESSAGE')


@app.get('/breaking-check')
async def breaking_check():
    result = await asyncio.to_thread(check_todays_breaking_events)
    return result


# ── Dashboard ──────────────────────────────────────────────────

@app.get('/dashboard', response_class=HTMLResponse)
async def dashboard():
    return HTMLResponse(content=DASHBOARD_HTML)


@app.get('/dashboard-data')
async def dashboard_data():
    return build_dashboard_payload()


# ── Market data ────────────────────────────────────────────────

@app.get('/market-data')
async def market_data():
    return get_live_market_data()


@app.get('/major-indexes')
async def major_indexes():
    return {'rows': get_live_major_indexes()}


@app.get('/movers')
async def movers():
    return get_live_movers()


@app.get('/trending-movers')
async def trending_movers():
    symbols = [
        ('NVDA', 'NVIDIA'), ('MSFT', 'Microsoft'), ('AAPL', 'Apple'),
        ('AMZN', 'Amazon'), ('META', 'Meta'), ('TSLA', 'Tesla'),
        ('GOOG', 'Alphabet'), ('AVGO', 'Broadcom'), ('CSCO', 'Cisco'),
        ('AMD', 'AMD'), ('JPM', 'JPMorgan'), ('BAC', 'Bank of America'),
        ('GS', 'Goldman Sachs'), ('XOM', 'ExxonMobil'), ('CVX', 'Chevron'),
    ]
    rows = []
    for sym, name in symbols:
        q = await asyncio.to_thread(get_quote_with_fallback, sym)
        if not q:
            continue
        pct = q.get('pct', 0)
        try:
            pct_num = float(str(pct).replace('%', ''))
        except Exception:
            pct_num = 0.0
        rows.append({'symbol': sym, 'name': name, 'last': q.get('last', '-'),
                     'chg': q.get('chg', '-'), 'pct': pct_num})
    rows.sort(key=lambda r: r['pct'], reverse=True)
    gainers = [dict(r, pct=f"{r['pct']:+.2f}%") for r in rows[:5]]
    losers  = [dict(r, pct=f"{r['pct']:+.2f}%") for r in rows[-5:][::-1]]
    return {'gainers': gainers, 'losers': losers}


@app.get('/sector-heat')
async def sector_heat():
    sectors = [
        ('XLK',  'Technology',        31.0),
        ('XLV',  'Healthcare',        12.5),
        ('XLF',  'Financials',        13.0),
        ('XLY',  'Consumer Disc.',    11.0),
        ('XLC',  'Comm. Services',     9.0),
        ('XLI',  'Industrials',        9.0),
        ('XLP',  'Consumer Staples',   6.0),
        ('XLE',  'Energy',             4.0),
        ('XLU',  'Utilities',          2.5),
        ('XLB',  'Materials',          2.5),
        ('XLRE', 'Real Estate',        2.0),
    ]
    results = []
    for sym, name, weight in sectors:
        q = await asyncio.to_thread(get_quote_with_fallback, sym)
        pct_num = 0.0
        if q:
            try:
                pct_num = float(str(q.get('pct', 0)).replace('%', ''))
            except Exception:
                pass
        results.append({'symbol': sym, 'name': name, 'weight': weight,
                        'last': (q or {}).get('last', '-'),
                        'pct': round(pct_num, 2)})
    return {'sectors': results}


@app.get('/nq-components')
async def nq_components():
    components = [
        ('AAPL',  'Apple',     9.0),
        ('MSFT',  'Microsoft', 9.0),
        ('NVDA',  'NVIDIA',    8.5),
        ('AMZN',  'Amazon',    5.5),
        ('META',  'Meta',      5.0),
        ('GOOG',  'Alphabet',  5.0),
        ('AVGO',  'Broadcom',  4.0),
        ('TSLA',  'Tesla',     3.5),
        ('COST',  'Costco',    2.5),
        ('ADBE',  'Adobe',     1.5),
    ]
    results = []
    for sym, name, weight in components:
        q = await asyncio.to_thread(get_quote_with_fallback, sym)
        pct_num = 0.0
        if q:
            try:
                pct_num = float(str(q.get('pct', 0)).replace('%', ''))
            except Exception:
                pass
        results.append({'symbol': sym, 'name': name, 'weight': weight,
                        'last': (q or {}).get('last', '-'),
                        'pct': round(pct_num, 2)})
    return {'components': results}


# ── Stock Heatmaps ─────────────────────────────────────────────

from core.config import SP500_HEATMAP_FILE as _SP500_HEATMAP_FILE, NQ_HEATMAP_FILE as _NQ_HEATMAP_FILE

_SP500_SYMBOLS: dict[str, tuple[str, float]] = {
    'XLK':  ('Technology',               31.0),
    'XLF':  ('Financials',               13.0),
    'XLV':  ('Healthcare',               12.5),
    'XLY':  ('Consumer Discretionary',   11.0),
    'XLI':  ('Industrials',               9.0),
    'XLC':  ('Communication Services',    9.0),
    'XLP':  ('Consumer Staples',          6.0),
    'XLE':  ('Energy',                    4.0),
    'XLRE': ('Real Estate',               2.0),
    'XLU':  ('Utilities',                 2.5),
    'XLB':  ('Materials',                 2.5),
}

_NQ_SYMBOLS: dict[str, tuple[str, float]] = {
    'AAPL':  ('Apple',       9.0), 'MSFT':  ('Microsoft',   8.5),
    'NVDA':  ('NVIDIA',      7.8), 'AMZN':  ('Amazon',      5.2),
    'META':  ('Meta',        4.8), 'TSLA':  ('Tesla',       3.5),
    'GOOGL': ('Alphabet',    3.2), 'AVGO':  ('Broadcom',    2.9),
    'COST':  ('Costco',      2.4), 'ADBE':  ('Adobe',       1.8),
    'AMD':   ('AMD',         1.6), 'NFLX':  ('Netflix',     1.5),
    'CSCO':  ('Cisco',       1.2), 'INTC':  ('Intel',       0.9),
    'QCOM':  ('Qualcomm',    0.8), 'TXN':   ('Texas Instr', 0.8),
    'ORCL':  ('Oracle',      0.7), 'INTU':  ('Intuit',      0.7),
    'MU':    ('Micron',      0.6), 'KLAC':  ('KLA Corp',    0.5),
}


def _heatmap_is_market_hours() -> bool:
    ny = now_ny()
    m  = ny.hour * 60 + ny.minute
    return ny.weekday() < 5 and 9 * 60 + 30 <= m <= 16 * 60


def _fetch_heatmap(symbols_dict: dict, cache_file: Path, include_symbol: bool = True) -> dict:
    from datetime import timezone as _tz
    ttl = 300 if _heatmap_is_market_hours() else 1800
    if cache_file.exists():
        try:
            cached = json.loads(cache_file.read_text(encoding='utf-8'))
            age = (datetime.now(_tz.utc) - datetime.fromisoformat(
                cached.get('fetched_at', '1970-01-01T00:00:00+00:00').replace('Z', '+00:00')
            )).total_seconds()
            # also re-fetch if the cached entry count no longer matches the dict
            if age < ttl and len(cached.get('stocks', [])) == len(symbols_dict):
                return cached
        except Exception:
            pass

    stocks = []
    for sym, (name, weight) in symbols_dict.items():
        try:
            r   = requests.get(
                f'https://finnhub.io/api/v1/quote?symbol={sym}&token={FINNHUB_API_KEY}',
                timeout=8,
            )
            r.raise_for_status()
            q     = r.json()
            pct   = round(float(q.get('dp', 0) or 0), 2)
            price = round(float(q.get('c',  0) or 0), 2)
        except Exception:
            pct, price = 0.0, 0.0
        item: dict = {
            'name':           name,
            'percent_change': pct,
            'price':          price,
            'market_weight':  weight,
        }
        if include_symbol:
            item['symbol'] = sym
        stocks.append(item)

    result = {'stocks': stocks, 'fetched_at': utc_now_iso()}
    try:
        cache_file.write_text(json.dumps(result, indent=2), encoding='utf-8')
    except Exception:
        pass
    return result


@app.get('/sp500-heatmap')
async def sp500_heatmap():
    return await asyncio.to_thread(_fetch_heatmap, _SP500_SYMBOLS, _SP500_HEATMAP_FILE, False)


@app.get('/nq-heatmap')
async def nq_heatmap():
    return await asyncio.to_thread(_fetch_heatmap, _NQ_SYMBOLS, _NQ_HEATMAP_FILE)


# ── BTC + VIX live quotes ──────────────────────────────────────

from core.config import BTC_VIX_CACHE_FILE as _BTC_VIX_CACHE_FILE


def _finnhub_quote_raw(symbol: str) -> dict | None:
    """Single Finnhub /quote call; returns {last, pct, chg} or None on failure."""
    try:
        r = requests.get(
            f'https://finnhub.io/api/v1/quote?symbol={symbol}&token={FINNHUB_API_KEY}',
            timeout=5,
        )
        r.raise_for_status()
        q = r.json()
        last = float(q.get('c', 0) or 0)
        if last == 0:
            return None
        return {
            'last': round(last, 2),
            'pct':  round(float(q.get('dp', 0) or 0), 2),
            'chg':  round(float(q.get('d',  0) or 0), 2),
        }
    except Exception:
        return None


def _fetch_btc_vix() -> dict:
    from datetime import timezone as _tz
    if _BTC_VIX_CACHE_FILE.exists():
        try:
            cached = json.loads(_BTC_VIX_CACHE_FILE.read_text(encoding='utf-8'))
            age = (datetime.now(_tz.utc) - datetime.fromisoformat(
                cached.get('fetched_at', '1970-01-01T00:00:00+00:00').replace('Z', '+00:00')
            )).total_seconds()
            if age < 60:
                return cached
        except Exception:
            pass

    btc = _finnhub_quote_raw('BINANCE:BTCUSDT') or _finnhub_quote_raw('COINBASE:BTC-USD')
    vix = _finnhub_quote_raw('VIXY')   # VIXY tracks VIX; ^VIX not available on Finnhub free tier

    result: dict = {
        'BTC':        btc or {},
        'VIX':        vix or {},
        'fetched_at': utc_now_iso(),
    }
    try:
        _BTC_VIX_CACHE_FILE.write_text(json.dumps(result, indent=2), encoding='utf-8')
    except Exception:
        pass
    return result


@app.get('/btc-vix')
async def btc_vix():
    return await asyncio.to_thread(_fetch_btc_vix)


@app.get('/futures-macro-pulse')
async def futures_macro_pulse():
    return {'rows': get_live_futures_macro_pulse()}


@app.get('/calendar')
async def calendar():
    return get_live_calendar()


@app.get('/earnings')
async def earnings():
    return get_live_earnings()


# ── Scenario engine ────────────────────────────────────────────

@app.get('/scenario-data')
async def scenario_data():
    """Scenario Engine is deferred per NOVA Intelligence V1 spec §4 -- disconnected
    from active runtime. Never calls build_scenario_engine()."""
    return {'status': 'SCENARIO_ENGINE_DISABLED'}


@app.post('/scenario-data/refresh')
async def scenario_data_refresh():
    """Scenario Engine is deferred per NOVA Intelligence V1 spec §4 -- disconnected
    from active runtime. Never calls build_scenario_engine()."""
    return {'status': 'SCENARIO_ENGINE_DISABLED'}


# ── HARVEY ─────────────────────────────────────────────────────

@app.get('/harvey-data')
async def harvey_data():
    payload  = build_harvey_payload()
    risk     = load_risk_state()
    snapshot = risk.get('market_snapshot', {})
    nq_last  = snapshot.get('NQ', {}).get('last', 0)
    es_last  = snapshot.get('ES', {}).get('last', 0)
    nq_pct   = snapshot.get('NQ', {}).get('pct', 0)
    es_pct   = snapshot.get('ES', {}).get('pct', 0)
    if nq_last and nq_last > 1000:
        payload['nq_last'] = nq_last
        payload['nq_pct']  = nq_pct
    if es_last and es_last > 1000:
        payload['es_last'] = es_last
        payload['es_pct']  = es_pct
    from engines.synthesis import load_synthesis
    from engines.market_reality_v2 import load_market_reality_v2
    from engines.liquidity import load_liquidity
    from engines.participation import load_participation
    from engines.session_memory import load_session_memory

    def _safe_load(fn, name):
        try:
            return fn()
        except Exception as _e:
            print(f'[harvey-data] {name} load error: {_e}')
            return {}

    payload['intelligence'] = {
        'synthesis':      _safe_load(load_synthesis,         'synthesis'),
        'mr2':            _safe_load(load_market_reality_v2, 'mr2'),
        'liquidity':      _safe_load(load_liquidity,         'liquidity'),
        'participation':  _safe_load(load_participation,     'participation'),
        'session_memory': _safe_load(load_session_memory,    'session_memory'),
    }
    return payload


# ── Risk engine ────────────────────────────────────────────────

@app.get('/risk-engine-data')
async def risk_engine_data(
    entry:     float | None = None,
    stop:      float | None = None,
    target:    float | None = None,
    direction: str          = 'LONG',
):
    trades   = load_journal()
    re_state = load_re_state()
    payload  = build_risk_engine_payload(
        trades       = trades,
        account_size = float(re_state.get('account_size', 25000)),
        risk_pct     = float(re_state.get('risk_pct', 1.0)),
        entry        = entry,
        stop         = stop,
        target       = target,
        direction    = direction,
    )
    return {'status': 'ok', **payload}


@app.post('/risk-engine/reset-stop')
async def risk_engine_reset_stop():
    return reset_stop_trading()


@app.post('/risk-engine/settings')
async def risk_engine_settings(request: Request):
    """Update risk-engine sizing inputs.

    Retired-trading gate first: refuses before reading or writing any state.
    Previously ungated, and it accepted risk_pct=-50 with status 'ok' because
    only non-numeric input was rejected -- there was no range check at all.
    """
    if not NOVA_TRADING_SUBSYSTEM_ENABLED:
        return _trading_disabled_payload('risk_engine_settings')

    body = await request.json()
    if not isinstance(body, dict):
        raise HTTPException(status_code=400, detail='body must be an object')
    _reject_unknown_fields(body, _RISK_SETTINGS_FIELDS, 'risk-engine settings')

    account_size = None
    if body.get('account_size') is not None:
        account_size = _require_finite('account_size', body['account_size'], 1.0, 1e9)
    risk_pct = None
    if body.get('risk_pct') is not None:
        risk_pct = _require_finite('risk_pct', body['risk_pct'], 0.0, 100.0)

    state = update_re_settings(account_size=account_size, risk_pct=risk_pct)
    return {'status': 'ok', 'settings': state}


# ── Alerts ─────────────────────────────────────────────────────

@app.get('/alerts-data')
async def alerts_data():
    return {'alerts': load_alert_history()}


@app.get('/grok-intelligence')
async def grok_intelligence():
    """Grok is permanently retired from NOVA V1 (Intelligence V1 commit #8).
    Disabled from active runtime -- never reads or refreshes the historical
    snapshot, and never presents it as current NOVA intelligence."""
    return {'status': 'GROK_DISABLED'}


@app.get('/api/governance')
async def governance_status():
    """Aggregated gate status for the Governance UI page."""
    try:
        from core.state_engine import state as _st
        from services.execution_bridge import _load_execution_config, _is_paper
        st = _st.get_state()
        active_mode, cfg = _load_execution_config()
        positions = _st.get_open_positions()
        return {
            'execution_mode':          active_mode,
            'paper_mode':              _is_paper(),
            'nova_auto_execute':       os.getenv('NOVA_AUTO_EXECUTE', 'false').lower() == 'true',
            'trade_permission':        st.get('trade_permission', False),
            'daily_trade_count':       st.get('daily_trade_count', 0),
            'max_trades':              int(cfg.get('max_trades_per_day', 5)) if cfg else 5,
            'open_positions':          positions,
            'open_positions_count':    len(positions),
            'max_concurrent_positions': int(cfg.get('max_concurrent_positions', 2)) if cfg else 2,
            'eod_lock':                st.get('eod_lock', False),
            'macro_lock':              st.get('macro_lock', False),
            'red_folder_lock':         st.get('red_folder_lock', False),
            'execution_lock':          st.get('execution_lock', False),
            'size_reduction_active':   st.get('size_reduction_active', False),
            'spy_cooldown_until':      st.get('spy_cooldown_until'),
            'qqq_cooldown_until':      st.get('qqq_cooldown_until'),
            'blocked_signals_today':   st.get('blocked_signals_today', []),
            'risk_lockouts':           st.get('risk_lockouts', []),
            'min_grade':               cfg.get('min_grade', 'B') if cfg else 'N/A',
            'cooldown_minutes':        int(cfg.get('trade_cooldown_minutes', 20)) if cfg else 20,
            'risk_tier':               cfg.get('risk_tier', 'N/A') if cfg else 'N/A',
            'daily_pnl':               st.get('daily_pnl', 0.0),
            'session_state':           st.get('session_state', ''),
            'last_updated':            st.get('last_updated', ''),
        }
    except Exception as exc:
        return {'error': str(exc)}


def _execution_state_disabled_payload() -> dict:
    """Return a fixed refusal without inspecting legacy execution state."""
    return {
        'status': 'TRADING_SUBSYSTEM_DISABLED',
        'armed': False,
        'trading_subsystem_enabled': False,
        'reason': (
            'The trading/execution subsystem is temporarily disabled. '
            'It may return only through a separately approved future system change.'
        ),
    }


@app.get('/api/execution-state')
async def execution_state():
    """
    Return a fixed disabled response while the master trading switch is off.
    Legacy execution-state inspection remains preserved behind that switch.
    """
    if not NOVA_TRADING_SUBSYSTEM_ENABLED:
        return _execution_state_disabled_payload()

    try:
        import os as _os
        from core.state_engine import state as _st
        from services.execution_bridge import _load_execution_config, _auto_execute_enabled, _is_paper

        st           = _st.get_state()
        auto_execute = _auto_execute_enabled()
        paper        = _is_paper()
        active_mode, cfg = _load_execution_config()

        # Collect every blocker that would prevent a hypothetical A-grade PROS signal
        blockers: list[str] = []
        conditions_met: list[str] = []

        # System gates
        if not auto_execute:
            blockers.append('Automatic execution flag is disabled')
        else:
            conditions_met.append('Automatic execution flag is enabled')

        if not paper:
            blockers.append('Alpaca is in LIVE mode — bridge is paper-only')
        else:
            conditions_met.append('Alpaca paper mode confirmed')

        # Profile gates
        if active_mode == 'disabled' or not cfg:
            blockers.append(f'Execution profile is disabled (mode={active_mode})')
        else:
            conditions_met.append(f'Execution profile active: {active_mode}')
            if cfg.get('kill_switch', False):
                blockers.append('Kill switch is engaged')
            else:
                conditions_met.append('Kill switch off')

        # State engine locks
        if st.get('eod_lock'):
            blockers.append('EOD lock active — trading day closed')
        if st.get('macro_lock'):
            blockers.append('Macro lock active')
        if st.get('red_folder_lock'):
            blockers.append('Red-folder lock active')
        if st.get('execution_lock'):
            blockers.append('Execution lock active')

        # Position state
        positions = _st.get_open_positions()
        max_concurrent = int(cfg.get('max_concurrent_positions', 2)) if cfg else 2
        if len(positions) >= max_concurrent:
            blockers.append(f'Concurrent position cap reached: {len(positions)}/{max_concurrent}')
        else:
            conditions_met.append(f'Position slots available: {len(positions)}/{max_concurrent} used')

        # Annotate positions with source + blocking analysis
        position_detail = []
        for p in positions:
            src = p.get('source', 'UNKNOWN')
            sym = p.get('symbol', '?')
            side = p.get('side', '?')
            blocks = []
            if sym == 'SPY':
                blocks.append('blocks new MES/ES signals in same direction')
            elif sym == 'QQQ':
                blocks.append('blocks new MNQ/NQ signals in same direction')
            position_detail.append({
                'symbol':    sym,
                'side':      side,
                'qty':       p.get('qty', '?'),
                'source':    src,
                'entry_ref': p.get('entry_ref', '?'),
                'opened':    p.get('timestamp', '?')[:16] if p.get('timestamp') else '?',
                'blocks':    blocks,
            })

        # Trades today
        trades_today = int(st.get('daily_trade_count', 0))
        max_trades   = int(cfg.get('max_trades_per_day', 5)) if cfg else 5
        if trades_today >= max_trades:
            blockers.append(f'Daily trade limit reached: {trades_today}/{max_trades}')
        else:
            conditions_met.append(f'Daily trade budget: {trades_today}/{max_trades} used')

        armed = auto_execute and paper and active_mode != 'disabled' and cfg is not None and not blockers

        # Conditions for the next trade to fire
        conditions_for_next = []
        for b in blockers:
            conditions_for_next.append(f'RESOLVE: {b}')
        if not blockers:
            conditions_for_next = [
                'Receive EXECUTION_READY alert with grade A or B',
                'MR2 must not be blocking the signal direction',
                'No same-ETF position already open in that direction',
                'Cooldown window must be clear',
            ]

        return {
            'armed':                   armed,
            'nova_auto_execute':       auto_execute,
            'paper_mode':              paper,
            'execution_mode':          active_mode,
            'risk_tier':               cfg.get('risk_tier', 'N/A') if cfg else 'N/A',
            'min_grade':               cfg.get('min_grade', 'B') if cfg else 'N/A',
            'positions':               position_detail,
            'open_count':              len(positions),
            'max_concurrent':          max_concurrent,
            'trades_today':            trades_today,
            'max_trades':              max_trades,
            'eod_lock':                st.get('eod_lock', False),
            'macro_lock':              st.get('macro_lock', False),
            'red_folder_lock':         st.get('red_folder_lock', False),
            'execution_lock':          st.get('execution_lock', False),
            'blockers_active':         blockers,
            'conditions_met':          conditions_met,
            'conditions_for_next_trade': conditions_for_next,
        }
    except Exception as exc:
        return {'error': str(exc)}


@app.get('/api/decision-chain')
async def decision_chain(
    symbol: str = '',
    grade: str = '',
    direction: str = '',
    limit: int = 20,
):
    """Recent DECISION_CHAIN entries from the execution trace. Filterable by symbol/grade/direction."""
    try:
        from services.execution_trace import get_decision_chains
        chains = get_decision_chains(limit=limit, symbol=symbol, direction=direction, grade=grade)
        return {'chains': chains, 'count': len(chains)}
    except Exception as exc:
        return {'error': str(exc)}


@app.get('/market-reality')
async def market_reality_endpoint():
    """Live market reality state. Returns V2 (fact-based) with V1 fields merged as fallback."""
    try:
        from engines.market_reality_v2 import load_market_reality_v2
        mr2 = load_market_reality_v2()
        if mr2 and mr2.get('state'):
            # Supplement with V1 fields any caller may still expect (weekly_structure)
            try:
                from engines.market_reality import load_market_reality
                mr1 = load_market_reality()
                mr2.setdefault('weekly_structure', mr1.get('weekly_structure', ''))
                mr2.setdefault('direction',         mr1.get('direction', ''))
                mr2.setdefault('severity',          mr1.get('severity', ''))
            except Exception:
                pass
            mr2['session'] = session_label()
            return mr2
    except Exception:
        pass
    try:
        from engines.market_reality import load_market_reality
        return load_market_reality()
    except Exception as exc:
        return {'error': str(exc), 'direction': 'UNKNOWN', 'severity': 'LOW'}


@app.get('/cross-market')
async def cross_market_endpoint():
    """Cross-market intelligence state — NQ/ES spread, DXY, yields, gold, BTC signals."""
    try:
        from engines.cross_market import load_cross_market
        return load_cross_market()
    except Exception as exc:
        return {'error': str(exc), 'cross_market_bias': 'UNKNOWN'}


@app.get('/market-structure')
async def market_structure_endpoint():
    """Market structure memory — overnight range, prior week levels, gap, monthly open."""
    try:
        from engines.market_structure import load_market_structure
        return load_market_structure()
    except Exception as exc:
        return {'error': str(exc), 'nq': {}, 'es': {}}


@app.get('/participation')
async def participation_endpoint():
    """Liquidity & participation intelligence — RVOL, session type, breadth, volume confirmation."""
    try:
        from engines.participation import load_participation
        return load_participation()
    except Exception as exc:
        return {'error': str(exc), 'session_type': 'UNKNOWN', 'participation_bias': 'UNKNOWN'}


@app.get('/liquidity')
async def liquidity_endpoint():
    """Liquidity intelligence — swept/untapped levels, nearest targets, primary draw."""
    try:
        from engines.liquidity import load_liquidity
        return load_liquidity()
    except Exception as exc:
        return {'error': str(exc), 'nq': {}, 'es': {}}


@app.get('/synthesis')
async def synthesis_endpoint():
    """Market synthesis — unified interpretation across all Level 1 intelligence engines."""
    try:
        from engines.synthesis import load_synthesis
        return load_synthesis()
    except Exception as exc:
        return {'error': str(exc), 'market_thesis': 'UNKNOWN', 'confidence': 'LOW'}


@app.get('/session-memory')
async def session_memory_endpoint():
    """Multi-session memory -- rolling narrative of what the market has been trying to accomplish."""
    try:
        from engines.session_memory import load_session_memory
        return load_session_memory()
    except Exception as exc:
        return {'error': str(exc), 'rolling_narrative': 'Session memory unavailable.', 'session_count': 0}


@app.post('/market-summary')
async def market_summary_endpoint():
    """Manual, user-triggered NOVA AI summary of existing stored market/news risk
    state (spec §14 commit #7). No request body -- input is built exclusively
    from approved stored data (load_risk_state()), never a live fetch, never a
    trading signal. Every call must originate from the visible button in the
    News tab; there is no automatic caller anywhere in the app."""
    import uuid as _uuid

    risk = load_risk_state()

    snapshot = (risk.get('market_snapshot') or {}).get('NQ')
    nq_snapshot = None
    if isinstance(snapshot, dict) and snapshot:
        nq_snapshot = {
            'last': snapshot.get('last'),
            'chg':  snapshot.get('chg'),
            'pct':  snapshot.get('pct'),
        }

    # Curated risk-state fields only -- never Journal, broker, Assistant, or
    # retired-strategy data. See intelligence/prompts/market_summary.py.
    input_data = {
        'macro_risk':            risk.get('macro_risk'),
        'headline_risk':         risk.get('headline_risk'),
        'market_news_risk':      risk.get('market_news_risk'),
        'active_warnings':       risk.get('active_warnings') or [],
        'next_event':            risk.get('next_event'),
        'event_phase':           risk.get('event_phase'),
        'last_headline':         risk.get('last_headline'),
        'headline_guidance':     risk.get('headline_guidance'),
        'headline_severity':     risk.get('headline_severity'),
        'last_market_headline':  risk.get('last_market_headline'),
        'last_market_guidance':  risk.get('last_market_guidance'),
        'last_market_severity':  risk.get('last_market_severity'),
        'nq_snapshot':           nq_snapshot,
    }

    try:
        response = request_intelligence('market_summary', input_data, user_id='pedro', request_id=str(_uuid.uuid4()))
    except Exception:
        # Prompt-build failure or an unexpected non-ProviderError adapter
        # failure -- never surface exception detail here.
        raise HTTPException(status_code=500, detail='Market summary failed.')

    if not response.success:
        if response.error_code == IntelligenceErrorCode.PROVIDER_NOT_CONFIGURED.value:
            return {'status': 'error', 'detail': response.user_message}
        raise HTTPException(status_code=500, detail=response.user_message)

    summary = (response.content or '').strip()
    return {'status': 'ok', 'summary': summary}


@app.get('/market/scan')
async def market_scan_endpoint():
    """Latest display-only scan plus independent budget/schedule status."""
    return get_market_scan_status()


@app.post('/market/scan/run')
async def market_scan_run_endpoint():
    """Manual paid scan; shares the scanner cap and has a 10-minute limiter."""
    current = get_market_scan_status()
    if current['status'] == 'not_configured':
        return current
    if not claim_market_scan_run():
        raise HTTPException(status_code=429, detail='Manual scan not available now: once per 10 minutes, and never using a scan the schedule still needs today.')
    await asyncio.to_thread(run_market_scan)
    return get_market_scan_status()


@app.get('/market/calendar')
async def market_calendar_endpoint(days: int = 7):
    """Cached official/Finnhub calendar; never performs network I/O inline."""
    return get_calendar_payload(days=max(1, min(days, 30)))


# ── MCP Snapshot query helpers ────────────────────────────────────────────────

def _read_mcp_snapshots_raw() -> list:
    """Load nova_mcp_snapshots.json, return [] on any failure."""
    try:
        from core.config import MCP_SNAPSHOTS_FILE
        import json as _j
        if not MCP_SNAPSHOTS_FILE.exists():
            return []
        raw = _j.loads(MCP_SNAPSHOTS_FILE.read_text(encoding='utf-8'))
        return raw if isinstance(raw, list) else []
    except Exception:
        return []


def _filter_snapshots(
    snaps: list,
    *,
    snapshot_type:      str  | None = None,
    symbol:             str  | None = None,
    parser_mode:        str  | None = None,
    parse_status:       str  | None = None,
    signal_type:        str  | None = None,
    setup_type:         str  | None = None,
    direction:          str  | None = None,
    is_execution_ready: bool | None = None,
    is_rejected:        bool | None = None,
    ticker_match:       bool | None = None,
    timeframe_match:    bool | None = None,
) -> list:
    """Apply optional AND-combined filters to a snapshot list."""
    r = snaps
    if snapshot_type      is not None: r = [s for s in r if s.get('snapshot_type')      == snapshot_type]
    if symbol             is not None: r = [s for s in r if s.get('symbol')             == symbol]
    if parser_mode        is not None: r = [s for s in r if s.get('parser_mode')        == parser_mode]
    if parse_status       is not None: r = [s for s in r if s.get('parse_status')       == parse_status]
    if signal_type        is not None: r = [s for s in r if s.get('signal_type')        == signal_type]
    if setup_type         is not None: r = [s for s in r if s.get('setup_type')         == setup_type]
    if direction          is not None: r = [s for s in r if s.get('direction')          == direction]
    if is_execution_ready is not None: r = [s for s in r if bool(s.get('is_execution_ready')) == is_execution_ready]
    if is_rejected        is not None: r = [s for s in r if bool(s.get('is_rejected'))        == is_rejected]
    if ticker_match       is not None: r = [s for s in r if s.get('ticker_match')       == ticker_match]
    if timeframe_match    is not None: r = [s for s in r if s.get('timeframe_match')    == timeframe_match]
    return r


def _decision_replay_summary(snap: dict) -> dict:
    """Compact replay format for a single decision snapshot."""
    h = snap.get('mcp_health') or {}
    return {
        'timestamp':          snap.get('timestamp'),
        'symbol':             snap.get('symbol'),
        'timeframe':          snap.get('timeframe'),
        'session':            snap.get('session'),
        'parser_mode':        snap.get('parser_mode'),
        'parse_status':       snap.get('parse_status'),
        'mcp_status':         h.get('status'),
        'mcp_confidence':     h.get('confidence'),
        'pre_signal':         snap.get('pre_signal'),
        'pre_setup':          snap.get('pre_setup'),
        'signal_type':        snap.get('signal_type'),
        'setup_type':         snap.get('setup_type'),
        'direction':          snap.get('direction'),
        'grade':              snap.get('grade'),
        'rationale':          snap.get('rationale'),
        'is_execution_ready': snap.get('is_execution_ready'),
        'is_heads_up':        snap.get('is_heads_up'),
        'is_no_trade':        snap.get('is_no_trade'),
        'is_rejected':        snap.get('is_rejected'),
        'rejection_reason':   snap.get('rejection_reason'),
        'ib_status':          snap.get('ib_status'),
        'orb_active':         snap.get('orb_active'),
        'pros_active':        snap.get('pros_active'),
        'peer_alignment':     snap.get('peer_alignment'),
        'draw_direction':     snap.get('draw_direction'),
    }


@app.get('/api/mcp-snapshots/latest')
async def mcp_snapshots_latest():
    """Most recent MCP snapshot (any type)."""
    snaps = _read_mcp_snapshots_raw()
    return snaps[-1] if snaps else {}


@app.get('/api/mcp-snapshots/decisions')
async def mcp_snapshots_decisions(limit: int = 50):
    """Last N decision snapshots (snapshot_type=decision)."""
    limit = max(1, min(limit, 500))
    snaps = _read_mcp_snapshots_raw()
    return _filter_snapshots(snaps, snapshot_type='decision')[-limit:]


@app.get('/api/mcp-snapshots')
async def mcp_snapshots_endpoint(
    limit:               int        = 50,
    snapshot_type:       str | None = None,
    symbol:              str | None = None,
    parser_mode:         str | None = None,
    parse_status:        str | None = None,
    signal_type:         str | None = None,
    setup_type:          str | None = None,
    direction:           str | None = None,
    is_execution_ready:  bool | None = None,
    is_rejected:         bool | None = None,
    ticker_match:        bool | None = None,
    timeframe_match:     bool | None = None,
):
    """Rolling MCP snapshots with optional AND-combined filters (last N, max 500)."""
    try:
        limit = max(1, min(limit, 500))
        snaps = _read_mcp_snapshots_raw()
        snaps = _filter_snapshots(
            snaps,
            snapshot_type=snapshot_type, symbol=symbol,
            parser_mode=parser_mode,     parse_status=parse_status,
            signal_type=signal_type,     setup_type=setup_type,
            direction=direction,         is_execution_ready=is_execution_ready,
            is_rejected=is_rejected,     ticker_match=ticker_match,
            timeframe_match=timeframe_match,
        )
        return snaps[-limit:]
    except Exception as exc:
        return {'error': str(exc), 'snapshots': []}


@app.get('/api/mcp-replay/decisions')
async def mcp_replay_decisions(limit: int = 50):
    """Compact replay summaries for the last N decision snapshots."""
    try:
        limit = max(1, min(limit, 500))
        snaps = _read_mcp_snapshots_raw()
        decisions = _filter_snapshots(snaps, snapshot_type='decision')
        return [_decision_replay_summary(s) for s in decisions[-limit:]]
    except Exception as exc:
        return {'error': str(exc), 'summaries': []}


@app.get('/api/mcp-replay/fingerprints')
async def mcp_replay_fingerprints(limit: int = 50):
    """Compact fingerprint records for the last N decision snapshots."""
    try:
        from engines.reasoning import _build_setup_fingerprint
        limit = max(1, min(limit, 500))
        snaps = _read_mcp_snapshots_raw()
        decisions = _filter_snapshots(snaps, snapshot_type='decision')
        out = []
        for s in decisions[-limit:]:
            fp = s.get('setup_fingerprint') or _build_setup_fingerprint(s)
            out.append({
                'timestamp':          s.get('timestamp'),
                'symbol':             s.get('symbol'),
                'setup_type':         s.get('setup_type'),
                'direction':          s.get('direction'),
                'signal_type':        s.get('signal_type'),
                'session':            s.get('session'),
                'fingerprint':        fp,
                'mcp_confidence':     (s.get('mcp_health') or {}).get('confidence'),
                'is_execution_ready': s.get('is_execution_ready'),
                'is_rejected':        s.get('is_rejected'),
            })
        return out
    except Exception as exc:
        return {'error': str(exc), 'fingerprints': []}


@app.get('/api/mcp-replay/similar')
async def mcp_replay_similar(
    limit:       int        = 10,
    symbol:      str | None = None,
    setup_type:  str | None = None,
    direction:   str | None = None,
    session:     str | None = None,
):
    """Find historical decision snapshots most similar to the latest one.

    Uses setup_fingerprint similarity scoring (0.0–1.0).
    Observability only — does not affect any execution or signal logic.
    """
    try:
        from engines.reasoning import _find_similar_setups, _similar_match_summary
        limit = max(1, min(limit, 100))
        all_snaps = _read_mcp_snapshots_raw()
        decisions = _filter_snapshots(
            all_snaps, snapshot_type='decision',
            symbol=symbol, setup_type=setup_type,
            direction=direction, session=session,
        )
        if not decisions:
            return {'current': None, 'matches': []}
        current = decisions[-1]
        matches = _find_similar_setups(current, decisions, limit=limit)
        return {
            'current': {
                'timestamp':   current.get('timestamp'),
                'symbol':      current.get('symbol'),
                'setup_type':  current.get('setup_type'),
                'signal_type': current.get('signal_type'),
                'direction':   current.get('direction'),
                'session':     current.get('session'),
            },
            'matches': [_similar_match_summary(m) for m in matches],
        }
    except Exception as exc:
        return {'error': str(exc), 'current': None, 'matches': []}


@app.get('/api/mcp-replay/outcomes')
async def mcp_replay_outcomes(limit: int = 50):
    """Compact outcome records for the last N decision snapshots.

    Links each snapshot to signal log / journal / execution trace entries.
    Read-only — no execution impact.
    """
    try:
        from engines.outcome_linker import (
            link_snapshot_to_outcome, outcome_summary,
            load_signal_log, load_journal, load_execution_trace,
        )
        limit       = max(1, min(limit, 500))
        all_snaps   = _read_mcp_snapshots_raw()
        decisions   = _filter_snapshots(all_snaps, snapshot_type='decision')
        signal_log  = await asyncio.to_thread(load_signal_log)
        journal     = await asyncio.to_thread(load_journal)
        trace       = await asyncio.to_thread(load_execution_trace)
        results     = []
        for snap in decisions[-limit:]:
            link = link_snapshot_to_outcome(snap, signal_log, journal, trace)
            results.append(outcome_summary(snap, link))
        return results
    except Exception as exc:
        return {'error': str(exc), 'outcomes': []}


@app.get('/api/mcp-replay/similar-with-outcomes')
async def mcp_replay_similar_with_outcomes(limit: int = 10):
    """Similar setups enriched with outcome links.

    Finds setups similar to the latest decision snapshot, then attempts to
    link each historical match to a known trade outcome.  Does NOT compute
    aggregate stats (win rate, avg R) — outcome data must be linked first.
    Read-only — no execution impact.
    """
    try:
        from engines.reasoning import _find_similar_setups, _similar_match_summary
        from engines.outcome_linker import (
            link_snapshot_to_outcome, load_signal_log, load_journal, load_execution_trace,
        )
        limit       = max(1, min(limit, 100))
        all_snaps   = _read_mcp_snapshots_raw()
        decisions   = _filter_snapshots(all_snaps, snapshot_type='decision')
        if not decisions:
            return {'current': None, 'matches': [], 'outcome_note': 'No decision snapshots available'}

        current    = decisions[-1]
        signal_log = await asyncio.to_thread(load_signal_log)
        journal    = await asyncio.to_thread(load_journal)
        trace      = await asyncio.to_thread(load_execution_trace)

        matches    = _find_similar_setups(current, decisions, limit=limit)
        enriched   = []
        for m in matches:
            base_summary = _similar_match_summary(m)
            snap = m.get('snapshot', {})
            link = link_snapshot_to_outcome(snap, signal_log, journal, trace)
            base_summary['trade_status']     = link.get('trade_status', 'UNKNOWN')
            base_summary['outcome']          = link.get('outcome', 'UNKNOWN')
            base_summary['match_confidence'] = link.get('match_confidence', 'NONE')
            base_summary['linked_signal_id'] = link.get('linked_signal_id', '')
            base_summary['outcome_note'] = (
                f"Outcome linked via {link['match_method']}"
                if link.get('match_method') != 'NONE'
                else 'No outcome linked — snapshot not yet matched to a trade'
            )
            enriched.append(base_summary)

        return {
            'current': {
                'timestamp':    current.get('timestamp'),
                'symbol':       current.get('symbol'),
                'setup_type':   current.get('setup_type'),
                'signal_type':  current.get('signal_type'),
                'direction':    current.get('direction'),
                'session':      current.get('session'),
                'decision_id':  current.get('decision_id'),
            },
            'matches': enriched,
            # No aggregate stats — outcome linking is in early stage.
            # Win rate / avg R will be computed once HIGH-confidence links accumulate.
        }
    except Exception as exc:
        return {'error': str(exc), 'current': None, 'matches': []}


@app.get('/api/mcp-replay/post-trade-reviews')
async def mcp_replay_post_trade_reviews(limit: int = 50):
    """Post-trade self-review records for the last N decision snapshots.

    Each compact record includes what NOVA saw, what she decided, what happened,
    a conclusion label (GOOD_READ_GOOD_DECISION / NO_TRADE_CORRECT / etc.),
    and a qualified lesson note.
    Read-only — no execution impact, no rule changes.
    """
    try:
        from engines.post_trade_review import build_post_trade_review, post_trade_review_compact
        from engines.outcome_linker import (
            link_snapshot_to_outcome, load_signal_log, load_journal, load_execution_trace,
        )
        limit      = max(1, min(limit, 500))
        all_snaps  = _read_mcp_snapshots_raw()
        decisions  = _filter_snapshots(all_snaps, snapshot_type='decision')
        signal_log = await asyncio.to_thread(load_signal_log)
        journal    = await asyncio.to_thread(load_journal)
        trace      = await asyncio.to_thread(load_execution_trace)
        results = []
        for snap in decisions[-limit:]:
            link   = link_snapshot_to_outcome(snap, signal_log, journal, trace)
            review = build_post_trade_review(snap, link)
            results.append(post_trade_review_compact(review))
        return results
    except Exception as exc:
        return {'error': str(exc), 'reviews': []}


@app.get('/api/mcp-replay/shadow')
async def mcp_replay_shadow(limit: int = 50):
    """Shadow engine comparison records for the last N decision snapshots.

    Each record shows native_shadow fields: IB/ORB/PROS computed independently
    by Python vs what the TradingView bridge reported.
    Observability only — no execution impact.
    """
    try:
        limit     = max(1, min(limit, 500))
        all_snaps = _read_mcp_snapshots_raw()
        decisions = _filter_snapshots(all_snaps, snapshot_type='decision')
        results   = []
        for snap in decisions[-limit:]:
            shadow = snap.get('native_shadow') or {}
            results.append({
                'decision_id':    snap.get('decision_id'),
                'timestamp':      snap.get('timestamp'),
                'symbol':         snap.get('symbol'),
                'session':        snap.get('session'),
                'native_shadow':  shadow,
                'overall_match':  shadow.get('overall_match', 'NO_DATA'),
            })
        return results
    except Exception as exc:
        return {'error': str(exc), 'records': []}


@app.get('/api/execution-safety/status')
async def execution_safety_status_endpoint():
    """Read-only snapshot of current execution safety state.

    Returns the latest status written by the periodic safety monitor (Phase 5).
    Falls back to a live computation if the status file is absent.
    Never modifies broker state.
    """
    try:
        return get_latest_safety_status()
    except Exception as exc:
        return {
            'checked_at':            None,
            'status':                'UNKNOWN_BROKER_STATE',
            'open_positions_count':  0,
            'open_orders_count':     0,
            'open_journal_count':    0,
            'protected_positions':   [],
            'unprotected_positions': [],
            'emergency_alerts':      [],
            'reconciliations':       [],
            'alerts_sent':           [],
            'alerts_suppressed_by_cooldown': [],
            'warnings':              [],
            'errors':                [str(exc)],
        }


@app.get('/api/prop-account/state')
async def prop_account_state_endpoint():
    """Read-only prop account state — balance, HWM, trailing drawdown, daily P&L.

    Returns the latest state written by the Phase 6 prop account monitor.
    Falls back to loading the state file directly if the live update fails.
    Never modifies broker state.
    """
    try:
        from services.prop_account_state import get_latest_prop_account_state
        return get_latest_prop_account_state()
    except Exception as exc:
        return {'prop_state_status': 'UNKNOWN_ACCOUNT_STATE', 'error': str(exc)}


@app.get('/api/prop-readiness/status')
async def prop_readiness_status_endpoint():
    """Prop readiness validation report — checks env vars, config, safety monitor, account state.

    Returns READY_FOR_DRY_RUN or NOT_READY with blockers and warnings.
    Never modifies broker state.
    """
    try:
        from services.prop_readiness import write_prop_readiness_report
        return write_prop_readiness_report()
    except Exception as exc:
        return {'readiness_status': 'NOT_READY', 'error': str(exc)}


@app.get('/api/mcp-health')
async def mcp_health_endpoint():
    """MCP health snapshot -- written locally by reasoning cycle, graceful fallback when no local monitor."""
    try:
        from core.config import MCP_HEALTH_FILE
        if MCP_HEALTH_FILE.exists():
            import json as _json
            return _json.loads(MCP_HEALTH_FILE.read_text())
        return {'status': 'UNKNOWN', 'confidence': 0, 'bridge_version': 0, 'bridge_v2_detected': False,
                'ticker': None, 'timeframe': None, 'session': None,
                'fields_present': 0, 'fields_missing': [], 'warnings': [], 'errors': [],
                '_written_at': None, 'error': 'no_local_monitor_data'}
    except Exception as exc:
        return {'status': 'UNKNOWN', 'confidence': 0, 'error': str(exc)}


@app.get('/morning-brief')
async def morning_brief_endpoint():
    """Compact structured morning brief -- thesis, draw, participation, macro, watch."""
    try:
        from engines.morning_brief import build_compact_brief
        return build_compact_brief()
    except Exception as exc:
        return {'error': str(exc), 'brief_text': 'Morning brief unavailable.'}


@app.get('/audit/execution')
async def execution_audit_endpoint():
    """Execution audit -- detect ghost trades and missing journal entries."""
    try:
        from services.audit import reconcile_execution_audit
        return await asyncio.to_thread(reconcile_execution_audit)
    except Exception as exc:
        return {'error': str(exc), 'clean': 0, 'reconstructed': 0, 'unresolved': 0}


# ── Execution engine ───────────────────────────────────────────

@app.get('/execution-status')
async def execution_status():
    if not _EXECUTION_AVAILABLE:
        return {'available': False, 'error': 'donna_execution not loaded'}
    status = await asyncio.to_thread(get_execution_status)
    return {'available': True, **status}


@app.get('/execution-gate')
async def execution_gate():
    return {
        'can_execute':       _donna_state.can_execute(),
        'trade_permission':  _donna_state.get('trade_permission'),
        'eod_lock':          _donna_state.get('eod_lock'),
        'macro_lock':        _donna_state.get('macro_lock'),
        'red_folder_lock':   _donna_state.get('red_folder_lock'),
        'risk_lockouts':     _donna_state.get('risk_lockouts'),
        'daily_trade_count': _donna_state.get('daily_trade_count'),
    }


@app.get('/execution/rejections')
async def execution_rejections(limit: int = 50):
    """Return recent signal rejections with full gate context for observability."""
    records = await asyncio.to_thread(get_rejections, min(limit, 200))
    by_code: dict = {}
    for r in records:
        code = r.get('rejection_code', 'UNKNOWN')
        by_code[code] = by_code.get(code, 0) + 1
    return {
        'total':    len(records),
        'by_code':  by_code,
        'records':  records,
    }


@app.get('/execution/trace')
async def execution_trace(limit: int = 100):
    """
    Full execution pipeline trace — every signal from webhook entry through
    verdict, gate checks, and broker response.

    Each entry has event_type:
      SIGNAL_RECEIVED — webhook received a payload
      VERDICT         — process_signal() completed (verdict + confidence)
      REJECTED        — signal blocked at a gate (includes full gate snapshot)
      EXECUTED        — broker order confirmed

    Query: ?limit=N (max 500)
    """
    try:
        from services.execution_trace import get_trace
        entries = await asyncio.to_thread(get_trace, min(limit, 500))
        by_type: dict = {}
        for e in entries:
            t = e.get('event_type', 'UNKNOWN')
            by_type[t] = by_type.get(t, 0) + 1
        return {
            'total':    len(entries),
            'by_type':  by_type,
            'entries':  entries,
        }
    except Exception as e:
        return {'total': 0, 'entries': [], 'error': str(e)}


@app.get('/reasoning/trace')
async def reasoning_trace(limit: int = 50):
    """
    Full reasoning intelligence snapshots — every Claude evaluation cycle.
    Each entry is self-contained: Pine state, price OTE, directional pressure,
    market memory, and Claude's decision captured together at decision time.

    Answers: "Why did NOVA think this?" / "Why was this blocked?" /
             "What differentiated good from bad trades?"

    Query: ?limit=N (max 300)
    """
    try:
        from services.execution_trace import get_reasoning_trace
        entries = await asyncio.to_thread(get_reasoning_trace, min(limit, 300))
        grades: dict = {}
        for e in entries:
            g = (e.get('claude') or {}).get('grade', 'N/A')
            grades[g] = grades.get(g, 0) + 1
        return {
            'total':   len(entries),
            'grades':  grades,
            'entries': entries,
        }
    except Exception as e:
        return {'total': 0, 'entries': [], 'error': str(e)}


@app.get('/api/feed')
async def nova_feed(
    limit:      int  = 50,
    offset:     int  = 0,
    event_type: str  = None,
    symbol:     str  = None,
    date:       str  = None,
    grade:      str  = None,
    subtype:    str  = None,
    alert_only: bool = False,
):
    """
    NOVA Intelligence Feed — merged chronological timeline.

    Merges signal evaluations, governance rejections, confirmed executions,
    and Market Reality state transitions into a single time-ordered feed.
    Each card is self-contained: strategy, MR2 state, DP state, draw context,
    and rationale are embedded directly — no external lookups needed.

    Filters (all optional, combinable):
      ?event_type=SIGNAL|EXECUTION|GOVERNANCE|MR2_CHANGE
      ?symbol=MES|MNQ
      ?date=YYYY-MM-DD
      ?grade=A|B|C|D
      ?subtype=HEADS_UP|EXECUTION_READY|BRIDGE_REJECTED|LONGS_BLOCKED|...
      ?alert_only=true   — only signal cards where an alert actually fired
      ?limit=N &offset=N — pagination
    """
    try:
        from services.feed import build_feed
        result = await asyncio.to_thread(
            build_feed,
            limit=min(limit, 500),
            offset=offset,
            event_type=event_type,
            symbol=symbol,
            date=date,
            grade=grade,
            subtype=subtype,
            alert_only=alert_only,
        )
        return result
    except Exception as e:
        return {'error': str(e), 'feed': [], 'total': 0}


@app.get('/api/feed/card/{source_id}')
async def nova_feed_card(source_id: str):
    """
    Single feed card detail by source_id.

    For SIGNAL cards with a reasoning_trace_id, returns the full reasoning
    snapshot under _reasoning_detail for complete intelligence audit.
    """
    try:
        from services.feed import get_feed_card
        card = await asyncio.to_thread(get_feed_card, source_id)
        if card is None:
            raise HTTPException(status_code=404, detail=f'Card not found: {source_id}')
        return card
    except HTTPException:
        raise
    except Exception as e:
        return {'error': str(e)}


@app.get('/api/feed/stats')
async def nova_feed_stats():
    """Aggregate statistics across the full feed."""
    try:
        from services.feed import get_feed_stats
        return await asyncio.to_thread(get_feed_stats)
    except Exception as e:
        return {'error': str(e)}


@app.get('/api/feed/health')
async def nova_feed_health():
    """
    Sync health: signal/reasoning/execution counts, newest timestamps, last ingest.
    Use this to diagnose whether an empty feed means no events or sync failure.
    """
    try:
        from services.feed import get_feed_health
        return await asyncio.to_thread(get_feed_health)
    except Exception as e:
        return {'error': str(e)}


@app.post('/api/feed/ingest')
async def nova_feed_ingest(request: Request):
    """
    Receive signal and/or reasoning entries pushed by the local intelligence monitor.
    Authenticated via X-Nova-Ingest-Secret header (shared secret).
    Body: { "signal": {...}, "reasoning": {...} }  — both fields are optional.
    """
    from core.config import NOVA_INGEST_SECRET
    if not NOVA_INGEST_SECRET:
        raise HTTPException(status_code=503, detail='Ingest not configured on this instance.')

    secret = request.headers.get('X-Nova-Ingest-Secret', '')
    if secret != NOVA_INGEST_SECRET:
        raise HTTPException(status_code=401, detail='Invalid ingest secret.')

    try:
        body = await request.json()
    except Exception:
        raise HTTPException(status_code=400, detail='Invalid JSON body.')

    signal_entry       = body.get('signal')
    reasoning_entry    = body.get('reasoning')
    execution_entry    = body.get('execution')
    intelligence_entry = body.get('intelligence')
    mcp_health_entry   = body.get('mcp_health')

    if not any([signal_entry, reasoning_entry, execution_entry, intelligence_entry, mcp_health_entry]):
        raise HTTPException(status_code=400, detail='Body must contain signal, reasoning, execution, intelligence, and/or mcp_health.')

    from services.feed import ingest_signal, ingest_reasoning, ingest_execution, ingest_intelligence

    signal_id        = ''
    reasoning_id     = ''
    execution_id     = ''
    intelligence_id  = ''

    if signal_entry and isinstance(signal_entry, dict):
        signal_id = await asyncio.to_thread(ingest_signal, signal_entry)

    if reasoning_entry and isinstance(reasoning_entry, dict):
        reasoning_id = await asyncio.to_thread(ingest_reasoning, reasoning_entry)

    if execution_entry and isinstance(execution_entry, dict):
        execution_id = await asyncio.to_thread(ingest_execution, execution_entry)

    if intelligence_entry and isinstance(intelligence_entry, dict):
        intelligence_id = await asyncio.to_thread(ingest_intelligence, intelligence_entry)

    if mcp_health_entry and isinstance(mcp_health_entry, dict):
        from core.config import MCP_HEALTH_FILE
        import json as _json
        await asyncio.to_thread(
            lambda: MCP_HEALTH_FILE.write_text(_json.dumps(mcp_health_entry, indent=2))
        )

    return {
        'ok':               True,
        'signal_id':        signal_id,
        'reasoning_id':     reasoning_id,
        'execution_id':     execution_id,
        'intelligence_id':  intelligence_id,
    }


@app.post('/api/test/purge')
async def purge_test_events(request: Request):
    """
    Remove specific event IDs from all feed log files. Test cleanup only.
    Authenticated via X-Nova-Ingest-Secret.
    Body: { "ids": ["id1", "id2", ...] }
    """
    from core.config import NOVA_INGEST_SECRET, INTELLIGENCE_LOG_FILE, SIGNAL_LOG_FILE, TRACE_FILE
    secret = request.headers.get('X-Nova-Ingest-Secret', '')
    if secret != NOVA_INGEST_SECRET:
        raise HTTPException(status_code=401, detail='Invalid ingest secret.')
    try:
        body = await request.json()
    except Exception:
        raise HTTPException(status_code=400, detail='Invalid JSON body.')
    ids_to_remove = set(body.get('ids', []))
    if not ids_to_remove:
        return {'ok': True, 'removed': {}}
    removed: dict = {}
    for name, path in [
        ('intelligence', INTELLIGENCE_LOG_FILE),
        ('signal',       SIGNAL_LOG_FILE),
        ('execution',    TRACE_FILE),
    ]:
        try:
            if not path.exists():
                continue
            import json as _json
            data = _json.loads(path.read_text(encoding='utf-8'))
            if not isinstance(data, list):
                continue
            before = len(data)
            data = [e for e in data if e.get('id') not in ids_to_remove]
            if len(data) != before:
                path.write_text(_json.dumps(data, indent=2, default=str), encoding='utf-8')
            removed[name] = before - len(data)
        except Exception as exc:
            removed[name] = f'error: {exc}'
    return {'ok': True, 'removed': removed}


@app.get('/orchestration-status')
async def orchestration_status():
    from datetime import datetime, timezone
    s   = _donna_state.get_state()
    now = datetime.now(timezone.utc)

    def mins_remaining(iso_str):
        if not iso_str:
            return None
        try:
            dt = datetime.strptime(iso_str, '%Y-%m-%dT%H:%M:%SZ').replace(tzinfo=timezone.utc)
            r  = (dt - now).total_seconds() / 60
            return round(max(r, 0), 1)
        except Exception:
            return None

    def thesis_age(iso_str):
        if not iso_str:
            return None
        try:
            dt = datetime.fromisoformat(iso_str.replace('Z', '+00:00'))
            return round((now - dt).total_seconds() / 60, 1)
        except Exception:
            return None

    spy_until  = s.get('spy_cooldown_until')
    qqq_until  = s.get('qqq_cooldown_until')
    thesis_set = s.get('thesis_set_at')

    live_exposure = []
    try:
        live_exposure = await asyncio.to_thread(get_positions)
    except Exception:
        pass

    blocked_today = s.get('blocked_signals_today', [])
    return {
        'active_thesis':                  s.get('active_thesis', 'NEUTRAL'),
        'thesis_direction':               s.get('thesis_direction'),
        'thesis_set_at':                  thesis_set,
        'thesis_age_minutes':             thesis_age(thesis_set),
        'spy_cooldown_until':             spy_until,
        'qqq_cooldown_until':             qqq_until,
        'spy_cooldown_remaining_minutes': mins_remaining(spy_until),
        'qqq_cooldown_remaining_minutes': mins_remaining(qqq_until),
        'blocked_signals_today':          blocked_today,
        'last_block_reason':              blocked_today[-1].get('block_reason') if blocked_today else None,
        'open_positions':                 s.get('open_positions', []),
        'live_alpaca_exposure':           live_exposure,
        'can_execute':                    _donna_state.can_execute(),
        'trade_permission':               s.get('trade_permission', True),
        'macro_lock':                     s.get('macro_lock', False),
        'red_folder_lock':                s.get('red_folder_lock', False),
    }


@app.get('/analytics-summary')
async def analytics_summary():
    return await asyncio.to_thread(compute_analytics)

@app.get('/analytics/validate')
async def analytics_validate():
    """Re-derive outcome and pnl for every closed trade. Returns integrity report."""
    from core.state import load_journal
    def _run():
        closed  = [t for t in load_journal() if t.get('outcome') in ('WIN', 'LOSS', 'BREAKEVEN')]
        results = []
        for t in closed:
            v = validate_trade(t)
            results.append({
                'signal_id':        t.get('signal_id', ''),
                'ticker':           t.get('ticker', ''),
                'trade_date':       t.get('trade_date', ''),
                'direction':        t.get('direction', ''),
                'entry_price':      t.get('entry_price'),
                'exit_price':       t.get('exit_price'),
                'size':             t.get('size'),
                **v,
            })
        valid   = [r for r in results if r.get('valid')]
        invalid = [r for r in results if not r.get('valid')]
        return {
            'total_closed': len(closed),
            'valid':        len(valid),
            'invalid':      len(invalid),
            'trades':       results,
        }
    return await asyncio.to_thread(_run)


@app.post('/execution/macro-lock')
async def execution_macro_lock(request: Request):
    """Set or clear the macro lock. Body: {"active": bool, "reason": str}"""
    if not _EXECUTION_AVAILABLE:
        raise HTTPException(status_code=503, detail='execution not loaded')
    body   = await request.json()
    active = bool(body.get('active', False))
    reason = str(body.get('reason', '')).strip()
    await asyncio.to_thread(set_macro_lock, active, reason)
    return {'status': 'ok', 'macro_lock': active, 'reason': reason}

@app.post('/execution/red-folder-lock')
async def execution_red_folder_lock(request: Request):
    """Set or clear the red folder lock. Body: {"active": bool, "reason": str}"""
    if not _EXECUTION_AVAILABLE:
        raise HTTPException(status_code=503, detail='execution not loaded')
    body   = await request.json()
    active = bool(body.get('active', False))
    reason = str(body.get('reason', '')).strip()
    await asyncio.to_thread(set_red_folder_lock, active, reason)
    return {'status': 'ok', 'red_folder_lock': active, 'reason': reason}


@app.post('/execution/trade-permission')
async def execution_trade_permission(request: Request):
    """Enable or disable trade permission. Body: {"active": bool, "reason": str}"""
    if not _EXECUTION_AVAILABLE:
        raise HTTPException(status_code=503, detail='execution not loaded')
    body   = await request.json()
    active = bool(body.get('active', True))
    reason = str(body.get('reason', 'manual')).strip()
    if active:
        await asyncio.to_thread(enable_trade_permission)
    else:
        await asyncio.to_thread(disable_trade_permission, reason)
    return {'status': 'ok', 'trade_permission': active}


@app.post('/execution/close')
async def execution_close(request: Request):
    body   = await request.json()
    symbol = str(body.get('symbol', '')).strip().upper()
    if not symbol:
        raise HTTPException(status_code=400, detail='symbol is required')
    return await asyncio.to_thread(close_position, symbol)


@app.post('/execution/close-all')
async def execution_close_all():
    return await asyncio.to_thread(close_all_positions)


@app.get('/execution/positions')
async def execution_positions_endpoint():
    """
    Live Alpaca positions cleaned for UI display, plus account summary.

    Broker reality first: every position Alpaca reports is included
    regardless of whether NOVA's journal knows about it. journal_matched
    is false for a broker position with no matching OPEN autonomous journal
    entry -- the same gap the QQQ orphan position exposed -- so the UI can
    surface it instead of leaving it invisible.
    """
    positions_raw = await asyncio.to_thread(get_positions) if _EXECUTION_AVAILABLE else []
    account_raw   = await asyncio.to_thread(get_account)   if _EXECUTION_AVAILABLE else {}
    positions = []
    for p in (positions_raw or []):
        qty      = float(p.get('qty') or 0)
        mval     = float(p.get('market_value') or 0)
        side_raw = str(p.get('side', '')).upper()
        side     = 'SHORT' if 'SHORT' in side_raw else 'LONG'
        cur_price = round(abs(mval) / abs(qty), 4) if qty != 0 else None
        symbol    = p.get('symbol', '')
        matched   = await asyncio.to_thread(has_open_journal_match, symbol) if _EXECUTION_AVAILABLE else False
        positions.append({
            'symbol':         symbol,
            'side':           side,
            'qty':            int(abs(qty)),
            'entry_price':    round(float(p.get('avg_entry') or 0), 4),
            'current_price':  cur_price,
            'unrealized_pnl': round(float(p.get('unrealized_pnl') or 0), 2),
            'status':         'OPEN',
            'journal_matched': matched,
            'warning': (
                None if matched else
                'Broker position detected with no matching NOVA journal entry.'
            ),
        })
    acct = {}
    if account_raw:
        acct = {
            'equity':       round(float(account_raw.get('equity')       or 0), 2),
            'pnl_today':    round(float(account_raw.get('pnl_today')    or 0), 2),
            'buying_power': round(float(account_raw.get('buying_power') or 0), 2),
            'available':    account_raw.get('available', False),
        }
    return {'positions': positions, 'account': acct}


@app.post('/execution/cancel-orders')
async def execution_cancel_orders():
    """Cancel all open orders on Alpaca without closing positions."""
    if not _EXECUTION_AVAILABLE:
        raise HTTPException(status_code=503, detail='execution not loaded')
    return await asyncio.to_thread(cancel_all_orders)


# Legacy trading-configuration write routes.
#
# Both of the routes below persist configuration belonging to the retired
# trading subsystem. Neither carried a kill-switch check, so with
# NOVA_TRADING_SUBSYSTEM_ENABLED false it was still possible to durably write
# execution_mode='live_personal' and loosen every governance parameter --
# a change that would take effect the moment the switch were flipped.
#
# They are now gated by the same flag as every broker-write entry point in
# services/execution.py, and they refuse BEFORE reading or writing any state,
# so a blocked request cannot mutate memory or any file. The kill switch is
# checked independently of the validation below: validation never re-enables
# anything, and the broker-write guards in services/execution.py are
# untouched by either route.
_EXECUTION_MODES = ('paper', 'paper_validation', 'autonomous_test', 'prop_firm', 'live_personal')
_MIN_GRADES = ('A+', 'A', 'B', 'C')
_EXECUTION_SETTINGS_FIELDS = frozenset(
    {'execution_mode', 'min_grade', 'max_trades_per_day', 'cooldown_minutes'})
_RISK_SETTINGS_FIELDS = frozenset({'account_size', 'risk_pct'})


def _trading_disabled_payload(action: str) -> dict:
    """The established refusal contract, mirroring services/execution.py."""
    return {
        'status': 'TRADING_SUBSYSTEM_DISABLED',
        'action': action,
        'reason': 'NOVA_TRADING_SUBSYSTEM_ENABLED is false — trading subsystem retired pending rebuild approval',
    }


def _require_finite(name: str, raw, lo: float, hi: float) -> float:
    """Reject NaN/Infinity, non-numeric input, and out-of-range values.

    bool is excluded explicitly: it is a subclass of int, so True would
    otherwise pass as 1.
    """
    if isinstance(raw, bool) or not isinstance(raw, (int, float, str)):
        raise HTTPException(status_code=400, detail=f'{name} must be a number')
    try:
        value = float(raw)
    except (TypeError, ValueError):
        raise HTTPException(status_code=400, detail=f'{name} must be a number')
    if value != value or value in (float('inf'), float('-inf')):
        raise HTTPException(status_code=400, detail=f'{name} must be finite')
    if not (lo <= value <= hi):
        raise HTTPException(status_code=400, detail=f'{name} must be between {lo} and {hi}')
    return value


def _reject_unknown_fields(body: dict, allowed: frozenset, label: str) -> None:
    unknown = sorted(k for k in body if k not in allowed)
    if unknown:
        raise HTTPException(status_code=400, detail=f'unknown {label} field(s): {", ".join(unknown)}')


@app.post('/execution/settings')
async def execution_settings_update(request: Request):
    """Update execution mode and active profile parameters.

    Refuses outright while the trading subsystem is disabled, and reads no
    state before refusing, so a blocked call cannot mutate anything.
    """
    if not NOVA_TRADING_SUBSYSTEM_ENABLED:
        return _trading_disabled_payload('execution_settings_update')

    body = await request.json()
    if not isinstance(body, dict):
        raise HTTPException(status_code=400, detail='body must be an object')
    _reject_unknown_fields(body, _EXECUTION_SETTINGS_FIELDS, 'execution settings')

    # Validate everything BEFORE touching stored state. An invalid value is
    # rejected outright -- previously it was silently discarded and the route
    # still answered status:"ok", so a caller could not tell the write had
    # been dropped.
    new_mode = None
    if 'execution_mode' in body:
        new_mode = str(body['execution_mode']).strip()
        if new_mode not in _EXECUTION_MODES:
            raise HTTPException(
                status_code=400,
                detail=f'execution_mode must be one of: {", ".join(_EXECUTION_MODES)}')

    new_grade = None
    if 'min_grade' in body:
        new_grade = str(body['min_grade']).strip().upper()
        if new_grade not in _MIN_GRADES:
            raise HTTPException(
                status_code=400, detail=f'min_grade must be one of: {", ".join(_MIN_GRADES)}')

    new_max = None
    if 'max_trades_per_day' in body:
        new_max = int(_require_finite('max_trades_per_day', body['max_trades_per_day'], 1, 50))

    new_cooldown = None
    if 'cooldown_minutes' in body:
        new_cooldown = int(_require_finite('cooldown_minutes', body['cooldown_minutes'], 0, 1440))

    settings = load_settings()
    if new_mode is not None:
        settings['execution_mode'] = new_mode

    active_mode = settings.get('execution_mode', 'paper_validation')
    profiles = settings.get('execution_profiles', {})
    profile = dict(profiles.get(active_mode, {}))
    if new_grade is not None:
        profile['min_grade'] = new_grade
    if new_max is not None:
        profile['max_trades_per_day'] = new_max
    if new_cooldown is not None:
        profile['trade_cooldown_minutes'] = new_cooldown

    profiles[active_mode] = profile
    settings['execution_profiles'] = profiles
    write_json_file(SETTINGS_FILE, settings)

    # Success is reported only after the intended state is read back from disk
    # and matches, so a failed write can never be announced as 'ok'.
    stored = load_settings()
    stored_profile = (stored.get('execution_profiles') or {}).get(
        stored.get('execution_mode', ''), {})
    if stored.get('execution_mode') != settings['execution_mode'] or stored_profile != profile:
        raise HTTPException(status_code=500, detail='settings did not persist')

    return {'status': 'ok', 'execution_mode': stored['execution_mode'], 'profile': stored_profile}


@app.get('/close-all')
async def close_all_eod_manual():
    """Manually trigger EOD close of all open positions immediately."""
    if not _EXECUTION_AVAILABLE:
        return {'status': 'unavailable', 'error': 'execution not loaded'}
    if not NOVA_TRADING_SUBSYSTEM_ENABLED:
        return {'status': 'TRADING_SUBSYSTEM_DISABLED', 'positions_closed': 0}
    n = await asyncio.to_thread(close_all_positions_eod)
    return {'status': 'ok', 'positions_closed': n}


@app.get('/system-check')
async def system_check():
    """Return connection and daily-state status for all DONNA subsystems."""
    from core.config import TELEGRAM_BOT_TOKEN, FINNHUB_API_KEY
    from core.state import load_macro_events

    # Alpaca
    alpaca_connected = False
    if _EXECUTION_AVAILABLE:
        try:
            acct = await asyncio.to_thread(get_account)
            alpaca_connected = bool(acct.get('available'))
        except Exception:
            pass

    # Open positions count
    open_pos = 0
    if _EXECUTION_AVAILABLE:
        try:
            open_pos = len(await asyncio.to_thread(get_positions))
        except Exception:
            pass

    # Execution state
    exec_state: dict = {}
    if _EXECUTION_AVAILABLE:
        try:
            exec_state = await asyncio.to_thread(get_execution_status)
        except Exception:
            pass

    # Calendar: last fetch time from macro events file
    last_calendar_fetch: str | None = None
    try:
        macro = load_macro_events()
        last_calendar_fetch = macro.get('fetched_at') or macro.get('last_updated')
    except Exception:
        pass

    ny = now_ny()
    m  = ny.hour * 60 + ny.minute
    eod_close_window = ny.weekday() < 5 and m >= 15 * 60 + 45 and m < 16 * 60 + 30

    from services.execution import BROKER_MODE as _BROKER_MODE
    return {
        'alpaca_connected':      alpaca_connected,
        'finnhub_connected':     bool(FINNHUB_API_KEY),
        'telegram_connected':    bool(TELEGRAM_BOT_TOKEN),
        'daily_trades_taken':    exec_state.get('daily_trades_taken', 0),
        'first_trade_outcome':   exec_state.get('first_trade_outcome', ''),
        'cumulative_risk_today': exec_state.get('cumulative_risk_today', 0.0),
        'open_positions':        open_pos,
        'eod_close_scheduled':   _EXECUTION_AVAILABLE,
        'eod_close_window_now':  eod_close_window,
        'last_calendar_fetch':   last_calendar_fetch,
        'broker_mode':           _BROKER_MODE if _EXECUTION_AVAILABLE else 'unavailable',
    }


# ── Morning brief ──────────────────────────────────────────────

@app.get('/send-morning-brief')
async def manual_morning_brief():
    """AI-generated Morning Brief is deferred per NOVA Intelligence V1 spec §4 --
    disconnected from active runtime. Never calls send_morning_brief()."""
    return {'status': 'MORNING_BRIEF_DISABLED'}


# ── Alert engine ────────────────────────────────────────────────

@app.post('/nova-alert')
async def nova_alert(request: Request):
    """Deliver a NOVA intelligence alert to Discord and Telegram.

    Body (JSON):
      alert_type   : HEADS_UP | EXECUTION_READY | INVALIDATION | NO_TRADE
      symbol       : "ES" | "MES"
      setup_type   : "PROS_LONG" | "ORB_E1_SHORT" | etc.
      direction    : "LONG" | "SHORT" | "N/A"
      priority     : "critical" | "high" | "standard"  (optional)
      session_quality, ib_draw, daily_bias, htf_4h_bias, grade (optional)
      entry_zone, stop, tp1, rr  (optional — execution alerts)
      timeframe, time_to_close, watch_time  (optional — heads-up)
      reason, action, notes  (optional)
      screenshot   : true | false  (optional, default true)
    """
    if not _ALERT_ENGINE_AVAILABLE:
        raise HTTPException(status_code=503, detail='Alert engine not available')
    try:
        body = await request.json()
    except Exception:
        raise HTTPException(status_code=400, detail='Invalid JSON body')

    with_screenshot = body.pop('screenshot', True)
    try:
        data = AlertData(**{k: v for k, v in body.items() if k in AlertData.__dataclass_fields__})
    except Exception as e:
        raise HTTPException(status_code=422, detail=f'Invalid alert data: {e}')

    result = await asyncio.to_thread(deliver_alert, data, with_screenshot)
    return result


@app.get('/alert-status')
async def alert_status():
    """Return current alert governance state."""
    if not _ALERT_ENGINE_AVAILABLE:
        return {'available': False}
    return get_alert_status()


@app.get('/macro-status')
async def macro_status():
    """Return macro Discord feed state — delivered events, VIX, phase, channel health."""
    if not _MACRO_DISCORD_AVAILABLE:
        return {'available': False}
    from delivery.macro_discord import get_macro_discord_status
    return get_macro_discord_status()


@app.post('/nova-alert/test')
async def nova_alert_test():
    """Send a test heads-up alert to verify delivery pipeline."""
    if not _ALERT_ENGINE_AVAILABLE:
        raise HTTPException(status_code=503, detail='Alert engine not available')
    data = AlertData(
        alert_type=HEADS_UP,
        symbol='ES',
        setup_type='PROS_LONG',
        direction='LONG',
        priority='standard',
        session='NY_OPEN',
        session_quality='A',
        ib_draw='IB HIGH',
        daily_bias='BULLISH',
        htf_4h_bias='BULLISH',
        grade='A',
        timeframe='30M PROS',
        time_to_close='3 min to close',
        watch_time='Watch for confirmation at 10:00 AM ET',
        notes='TEST ALERT — delivery pipeline verification',
    )
    result = await asyncio.to_thread(deliver_alert, data, False)
    return result


# ── Webhook / SSE ──────────────────────────────────────────────

@app.post('/webhook')
async def webhook(request: Request):
    body = await request.body()
    text = body.decode('utf-8', errors='ignore').strip()
    if not text:
        raise HTTPException(status_code=400, detail='Empty body')
    # NOVA Companion's TradingView alert text ('NOVA · IFVG long 1m ...'), not a bot signal: it goes to NOVA
    # Pocket as a notification and never reaches the signal / execution path below (2026-12-15: TradingView kept
    # this saved webhook address on Pedro's alert).
    if text.startswith('NOVA'):
        from services import tv_alerts
        return tv_alerts.receive(text[:tv_alerts.MAX_BYTES])
    try:
        payload = json.loads(text)
    except Exception:
        raise HTTPException(status_code=400, detail=f'Webhook body is not valid JSON. Received: {text[:200]}')

    # ── execution trace: SIGNAL_RECEIVED ──────────────────────
    try:
        from services.execution_trace import log_execution_event as _log_ev
        _log_ev('SIGNAL_RECEIVED', {
            'strategy_family': str(payload.get('strategy_family', '')).upper(),
            'setup_type':      str(payload.get('setup_type', '')).upper(),
            'ticker':          str(payload.get('ticker', '')).upper(),
            'instrument':      str(payload.get('instrument', '')).upper(),
            'signal':          str(payload.get('signal', '')).upper(),
            'session':         str(payload.get('session', '')),
            'score':           str(payload.get('score', '')),
        }, {
            'price':       payload.get('price', ''),
            'timeframe':   payload.get('timeframe', ''),
            'tier':        payload.get('tier', ''),
            'trap_risk':   payload.get('trap_risk', 'false'),
            'signal_reason': payload.get('signal_reason', ''),
        })
    except Exception:
        pass

    result = process_signal(payload)
    if result.get('status') != 'ok':
        raise HTTPException(status_code=500, detail=result.get('error', 'Signal processing failed'))

    # ── Governance gate: enforce strategy, instrument, grade, and daily trade
    # limit BEFORE calling execute_signal() at all. This is the public,
    # internet-facing entry point -- it must never rely solely on what's
    # inside execute_signal() to keep a disallowed signal off the broker.
    # execute_signal() enforces the exact same check internally too (the
    # backstop for every other caller), so this can never be the only gate.
    _sig_data = result['data']
    _gate = await asyncio.to_thread(
        check_execution_governance,
        _sig_data, result.get('parsed', {}), _sig_data.get('instrument', ''),
    )

    execution: dict = {}
    if not _gate['allowed']:
        await asyncio.to_thread(
            log_governance_rejection, _gate['code'], _gate['reason'], _sig_data, result.get('parsed', {}),
        )
        execution = {'status': 'skipped', 'reason': _gate['reason'], 'code': _gate['code']}
    elif _EXECUTION_AVAILABLE:
        try:
            execution = await asyncio.to_thread(execute_signal, result)
        except Exception as e:
            execution = {'status': 'error', 'reason': str(e)}

    if execution.get('status') == 'executed':
        try:
            _sig        = result['data']
            _parsed     = result['parsed']
            _snap       = load_risk_state()
            _harvey     = build_harvey_payload()
            _signal_dir = str(_sig.get('signal', '')).upper()
            _direction  = 'LONG' if _signal_dir in ('LONG', 'BUY') else 'SHORT'
            _auto_trade = {
                'signal_id':       _sig.get('signal_id', ''),
                'strategy_family': _sig.get('strategy_family', 'UNKNOWN'),
                'setup_type':      _sig.get('setup_type', ''),
                'ticker':          _sig.get('ticker', ''),
                'direction':       _direction,
                'entry_price':     execution.get('entry_ref'),
                'exit_price':      None,
                'size':            execution.get('shares', 1),
                'realized_pnl':    None,
                'pnl':             None,
                'outcome':         'OPEN',
                'session':         session_label(),
                'trade_date':      datetime.now(NY_TZ).strftime('%Y-%m-%d'),
                'timestamp':       utc_now_iso(),
                'active_regime':   _harvey.get('regime', {}).get('regime', _snap.get('market_regime', 'UNKNOWN')),
                'score':           _sig.get('score', ''),
                'confidence':      _parsed.get('confidence', ''),
                'trap_risk':       _sig.get('trap_risk', 'false'),
                'macro_risk':      _snap.get('macro_risk', 'medium'),
                'bias_score':      _harvey.get('bias_score', 50),
                'harvey_verdict':  _harvey.get('verdict', 'WAIT'),
                'timeframe':       _sig.get('timeframe', ''),
                'tier':            _sig.get('tier', ''),
                'ict_step':        _sig.get('ict_step', ''),
                'kill_zone':       _sig.get('kill_zone', ''),
                'notes':           'auto-logged on execution',
                'source':          'NOVA_AUTO',
                'order_id':        execution.get('order_id', ''),
            }
            _trades = load_journal()
            _trades.append(_auto_trade)
            save_journal(_trades)
        except Exception as _je:
            print(f'[webhook] auto-journal error: {_je}')

    if _sse_clients:
        evt = json.dumps({
            'type':            'signal',
            'ticker':          result['data'].get('ticker', ''),
            'signal':          result['data'].get('signal', ''),
            'grade':           result['parsed'].get('grade', ''),
            'direction':       result['data'].get('direction', ''),
            'strategy_family': result['data'].get('strategy_family', ''),
            'setup_type':      result['data'].get('setup_type', ''),
            'verdict':         result['parsed'].get('verdict', ''),
            'confidence':      result['parsed'].get('confidence', ''),
            'summary':         result['parsed'].get('summary', ''),
        })
        for q in list(_sse_clients):
            try:
                q.put_nowait(evt)
            except Exception:
                pass
    return {**result, 'execution': execution}


@app.get('/stream')
async def stream():
    queue: asyncio.Queue = asyncio.Queue()
    _sse_clients.append(queue)

    async def event_generator():
        try:
            yield 'data: {"type":"connected"}\n\n'
            while True:
                try:
                    data = await asyncio.wait_for(queue.get(), timeout=25)
                    yield f'data: {data}\n\n'
                except asyncio.TimeoutError:
                    yield ': ping\n\n'
        finally:
            try:
                _sse_clients.remove(queue)
            except ValueError:
                pass

    return StreamingResponse(
        event_generator(),
        media_type='text/event-stream',
        headers={'Cache-Control': 'no-cache', 'X-Accel-Buffering': 'no'},
    )


# ── Assistant ──────────────────────────────────────────────────

@app.get('/assistant-data')
async def assistant_data():
    return load_assistant_state()


@app.post('/assistant/set-focus')
async def assistant_set_focus(request: Request):
    body  = await request.json()
    value = str(body.get('daily_focus', '')).strip()
    if not value:
        raise HTTPException(status_code=400, detail='daily_focus is required')
    state = load_assistant_state()
    state['daily_focus'] = value
    save_assistant_state(state)
    return {'status': 'ok', 'assistant': state}


@app.post('/assistant/add-task')
async def assistant_add_task(request: Request):
    body  = await request.json()
    value = str(body.get('task', '')).strip()
    if not value:
        raise HTTPException(status_code=400, detail='task is required')
    state = load_assistant_state()
    state['tasks'].append(value)
    state['tasks'] = state['tasks'][:20]
    save_assistant_state(state)
    return {'status': 'ok', 'assistant': state}


@app.post('/assistant/delete-task')
async def assistant_delete_task(request: Request):
    body = await request.json()
    try:
        index = int(body.get('index'))
    except Exception:
        raise HTTPException(status_code=400, detail='index must be integer')
    state = load_assistant_state()
    if index < 0 or index >= len(state['tasks']):
        raise HTTPException(status_code=400, detail='invalid task index')
    state['tasks'].pop(index)
    save_assistant_state(state)
    return {'status': 'ok', 'assistant': state}


@app.post('/assistant/add-reminder')
async def assistant_add_reminder(request: Request):
    body  = await request.json()
    value = str(body.get('reminder', '')).strip()
    if not value:
        raise HTTPException(status_code=400, detail='reminder is required')
    state = load_assistant_state()
    state['reminders'].append(value)
    state['reminders'] = state['reminders'][:20]
    save_assistant_state(state)
    return {'status': 'ok', 'assistant': state}


@app.post('/assistant/delete-reminder')
async def assistant_delete_reminder(request: Request):
    body = await request.json()
    try:
        index = int(body.get('index'))
    except Exception:
        raise HTTPException(status_code=400, detail='index must be integer')
    state = load_assistant_state()
    if index < 0 or index >= len(state['reminders']):
        raise HTTPException(status_code=400, detail='invalid reminder index')
    state['reminders'].pop(index)
    save_assistant_state(state)
    return {'status': 'ok', 'assistant': state}


@app.post('/assistant/clear-tasks')
async def assistant_clear_tasks():
    state = load_assistant_state()
    state['tasks'] = []
    save_assistant_state(state)
    return {'status': 'ok', 'assistant': state}


@app.post('/assistant/clear-reminders')
async def assistant_clear_reminders():
    state = load_assistant_state()
    state['reminders'] = []
    save_assistant_state(state)
    return {'status': 'ok', 'assistant': state}


_MAX_VOICE_BYTES = 10 * 1024 * 1024
_VOICE_MIME_TYPES = {
    'audio/aac', 'audio/mp4', 'audio/mpeg', 'audio/ogg',
    'audio/wav', 'audio/webm', 'audio/x-wav', 'application/ogg', 'video/webm',
}


@app.post('/assistant/transcribe')
async def assistant_transcribe(request: Request):
    """Transcribe one multipart ``audio`` part, held in memory only."""
    from email.parser import BytesParser
    from email.policy import default

    content_type = request.headers.get('content-type', '')
    if not content_type.lower().startswith('multipart/form-data'):
        raise HTTPException(status_code=400, detail='audio is required')

    chunks = []
    total = 0
    async for chunk in request.stream():
        total += len(chunk)
        if total > _MAX_VOICE_BYTES + 65536:
            raise HTTPException(status_code=413, detail='audio is too large')
        chunks.append(chunk)

    message = BytesParser(policy=default).parsebytes(
        b'Content-Type: ' + content_type.encode('latin-1') +
        b'\r\nMIME-Version: 1.0\r\n\r\n' + b''.join(chunks)
    )
    audio_part = next((
        part for part in message.iter_parts()
        if part.get_content_disposition() == 'form-data'
        and part.get_param('name', header='content-disposition') == 'audio'
    ), None)
    audio = audio_part.get_payload(decode=True) if audio_part is not None else None
    if not audio:
        raise HTTPException(status_code=400, detail='audio is required')
    if len(audio) > _MAX_VOICE_BYTES:
        raise HTTPException(status_code=413, detail='audio is too large')
    mime = audio_part.get_content_type()
    if mime not in _VOICE_MIME_TYPES:
        raise HTTPException(status_code=400, detail='unsupported audio type')
    if not os.getenv('OPENAI_API_KEY', ''):
        return Response(
            content=json.dumps({'error': 'Voice needs OPENAI_API_KEY on the server'}),
            status_code=503,
            media_type='application/json',
        )
    try:
        text = transcribe(
            audio,
            audio_part.get_filename() or 'recording.webm',
            mime,
        )
        return {'text': text}
    except Exception:
        return Response(
            content=json.dumps({'error': 'Voice transcription failed'}),
            status_code=502,
            media_type='application/json',
        )


@app.post('/assistant/speak')
async def assistant_speak(request: Request):
    """Read one reply aloud in NOVA's voice. Returns audio/wav and stores nothing."""
    try:
        body = await request.json()
    except Exception:
        raise HTTPException(status_code=400, detail='valid JSON is required')
    text = str(body.get('text', '')).strip() if isinstance(body, dict) else ''
    if not text:
        raise HTTPException(status_code=400, detail='text is required')
    if len(text) > 12000:
        raise HTTPException(status_code=400, detail='text is too long')
    try:
        audio = await asyncio.to_thread(speak_text, text)
    except SpeechUnavailable as exc:
        return Response(
            content=json.dumps({'error': str(exc), 'code': exc.code}),
            status_code=503,
            media_type='application/json',
        )
    except Exception:
        return Response(
            content=json.dumps({'error': 'Voice reply failed', 'code': 'UNEXPECTED'}),
            status_code=502,
            media_type='application/json',
        )
    return Response(content=audio, media_type='audio/wav', headers={'Cache-Control': 'no-store'})


@app.post('/assistant/command')
async def assistant_command(request: Request):
    """Parse one transcript into a validated proposal; never persist it."""
    try:
        body = await request.json()
    except Exception:
        raise HTTPException(status_code=400, detail='valid JSON is required')
    text = str(body.get('text', '')).strip() if isinstance(body, dict) else ''
    if not text:
        raise HTTPException(status_code=400, detail='text is required')
    if len(text) > 12000:
        raise HTTPException(status_code=400, detail='text is too long')
    try:
        return understand_command(text)
    except CommandUnavailable as exc:
        return Response(
            content=json.dumps({'error': str(exc) or 'NOVA command understanding is unavailable',
                                'code': getattr(exc, 'code', None)}),
            status_code=503,
            media_type='application/json',
        )
    except CommandValidationError:
        return Response(
            content=json.dumps({'error': 'NOVA could not understand that command'}),
            status_code=502,
            media_type='application/json',
        )
    except Exception:
        return Response(
            content=json.dumps({'error': 'NOVA could not understand that command'}),
            status_code=502,
            media_type='application/json',
        )


# `status` must never say "ok" about something that is not an answer. Each
# outcome from call_assistant_llm() gets its own status so the frontend can
# render unavailable / empty / malformed distinctly instead of printing a
# failure string in NOVA's voice. 'error' is reserved for the except branch.
_ASSISTANT_CHAT_STATUS = {
    'ok':          'ok',
    'empty':       'empty',
    'malformed':   'malformed',
    'unavailable': 'unavailable',
}


def _clean_chat_history(raw) -> list:
    """Last few {q, a} turns from the page; anything malformed is dropped."""
    if not isinstance(raw, list):
        return []
    turns = []
    for item in raw[-6:]:
        if isinstance(item, dict) and isinstance(item.get('q'), str) and isinstance(item.get('a'), str):
            turns.append({'q': item['q'][:500], 'a': item['a'][:500]})
    return turns


@app.post('/assistant/chat')
async def assistant_chat(request: Request):
    body    = await request.json()
    message = str(body.get('message', '')).strip()
    if not message:
        raise HTTPException(status_code=400, detail='message is required')

    try:
        result  = call_assistant_llm(message, _clean_chat_history(body.get('history')))
        outcome = str(result.get('outcome') or 'ok')

        # Only a real answer is allowed to mutate working memory. A failure,
        # an empty reply, or a malformed payload carries no trustworthy
        # action, so state is read rather than written.
        if outcome == 'ok':
            updated_state = apply_assistant_action(result['action'], result['value'])
        else:
            updated_state = load_assistant_state()

        return {
            'status': _ASSISTANT_CHAT_STATUS.get(outcome, 'error'),
            **result,
            'outcome': outcome,
            'assistant': updated_state, 'risk': load_risk_state(), 'alerts': load_alert_history()[:10],
        }
    except Exception:
        # Never surface exception detail here -- call_assistant_llm() already
        # converts every ordinary gateway failure into a safe {action,value,
        # reply,outcome} dict; only a genuinely unexpected failure (e.g. a
        # prompt-build bug) reaches this except clause, per spec.
        return {
            'status': 'error', 'outcome': 'error', 'error_code': None, 'cached': False,
            'action': 'none', 'value': '', 'reply': 'AI request failed.',
            'assistant': load_assistant_state(), 'risk': load_risk_state(), 'alerts': load_alert_history()[:10],
        }


# ── Journal ────────────────────────────────────────────────────

@app.get('/journal/data')
async def journal_data():
    trades    = with_journal_trading_dates(load_journal())
    stats     = compute_journal_stats(trades)
    from core.state import journal_record_origin
    personal_trades = [t for t in trades if journal_record_origin(t) == 'personal']
    legacy_system_trades = [t for t in trades if journal_record_origin(t) == 'legacy_system']
    # Overview is a live-account surface. Paper studies remain available in
    # Journal, but can never alter live P&L, win rate, or recent activity.
    personal_live_trades = [
        t for t in personal_trades
        if str(t.get('trade_mode') or 'LIVE').upper() == 'LIVE'
    ]
    personal_stats = compute_journal_stats(personal_live_trades)
    legacy_system_stats = compute_journal_stats(legacy_system_trades)
    today_str = now_ny().strftime('%Y-%m-%d')

    _closed_outcomes = ('WIN', 'LOSS', 'EOD_CLOSE', 'BREAKEVEN')
    today_pnl = sum(
        float(t.get('realized_pnl', 0) or 0)
        for t in trades
        if journal_trading_date(t) == today_str
        and t.get('outcome') in _closed_outcomes
        and t.get('realized_pnl') is not None
        and t.get('outcome') != 'REJECTED'
    )

    # win_rate is already computed correctly by compute_journal_stats (EOD_CLOSE
    # is now classified as WIN/LOSS by pnl sign inside compute_journal_stats).
    # Drop the endpoint-level override — rely on the backend stat.

    stats['today_pnl'] = round(today_pnl, 2)

    personal_stats['today_pnl'] = round(sum(
        float(t.get('realized_pnl', 0) or 0)
        for t in personal_live_trades
        if journal_trading_date(t) == today_str
        and t.get('outcome') in _closed_outcomes
        and t.get('realized_pnl') is not None
        and t.get('outcome') != 'REJECTED'
    ), 2)
    legacy_system_stats['today_pnl'] = round(sum(
        float(t.get('realized_pnl', 0) or 0)
        for t in legacy_system_trades
        if journal_trading_date(t) == today_str
        and t.get('outcome') in _closed_outcomes
        and t.get('realized_pnl') is not None
        and t.get('outcome') != 'REJECTED'
    ), 2)

    # Expose the source index on response copies so review actions can update
    # the exact stored record even after the browser filters or sorts it.
    indexed_trades = [dict(t, _journal_index=i) for i, t in enumerate(trades)]
    indexed_personal = [t for t in indexed_trades if journal_record_origin(t) == 'personal']
    indexed_legacy = [t for t in indexed_trades if journal_record_origin(t) == 'legacy_system']

    return {
        'status': 'ok', 'trades': indexed_trades, 'stats': stats,
        'personal_trades': indexed_personal, 'personal_stats': personal_stats,
        'legacy_system_trades': indexed_legacy,
        'legacy_system_stats': legacy_system_stats,
        'record_scope': {
            'default': 'personal',
            'personal': len(personal_trades),
            'legacy_system': len(legacy_system_trades),
        },
    }


@app.get('/journal/signals')
async def journal_signals():
    """Return recent signal log entries for the Journal intelligence feed."""
    import json as _json
    from core.config import SIGNAL_LOG_FILE as _sig_file
    try:
        entries = _json.loads(_sig_file.read_text(encoding='utf-8')) if _sig_file.exists() else []
    except Exception:
        entries = []
    # Return last 150 entries (newest first — file is already newest-first)
    return {'status': 'ok', 'signals': entries[:150], 'total': len(entries), 'authority_class': 'historical_execution', 'current_prime_authority': False}


@app.get('/api/signal-log/session-development')
async def session_development():
    """
    PROS session development audit data.
    Returns all NY_OPEN PROS signals with ib_maturity, ny_open_minutes, ib_window_closed.
    Use to compare: pre-9:45 vs post-9:45, UNCLEAR vs confirmed IB, grade distribution.
    """
    from delivery.signal_log import get_ny_open_pros, get_stats
    signals = await asyncio.to_thread(get_ny_open_pros, 500)

    # Bucket signals for direct comparison
    pre_945     = [s for s in signals if s.get('ny_open_minutes') is not None and s['ny_open_minutes'] < 15]
    post_945    = [s for s in signals if s.get('ny_open_minutes') is not None and s['ny_open_minutes'] >= 15]
    ib_unclear  = [s for s in signals if s.get('ib_maturity') == 'UNCLEAR']
    ib_forming  = [s for s in signals if s.get('ib_maturity') == 'FORMING']
    ib_mature   = [s for s in signals if s.get('ib_maturity') == 'MATURE']

    def _grade_dist(bucket):
        d = {}
        for s in bucket:
            g = s.get('grade', '')
            if g:
                d[g] = d.get(g, 0) + 1
        return d

    def _exec_rate(bucket):
        if not bucket:
            return None
        return round(sum(1 for s in bucket if s.get('alert_type') == 'EXECUTION_READY') / len(bucket), 3)

    return {
        'authority_class': 'historical_execution',
        'current_prime_authority': False,
        'total_ny_open_pros': len(signals),
        'buckets': {
            'pre_945':    {'count': len(pre_945),   'exec_rate': _exec_rate(pre_945),   'grade_dist': _grade_dist(pre_945)},
            'post_945':   {'count': len(post_945),  'exec_rate': _exec_rate(post_945),  'grade_dist': _grade_dist(post_945)},
            'ib_unclear': {'count': len(ib_unclear),'exec_rate': _exec_rate(ib_unclear),'grade_dist': _grade_dist(ib_unclear)},
            'ib_forming': {'count': len(ib_forming),'exec_rate': _exec_rate(ib_forming),'grade_dist': _grade_dist(ib_forming)},
            'ib_mature':  {'count': len(ib_mature), 'exec_rate': _exec_rate(ib_mature), 'grade_dist': _grade_dist(ib_mature)},
        },
        'signals': signals,
    }


@app.get('/api/signal-log/direction-churn')
async def direction_churn():
    """
    Direction churn analysis — answers: real market structure change or indicator instability?

    Key fields per flip:
      ib_draw_also_flipped: True  → IB draw changed with direction (potentially real structure change)
      ib_draw_also_flipped: False → direction flipped while IB draw unchanged (interpretation instability candidate)
      held_until_next_flip_mins: how long the new direction was held before flipping again
      rapid_flip_backs_lt2min: flips reversed within 2 minutes (strong instability signal)
      instability_ratio: fraction of flips where IB draw did NOT change (0.0=all real, 1.0=all unstable)
    """
    from delivery.signal_log import get_direction_churn as _get_churn
    result = await asyncio.to_thread(_get_churn, 500)
    if isinstance(result, dict):
        return {'authority_class': 'historical_execution', 'current_prime_authority': False, **result}
    return {'authority_class': 'historical_execution', 'current_prime_authority': False, 'data': result}


_JOURNAL_WORKSPACE_SECTIONS = {'plans', 'reflections', 'studies', 'goals'}


def _journal_workspace_record(section: str, body: dict) -> dict:
    """Build one bounded, server-owned Journal workspace record."""
    import uuid

    if section not in _JOURNAL_WORKSPACE_SECTIONS:
        raise HTTPException(status_code=404, detail='Unknown Journal section')
    if not isinstance(body, dict):
        raise HTTPException(status_code=400, detail='Record must be an object')

    allowed = {
        'plans': ('date', 'bias', 'events', 'levels', 'game_plan', 'invalidation',
                  'risk_limit', 'notes', 'account', 'book'),
        'reflections': ('period', 'date', 'rating', 'title', 'summary', 'went_well',
                        'lessons', 'improvement', 'pnl', 'book'),
        'studies': ('date', 'scope', 'title', 'description', 'hypothesis', 'conclusion',
                    'instrument', 'session', 'model', 'book'),
        'goals': ('period', 'title', 'target_date', 'checklist', 'status', 'notes'),
    }[section]
    record = {'id': str(body.get('id') or uuid.uuid4().hex), 'updated_at': utc_now_iso()}
    for key in allowed:
        value = body.get(key)
        if isinstance(value, str):
            value = value.strip()[:12000]
        elif key == 'rating':
            try:
                value = max(0, min(10, float(value)))
            except (TypeError, ValueError):
                value = None
        elif key == 'checklist' and not isinstance(value, list):
            value = []
        record[key] = value
    if section in ('plans', 'studies'):
        book = str(record.get('book', '')).upper()
        record['book'] = book if book in ('PAPER', 'EVAL') else 'LIVE'
    return record


@app.get('/journal/workspace')
async def journal_workspace_get():
    return {'status': 'ok', **load_journal_workspace()}


@app.post('/journal/workspace/{section}')
async def journal_workspace_upsert(section: str, request: Request):
    if section == 'system':
        return await _journal_system_update(request)
    body = await request.json()
    workspace = load_journal_workspace()
    record = _journal_workspace_record(section, body)
    records = workspace[section]
    existing = next((i for i, item in enumerate(records) if str(item.get('id')) == record['id']), None)
    if existing is None:
        record['created_at'] = utc_now_iso()
        records.append(record)
    else:
        record['created_at'] = records[existing].get('created_at', utc_now_iso())
        for preserved in ('chart_snapshot', 'screenshot_filename'):
            if records[existing].get(preserved):
                record[preserved] = records[existing][preserved]
        records[existing] = record
    save_journal_workspace(workspace)
    return {'status': 'ok', 'section': section, 'record': record}


@app.post('/journal/workspace/{section}/delete')
async def journal_workspace_delete(section: str, request: Request):
    if section not in _JOURNAL_WORKSPACE_SECTIONS:
        raise HTTPException(status_code=404, detail='Unknown Journal section')
    body = await request.json()
    record_id = str(body.get('id', '')).strip()
    if not record_id:
        raise HTTPException(status_code=400, detail='id is required')
    workspace = load_journal_workspace()
    before = len(workspace[section])
    workspace[section] = [r for r in workspace[section] if str(r.get('id')) != record_id]
    if len(workspace[section]) == before:
        raise HTTPException(status_code=404, detail='Journal record not found')
    save_journal_workspace(workspace)
    return {'status': 'ok', 'section': section, 'id': record_id}


@app.post('/journal/workspace/system')
async def journal_workspace_system_update(request: Request):
    return await _journal_system_update(request)


async def _journal_system_update(request: Request):
    body = await request.json()
    if not isinstance(body, dict):
        raise HTTPException(status_code=400, detail='System settings must be an object')
    allowed = {'approved_models', 'max_trades_per_day', 'daily_risk_pct',
               'max_losses_per_day', 'live_sessions', 'prime_steps'}
    unknown = set(body) - allowed
    if unknown:
        raise HTTPException(status_code=400, detail=f'Unknown system field: {sorted(unknown)[0]}')

    valid_models = LIVE_MODELS
    models = body.get('approved_models')
    if not isinstance(models, list) or not models:
        raise HTTPException(status_code=400, detail='Select at least one approved model')
    models = list(dict.fromkeys(str(v).strip().upper() for v in models))
    if any(v not in valid_models for v in models):
        raise HTTPException(status_code=400, detail='Approved models contain an unsupported value')

    valid_sessions = {'NY_AM', 'NY_PM'}
    sessions = body.get('live_sessions')
    if not isinstance(sessions, list) or not sessions:
        raise HTTPException(status_code=400, detail='Select at least one funded session')
    sessions = list(dict.fromkeys(str(v).strip().upper() for v in sessions))
    if any(v not in valid_sessions for v in sessions):
        raise HTTPException(status_code=400, detail='Funded sessions must be NY_AM or NY_PM')

    raw_max_trades = body.get('max_trades_per_day')
    raw_max_losses = body.get('max_losses_per_day')
    if (isinstance(raw_max_trades, bool) or isinstance(raw_max_losses, bool) or
            not isinstance(raw_max_trades, int) or not isinstance(raw_max_losses, int)):
        raise HTTPException(status_code=400, detail='Maximum trades and losses must be whole numbers')
    max_trades = raw_max_trades
    max_losses = raw_max_losses
    daily_risk = _require_finite('Daily risk', body.get('daily_risk_pct'), 0.1, 5)
    if not 1 <= max_trades <= 20:
        raise HTTPException(status_code=400, detail='Maximum trades must be between 1 and 20')
    if not 1 <= max_losses <= max_trades:
        raise HTTPException(status_code=400, detail='Maximum losses must be between 1 and maximum trades')
    steps = body.get('prime_steps')
    if not isinstance(steps, list):
        raise HTTPException(status_code=400, detail='PRIME steps must be a list')
    steps = [str(v).strip()[:80] for v in steps if str(v).strip()]
    if not 1 <= len(steps) <= 10:
        raise HTTPException(status_code=400, detail='Enter between 1 and 10 PRIME steps')

    workspace = load_journal_workspace()
    workspace['system'] = {
        **workspace['system'],
        'approved_models': models,
        'max_trades_per_day': max_trades,
        'daily_risk_pct': daily_risk,
        'max_losses_per_day': max_losses,
        'live_sessions': sessions,
        'prime_steps': steps,
    }
    save_journal_workspace(workspace)
    return {'status': 'ok', 'system': workspace['system']}


@app.post('/journal/account-book')
async def journal_account_book(request: Request):
    """Which book an account's trades go to: LIVE, EVAL or PAPER (Pedro, 2026-12-14).

    Body {"account": "Tradovate D123", "book": "EVAL", "move_existing": false}. Auto-logged fills
    from that account land in that book from now on. move_existing also moves the account's trades
    already in the journal (e.g. to fix the book of today's trades); without it, history stays where
    it is -- an eval that turns funded keeps its eval history in EVAL.
    """
    body = await request.json()
    if not isinstance(body, dict):
        raise HTTPException(status_code=400, detail='Send {"account": "...", "book": "EVAL"}')
    account = str(body.get('account') or '').strip()[:120]
    book = str(body.get('book') or '').strip().upper()
    if not account:
        raise HTTPException(status_code=400, detail='account is required')
    if book not in ('LIVE', 'EVAL', 'PAPER'):
        raise HTTPException(status_code=400, detail='book must be LIVE, EVAL or PAPER')
    workspace = load_journal_workspace()
    books = dict(workspace['system'].get('account_books') or {})
    books[account] = book
    workspace['system'] = {**workspace['system'], 'account_books': books}
    save_journal_workspace(workspace)
    moved = 0
    if body.get('move_existing') is True:
        trades = load_journal()
        for i, t in enumerate(trades):
            if isinstance(t, dict) and str(t.get('account') or '').strip() == account and str(t.get('trade_mode') or 'LIVE').upper() != book:
                trades[i] = {**t, 'trade_mode': book, 'updated_at': utc_now_iso()}
                moved += 1
        if moved:
            save_journal(trades)
    return {'status': 'ok', 'account': account, 'book': book, 'moved': moved, 'account_books': books}


@app.post('/journal/trade/update')
async def journal_trade_update(request: Request):
    body = await request.json()
    try:
        idx = int(body.get('index', -1))
    except (TypeError, ValueError):
        raise HTTPException(status_code=400, detail='Invalid trade index')
    trades = load_journal()
    if idx < 0 or idx >= len(trades):
        raise HTTPException(status_code=400, detail='Invalid trade index')
    allowed = ('account', 'trade_mode', 'ticker', 'direction', 'trade_date', 'entry_time',
               'exit_time', 'entry_price', 'exit_price', 'size', 'realized_pnl', 'commission',
               'setup_type', 'protocol', 'session', 'premarket_plan_id', 'performance_rating',
               'risk_checklist', 'trade_checklist', 'confluences', 'trade_management', 'notes',
               'emotional_state', 'behavioral_flags', 'reflection')
    updated = dict(trades[idx])
    for key in allowed:
        if key in body:
            updated[key] = body[key]
    from services.journal_stats import tag_fields as _stats_tag_fields
    try:
        tag_values = _stats_tag_fields(body)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    for key, value in tag_values.items():
        if value in (None, []):
            updated.pop(key, None)
        else:
            updated[key] = value
    mode = str(updated.get('trade_mode', 'LIVE')).upper()
    if mode not in ('LIVE', 'EVAL', 'PAPER'):
        raise HTTPException(status_code=400, detail='trade_mode must be LIVE, EVAL or PAPER')
    updated['trade_mode'] = mode
    if 'realized_pnl' in body:
        try:
            pnl = float(body['realized_pnl'])
        except (TypeError, ValueError):
            raise HTTPException(status_code=400, detail='realized_pnl must be a number')
        outcome = str(body.get('outcome', updated.get('outcome', ''))).upper()
        if outcome == 'WIN':
            pnl = abs(pnl)
        elif outcome == 'LOSS':
            pnl = -abs(pnl)
        elif outcome == 'BREAKEVEN':
            pnl = 0.0
        pnl = round(pnl, 2)
        updated['realized_pnl'] = pnl
        updated['pnl'] = pnl
        updated['outcome'] = 'WIN' if pnl > 0 else ('LOSS' if pnl < 0 else 'BREAKEVEN')
    setup = str(updated.get('setup_type', '')).upper().strip()
    if mode in ('LIVE', 'EVAL') and setup and setup not in LIVE_MODELS:
        raise HTTPException(status_code=400, detail=LIVE_MODEL_ERROR)
    updated['setup_type'] = setup
    if 'trade_date' in body:
        updated['trade_date_explicit'] = True  # an edited date is the user's choice
    updated['updated_at'] = utc_now_iso()
    trades[idx] = updated
    save_journal(trades)
    return {'status': 'ok', 'trade': updated, 'index': idx, 'stats': compute_journal_stats(trades)}


@app.post('/journal/workspace/screenshot/upload')
async def journal_workspace_screenshot_upload(request: Request):
    """Attach a validated screenshot to a plan or study record."""
    import base64
    import binascii
    import uuid

    body = await request.json()
    section = str(body.get('section', ''))
    record_id = str(body.get('id', ''))
    if section not in ('plans', 'studies') or not record_id:
        raise HTTPException(status_code=400, detail='A plan or study record is required')
    mime = str(body.get('mime_type', '')).lower().strip()
    ext_by_mime = {'image/png': '.png', 'image/jpeg': '.jpg', 'image/webp': '.webp'}
    if mime not in ext_by_mime:
        raise HTTPException(status_code=400, detail='Screenshot must be PNG, JPEG, or WebP')
    encoded = str(body.get('data_base64', ''))
    if not encoded or len(encoded) > 11_200_000:
        raise HTTPException(status_code=400, detail='Screenshot must be 8 MB or smaller')
    try:
        image_bytes = base64.b64decode(encoded, validate=True)
    except (ValueError, binascii.Error):
        raise HTTPException(status_code=400, detail='Invalid screenshot data')
    valid_signature = (
        (mime == 'image/png' and image_bytes.startswith(b'\x89PNG\r\n\x1a\n'))
        or (mime == 'image/jpeg' and image_bytes.startswith(b'\xff\xd8\xff'))
        or (mime == 'image/webp' and len(image_bytes) >= 12
            and image_bytes[:4] == b'RIFF' and image_bytes[8:12] == b'WEBP')
    )
    if not valid_signature or len(image_bytes) > 8 * 1024 * 1024:
        raise HTTPException(status_code=400, detail='File contents do not match the image type')
    workspace = load_journal_workspace()
    record = next((r for r in workspace[section] if str(r.get('id')) == record_id), None)
    if record is None:
        raise HTTPException(status_code=404, detail='Journal record not found')
    screenshots_dir = Path(__file__).parent / 'mcp' / 'tradingview' / 'screenshots'
    screenshots_dir.mkdir(parents=True, exist_ok=True)
    filename = f'journal_workspace_{uuid.uuid4().hex}{ext_by_mime[mime]}'
    target = screenshots_dir / filename
    temp_target = screenshots_dir / f'.{filename}.tmp'
    try:
        temp_target.write_bytes(image_bytes)
        temp_target.replace(target)
    finally:
        if temp_target.exists():
            temp_target.unlink()
    record['chart_snapshot'] = f'/journal/screenshot?file={filename}'
    record['screenshot_filename'] = filename
    save_journal_workspace(workspace)
    return {'status': 'ok', 'section': section, 'id': record_id, 'url': record['chart_snapshot']}


@app.post('/journal/import/preview')
async def journal_import_preview(request: Request):
    """Parse a trades CSV and show what would be imported. Writes nothing.

    Reports the detected format (Tradovate Performance / Orders, TopstepX,
    generic) and notes. POST /journal/import/commit (ui/import_api.py) then saves
    the new rows through build_journal_trade(), the same path as /journal/add.
    """
    from services.trade_import import mark_duplicates, parse_trades_csv
    body = await request.json()
    text = body.get('csv') if isinstance(body, dict) else None
    if not isinstance(text, str):
        raise HTTPException(status_code=400, detail='Send {"csv": "<file text>"}')
    parsed = parse_trades_csv(text)
    parsed['rows'] = mark_duplicates(parsed['rows'], load_journal())
    parsed['new_count'] = sum(1 for r in parsed['rows'] if not r['duplicate'])
    parsed['duplicate_count'] = len(parsed['rows']) - parsed['new_count']
    return parsed


def journal_trade_context() -> tuple[dict, dict]:
    """Market context stamped on every logged trade (risk state + Harvey payload).

    Read once per request; an import of many trades reuses one reading.
    """
    state = load_risk_state()
    try:
        harvey = build_harvey_payload()
    except Exception:
        harvey = {}
    return state, harvey


def build_journal_trade(body: dict, context: tuple[dict, dict] | None = None) -> dict:
    """Validate a /journal/add body and return the trade record to store.

    Shared by POST /journal/add and the CSV import (ui/import_api.py), so an
    imported trade passes exactly the same checks and has exactly the same
    shape as one logged by hand. Raises HTTPException(400) on invalid input.
    Writes nothing.
    """
    if not isinstance(body, dict):
        raise HTTPException(status_code=400, detail='Send a JSON object')
    for f in ['ticker', 'direction']:
        if f not in body:
            raise HTTPException(status_code=400, detail=f'Missing field: {f}')

    direction = str(body.get('direction', 'LONG')).upper()
    if direction not in ('LONG', 'SHORT'):
        raise HTTPException(status_code=400, detail='direction must be LONG or SHORT')

    trade_mode = str(body.get('trade_mode', 'LIVE')).upper().strip()
    if trade_mode not in ('LIVE', 'EVAL', 'PAPER'):
        raise HTTPException(status_code=400, detail='trade_mode must be LIVE, EVAL or PAPER')

    # realized_pnl takes priority; entry/exit/size are optional when it's provided
    realized_pnl_raw = None
    rp_raw = body.get('realized_pnl')
    if rp_raw is not None and rp_raw != '':
        try:
            realized_pnl_raw = float(rp_raw)
        except (TypeError, ValueError):
            raise HTTPException(status_code=400, detail='realized_pnl must be a number')

    entry, exit_, size = None, None, 1.0
    e_raw, x_raw, s_raw = body.get('entry_price'), body.get('exit_price'), body.get('size')
    if e_raw not in (None, '') or x_raw not in (None, ''):
        try:
            entry = float(e_raw) if e_raw not in (None, '') else None
            exit_ = float(x_raw) if x_raw not in (None, '') else None
            size  = float(s_raw) if s_raw not in (None, '') else 1.0
        except Exception:
            raise HTTPException(status_code=400, detail='entry_price, exit_price, size must be numbers')

    if realized_pnl_raw is None and (entry is None or exit_ is None):
        raise HTTPException(status_code=400, detail='Provide realized_pnl or both entry_price and exit_price')

    # Outcome from the form is the source of truth for sign normalization.
    # Users select WIN/LOSS/BE; the system enforces the correct sign on the stored value.
    outcome_raw = str(body.get('outcome', '')).upper().strip()

    # Compute raw P&L amount before normalization
    if realized_pnl_raw is not None:
        raw_pnl = realized_pnl_raw
    else:
        raw_pnl = (exit_ - entry) * size if direction == 'LONG' else (entry - exit_) * size  # type: ignore[operator]

    # Normalize sign: outcome wins over whatever sign the user typed
    if outcome_raw == 'WIN':
        pnl = round(abs(raw_pnl), 2)
    elif outcome_raw == 'LOSS':
        pnl = round(-abs(raw_pnl), 2)
    elif outcome_raw == 'BREAKEVEN':
        pnl = 0.0
    else:
        pnl = round(raw_pnl, 2)

    # Derive stored outcome from normalized pnl — guaranteed consistent
    outcome = 'WIN' if pnl > 0 else ('LOSS' if pnl < 0 else 'BREAKEVEN')

    state, harvey = context if context is not None else journal_trade_context()
    nq_pts = safe_float(state.get('market_snapshot', {}).get('NQ_SESSION_POINTS', 0))

    trade_date_raw = str(body.get('trade_date', '')).strip()
    trade_date     = trade_date_raw if (trade_date_raw and len(trade_date_raw) == 10) else datetime.now(NY_TZ).strftime('%Y-%m-%d')

    # Optional numeric fields
    stop_raw = body.get('stop')
    tp1_raw  = body.get('tp1')
    stop_val = float(stop_raw) if stop_raw not in (None, '', 0) else None
    tp1_val  = float(tp1_raw)  if tp1_raw  not in (None, '', 0) else None

    # Behavioral fields
    emotional_state   = str(body.get('emotional_state', '')).strip()
    behavioral_flags  = body.get('behavioral_flags', [])
    if not isinstance(behavioral_flags, list):
        behavioral_flags = []
    reflection        = str(body.get('reflection', '')).strip()

    # Session: use provided value if given, else auto-detect
    session_val = str(body.get('session', '')).strip() or session_label()
    setup_type = str(body.get('setup_type', '')).strip().upper()
    if trade_mode in ('LIVE', 'EVAL') and setup_type and setup_type not in LIVE_MODELS:
        raise HTTPException(status_code=400, detail=LIVE_MODEL_ERROR)
    from services.journal_stats import news_day_for, tag_fields as _stats_tag_fields
    try:
        tag_values = _stats_tag_fields(body)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    def _bounded_text(key: str, limit: int = 12000) -> str:
        return str(body.get(key, '') or '').strip()[:limit]

    def _bounded_list(key: str) -> list:
        value = body.get(key, [])
        return value[:50] if isinstance(value, list) else []

    try:
        commission = max(0.0, float(body.get('commission') or 0))
    except (TypeError, ValueError):
        raise HTTPException(status_code=400, detail='commission must be a number')

    try:
        performance_rating = float(body.get('performance_rating')) if body.get('performance_rating') not in (None, '') else None
    except (TypeError, ValueError):
        raise HTTPException(status_code=400, detail='performance_rating must be a number')
    if performance_rating is not None and not 0 <= performance_rating <= 10:
        raise HTTPException(status_code=400, detail='performance_rating must be between 0 and 10')

    trade = {
        'ticker':           str(body.get('ticker', '')).upper(),
        'account':          _bounded_text('account', 120),
        'trade_mode':       trade_mode,
        'direction':        direction,
        'entry_price':      entry,
        'exit_price':       exit_,
        'size':             size,
        'stop':             stop_val,
        'tp1':              tp1_val,
        'realized_pnl':     pnl,
        'commission':       round(commission, 2),
        'setup_type':       setup_type,
        'protocol':         _bounded_text('protocol', 240),
        'entry_time':       _bounded_text('entry_time', 16),
        'exit_time':        _bounded_text('exit_time', 16),
        'premarket_plan_id': _bounded_text('premarket_plan_id', 80),
        'performance_rating': performance_rating,
        'risk_checklist':   _bounded_list('risk_checklist'),
        'trade_checklist':  _bounded_list('trade_checklist'),
        'confluences':      _bounded_list('confluences'),
        'trade_management': _bounded_text('trade_management'),
        'notes':            _bounded_text('notes'),
        'outcome':          outcome,
        'pnl':              pnl,
        'trade_date':       trade_date,
        'timestamp':        utc_now_iso(),
        'active_regime':    harvey.get('regime', {}).get('regime', state.get('market_regime', 'UNKNOWN')),
        'session':          session_val,
        'macro_risk':       state.get('macro_risk', 'medium'),
        'bias_score':       harvey.get('bias_score', 50),
        'harvey_verdict':   harvey.get('verdict', 'WAIT'),
        'nq_points':        nq_pts,
        'emotional_state':  emotional_state,
        'behavioral_flags': behavioral_flags,
        'reflection':       reflection,
        # Stored, not just used once: every read (journal data, stats, today's
        # P&L) re-derives the trading date, and a date Pedro chose must survive them.
        'trade_date_explicit': body.get('trade_date_explicit') is True,
    }
    trade['trade_date'] = journal_trading_date(trade)
    for key, value in tag_values.items():
        if value not in (None, []):
            trade[key] = value
    # Stats tab: high-impact news on the trade date, from the cached calendar only.
    news_day = news_day_for(trade['trade_date'], get_calendar_payload)
    if news_day is not None:
        trade['news_day'] = news_day
    return trade


@app.post('/journal/add')
async def journal_add(request: Request):
    body = await request.json()
    trade = build_journal_trade(body)
    trades = load_journal()
    trades.append(trade)
    save_journal(trades)
    stats = compute_journal_stats(trades)
    return {'status': 'ok', 'trade': trade, 'index': len(trades) - 1, 'stats': stats}


@app.post('/journal/screenshot/upload')
async def journal_screenshot_upload(request: Request):
    """Attach a validated chart image to one exact journal record."""
    import base64
    import binascii
    import uuid

    body = await request.json()
    try:
        trade_idx = int(body.get('index', -1))
    except (TypeError, ValueError):
        raise HTTPException(status_code=400, detail='Invalid trade index')

    mime = str(body.get('mime_type', '')).lower().strip()
    ext_by_mime = {
        'image/png': '.png',
        'image/jpeg': '.jpg',
        'image/webp': '.webp',
    }
    if mime not in ext_by_mime:
        raise HTTPException(status_code=400, detail='Screenshot must be PNG, JPEG, or WebP')

    encoded = str(body.get('data_base64', ''))
    # 8 MiB expands to roughly 11.2 million base64 characters. Refuse larger
    # request bodies before decoding them into a second in-memory copy.
    if not encoded or len(encoded) > 11_200_000:
        raise HTTPException(status_code=400, detail='Screenshot must be 8 MB or smaller')
    try:
        image_bytes = base64.b64decode(encoded, validate=True)
    except (ValueError, binascii.Error):
        raise HTTPException(status_code=400, detail='Invalid screenshot data')
    if not image_bytes or len(image_bytes) > 8 * 1024 * 1024:
        raise HTTPException(status_code=400, detail='Screenshot must be 8 MB or smaller')

    # Verify the file signature as well as the browser-provided MIME type.
    valid_signature = (
        (mime == 'image/png' and image_bytes.startswith(b'\x89PNG\r\n\x1a\n'))
        or (mime == 'image/jpeg' and image_bytes.startswith(b'\xff\xd8\xff'))
        or (mime == 'image/webp' and len(image_bytes) >= 12
            and image_bytes[:4] == b'RIFF' and image_bytes[8:12] == b'WEBP')
    )
    if not valid_signature:
        raise HTTPException(status_code=400, detail='File contents do not match the image type')

    trades = load_journal()
    if trade_idx < 0 or trade_idx >= len(trades):
        raise HTTPException(status_code=400, detail='Invalid trade index')

    screenshots_dir = Path(__file__).parent / 'mcp' / 'tradingview' / 'screenshots'
    screenshots_dir.mkdir(parents=True, exist_ok=True)
    filename = f'journal_{uuid.uuid4().hex}{ext_by_mime[mime]}'
    target = screenshots_dir / filename
    temp_target = screenshots_dir / f'.{filename}.tmp'
    try:
        temp_target.write_bytes(image_bytes)
        temp_target.replace(target)
    finally:
        if temp_target.exists():
            temp_target.unlink()

    url = f'/journal/screenshot?file={filename}'
    trades[trade_idx]['chart_snapshot'] = url
    trades[trade_idx]['screenshot_filename'] = filename
    save_journal(trades)
    return {'status': 'ok', 'index': trade_idx, 'url': url}


@app.get('/journal/screenshot')
async def journal_screenshot(file: str):
    """Serve a chart screenshot by filename. Only files inside the screenshots directory."""
    from fastapi.responses import FileResponse
    from pathlib import Path
    screenshots_dir = Path(__file__).parent / 'mcp' / 'tradingview' / 'screenshots'
    if '/' in file or '\\' in file or '..' in file:
        raise HTTPException(status_code=400, detail='Invalid filename')
    target = screenshots_dir / file
    if not target.exists() or not target.is_file():
        raise HTTPException(status_code=404, detail='Screenshot not found')
    media_types = {'.png': 'image/png', '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.webp': 'image/webp'}
    media_type = media_types.get(target.suffix.lower())
    if not media_type:
        raise HTTPException(status_code=400, detail='Unsupported screenshot type')
    return FileResponse(str(target), media_type=media_type)


@app.post('/journal/trade-detail')
async def journal_trade_detail(request: Request):
    """Return enriched trade data: record + reasoning timeline + execution trace."""
    import json as _json
    from pathlib import Path
    body      = await request.json()
    trade_idx = int(body.get('index', -1))
    trades    = load_journal()
    if trade_idx < 0 or trade_idx >= len(trades):
        raise HTTPException(status_code=400, detail='Invalid trade index')
    trade = trades[trade_idx]
    ticker = (trade.get('ticker') or '').upper().replace('1!', '')

    from core.config import SIGNAL_LOG_FILE as _sig_file2, TRACE_FILE as _trace_file
    try:
        all_sigs = _json.loads(_sig_file2.read_text(encoding='utf-8')) if _sig_file2.exists() else []
    except Exception:
        all_sigs = []
    nearby = [s for s in all_sigs if ticker in (s.get('symbol') or '').upper()][:10]

    try:
        all_trace = _json.loads(_trace_file.read_text(encoding='utf-8')) if _trace_file.exists() else []
    except Exception:
        all_trace = []
    trace_record = next(
        (tr for tr in all_trace if ticker.upper() in (tr.get('instrument') or tr.get('ticker') or '').upper()),
        None,
    )

    return {
        'status': 'ok',
        'trade': trade,
        'index': trade_idx,
        'reasoning_timeline': nearby,
        'execution_trace': trace_record,
    }


@app.post('/journal/analyze')
async def journal_analyze(request: Request):
    """Generate a NOVA AI review for a journal trade entry. Stores result back to the trade."""
    import json as _json
    import uuid as _uuid

    body      = await request.json()
    trade_idx = int(body.get('index', -1))
    trades    = load_journal()

    if trade_idx < 0 or trade_idx >= len(trades):
        raise HTTPException(status_code=400, detail='Invalid trade index')

    trade = trades[trade_idx]

    # Load nearby signal log entries for context
    from core.config import SIGNAL_LOG_FILE as _sig_file3
    try:
        all_sigs = _json.loads(_sig_file3.read_text(encoding='utf-8')) if _sig_file3.exists() else []
    except Exception:
        all_sigs = []

    # Filter signals: same symbol (MNQ or MES), most recent 8 entries
    ticker = (trade.get('ticker') or '').upper().replace('1!', '')
    nearby = [s for s in all_sigs if ticker in (s.get('symbol') or '').upper()][:8]

    # Nearby signal logs are legacy operational history. Feed only neutral
    # market/session metadata into current PRIME review; do not re-introduce
    # superseded PROS, grading, confidence, generic OTE, IB, or command fields.
    sig_lines = []
    for s in nearby:
        sig_lines.append(
            f"  {s.get('timestamp_et','?')} | {s.get('symbol','?')} | "
            f"Price {s.get('price','?')} | Session {s.get('session','?')} | "
            f"Macro {s.get('macro_risk','?')} | Regime {s.get('regime','?')}"
        )
    sig_context = '\n'.join(sig_lines) if sig_lines else '  No signal log entries found for this instrument.'

    # Curated trade fields only -- never nova_review/nova_review_ts (those are
    # this endpoint's own output, and including them would churn the cache
    # key on every regeneration) and never the full trade/journal dump.
    from intelligence.current_knowledge import (
        CurrentKnowledgeIntegrityError as _CurrentKnowledgeIntegrityError,
        retrieve_current_prime as _retrieve_current_prime,
    )
    try:
        _knowledge = _retrieve_current_prime(
            f"journal review {trade.get('setup_type') or ''} PRIME execution model",
            max_docs=4,
        )
    except _CurrentKnowledgeIntegrityError:
        return {
            'status': 'error',
            'detail': 'Current PRIME knowledge authority is unavailable; journal review was not generated.',
            'knowledge_authority': 'unavailable',
        }

    input_data = {
        'trade': {
            'ticker': trade.get('ticker'),
            'direction': trade.get('direction'),
            'setup_type': trade.get('setup_type'),
            'entry_price': trade.get('entry_price'),
            'exit_price': trade.get('exit_price'),
            'stop': trade.get('stop'),
            'tp1': trade.get('tp1'),
            'size': trade.get('size', 1),
            'rr': trade.get('rr'),
            'realized_pnl': trade.get('realized_pnl'),
            'outcome': trade.get('outcome'),
            'session': trade.get('session'),
            'macro_risk': trade.get('macro_risk'),
            'notes': trade.get('notes'),
            'emotional_state': trade.get('emotional_state'),
            'behavioral_flags': trade.get('behavioral_flags'),
            'reflection': trade.get('reflection'),
        },
        'nearby_signals': sig_context,
        'current_knowledge': _knowledge.text,
    }

    try:
        response = request_intelligence('journal_review', input_data, user_id='pedro', request_id=str(_uuid.uuid4()))
    except Exception:
        # Prompt-build failure or an unexpected non-ProviderError adapter
        # failure -- never surface exception detail here.
        raise HTTPException(status_code=500, detail='Journal review failed.')

    if not response.success:
        if response.error_code == IntelligenceErrorCode.PROVIDER_NOT_CONFIGURED.value:
            return {'status': 'error', 'detail': response.user_message}
        raise HTTPException(status_code=500, detail=response.user_message)

    analysis = (response.content or '').strip()
    trades[trade_idx]['nova_review']    = analysis
    trades[trade_idx]['nova_review_ts'] = utc_now_iso()
    save_journal(trades)

    return {
        'status': 'ok', 'analysis': analysis, 'index': trade_idx,
        'knowledge_sources': list(_knowledge.sources),
        'knowledge_provenance': [
            {'source': src, 'sha256': digest}
            for src, digest in zip(_knowledge.sources, _knowledge.source_hashes)
        ],
    }


@app.post('/journal/delete')
async def journal_delete(request: Request):
    body = await request.json()
    idx  = body.get('index')
    if idx is None:
        raise HTTPException(status_code=400, detail='index is required')
    trades = load_journal()
    try:
        idx = int(idx)
        if idx < 0 or idx >= len(trades):
            raise HTTPException(status_code=400, detail='index out of range')
        trades.pop(idx)
    except (ValueError, TypeError):
        raise HTTPException(status_code=400, detail='index must be an integer')
    save_journal(trades)
    stats = compute_journal_stats(trades)
    return {'status': 'ok', 'stats': stats}


@app.post('/journal/reset')
async def journal_reset(request: Request):
    """Permanently clear every stored trade after explicit confirmation."""
    body = await request.json()
    if not isinstance(body, dict) or body.get('confirmation') != 'RESET_ALL_TRADES':
        raise HTTPException(status_code=400, detail='Exact reset confirmation is required')
    unknown = set(body) - {'confirmation'}
    if unknown:
        raise HTTPException(status_code=400, detail=f'Unknown reset field: {sorted(unknown)[0]}')

    trades = load_journal()
    removed = len(trades)
    save_journal([])
    return {'status': 'ok', 'removed': removed, 'stats': compute_journal_stats([])}
