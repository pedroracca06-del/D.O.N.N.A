"""services/companion.py -- state for the TradingView companion (2026-12-10).

The companion is a small program on Pedro's PC (packet C2). It reads his
TradingView Desktop chart and runs a short allowlist of chart jobs (screenshot,
levels, NOVA-tagged marks and alerts, bar replay, the "NOVA Stats" Pine script).

This module only keeps state for it:
  * the latest heartbeat (chart symbol, timeframe, last price, levels, studies),
  * a small job queue the dashboard fills and the PC agent drains.

It never talks to TradingView, never trades, and imports nothing from the
execution, trading, quant or broker code. The companion token is checked in
ui/companion_api.py and never stored or returned here.
"""
from __future__ import annotations

import json
import math
import os
import re
import tempfile
import threading
import uuid
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any

from core.config import DATA_DIR

JOBS_FILE = 'companion_jobs.json'
MAX_HEARTBEAT_BYTES = 32 * 1024
MAX_RESULT_BYTES = 256 * 1024
MAX_REQUEST_BYTES = 8 * 1024
ONLINE_SECONDS = 45
CONTEXT_STALE_SECONDS = 120
JOB_TTL_SECONDS = 10 * 60
MAX_QUEUED = 50
MAX_STORED = 200
EVENT_TTL_SECONDS = 15 * 60
MAX_EVENTS_KEPT = 20

# Exactly the kinds in PROJECT_COMPANION_STATS_2026-12-10.md, plus fill_details (packet C1 4e).
ALLOWED_KINDS = frozenset({
    'screenshot', 'level_map', 'set_alerts', 'mark_done', 'clear_marks', 'chart_brief',
    'review_trade', 'replay_start', 'replay_step', 'replay_stop', 'pine_stats',
    'pine_check', 'gallery_add', 'fill_details',
})
EVENT_KINDS = frozenset({'setup_watch', 'info'})
JOB_STATUSES = ('queued', 'running', 'done', 'error')

_CTRL = re.compile('[\x00-\x1f\x7f]+')


class CompanionError(ValueError):
    """A request the companion API refuses; status_code maps to the HTTP reply."""

    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message)
        self.status_code = status_code


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _iso(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).isoformat()


def _parse_iso(text: Any) -> datetime | None:
    try:
        dt = datetime.fromisoformat(str(text).replace('Z', '+00:00'))
    except (TypeError, ValueError):
        return None
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


# ── small validators ──────────────────────────────────────────────────────

def _clean_text(value: Any, label: str, *, maximum: int, required: bool = False) -> str:
    if value is None and not required:
        return ''
    if not isinstance(value, str):
        raise CompanionError(f'{label} must be a string')
    text = _CTRL.sub(' ', value).strip()
    if len(text) > maximum:
        raise CompanionError(f'{label} is too long (max {maximum})')
    if required and not text:
        raise CompanionError(f'{label} is required')
    return text


def _clean_number(value: Any, label: str, *, allow_none: bool = True) -> float | None:
    if value is None and allow_none:
        return None
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise CompanionError(f'{label} must be a number')
    result = float(value)
    if not math.isfinite(result) or abs(result) > 1e9:
        raise CompanionError(f'{label} is out of range')
    return result


def _clean_index(value: Any, label: str = 'trade_index') -> int:
    if isinstance(value, bool) or not isinstance(value, int) or not 0 <= value <= 1_000_000:
        raise CompanionError(f'{label} must be a non-negative integer')
    return value


def _scalar_map(value: Any, *, max_keys: int = 12) -> dict[str, Any]:
    """Keep a flat dict of short scalars (for drawings, study values, visible range)."""
    if not isinstance(value, dict):
        return {}
    out: dict[str, Any] = {}
    for key, item in list(value.items())[:max_keys]:
        k = _CTRL.sub(' ', str(key))[:40]
        if isinstance(item, bool) or item is None:
            out[k] = item
        elif isinstance(item, (int, float)):
            if math.isfinite(float(item)):
                out[k] = item
        elif isinstance(item, str):
            out[k] = _CTRL.sub(' ', item)[:120]
    return out


def _clean_levels(value: Any, label: str = 'levels', *, maximum: int = 60) -> list[dict[str, Any]]:
    if value is None:
        return []
    if not isinstance(value, list) or len(value) > maximum:
        raise CompanionError(f'{label} must be a list of at most {maximum} items')
    out = []
    for i, item in enumerate(value):
        if not isinstance(item, dict):
            raise CompanionError(f'{label}[{i}] must be an object')
        price = _clean_number(item.get('price'), f'{label}[{i}].price', allow_none=False)
        out.append({'price': price, 'label': _clean_text(item.get('label', ''), f'{label}[{i}].label', maximum=60)})
    return out


# ── heartbeat ─────────────────────────────────────────────────────────────

def _safe_card(value: Any) -> dict | None:
    # a bad card must never cost the heartbeat (and with it the online status)
    try:
        return _clean_card(value)
    except CompanionError:
        return None


def _clean_card(value: Any) -> dict | None:
    """Raw text of the NOVA Companion card (rows) and its entry/stop/TP labels, or None."""
    if value is None:
        return None
    if not isinstance(value, dict):
        raise CompanionError('card must be an object')
    rows_in = value.get('rows') or []
    labels_in = value.get('labels') or []
    if not isinstance(rows_in, list) or len(rows_in) > 30:
        raise CompanionError('card.rows must be a list of at most 30 items')
    if not isinstance(labels_in, list) or len(labels_in) > 40:
        raise CompanionError('card.labels must be a list of at most 40 items')
    rows = [_clean_text(r, f'card.rows[{i}]', maximum=240) for i, r in enumerate(rows_in)]
    labels = []
    for i, lab in enumerate(labels_in):
        if not isinstance(lab, dict):
            raise CompanionError(f'card.labels[{i}] must be an object')
        labels.append({'text': _clean_text(lab.get('text'), f'card.labels[{i}].text', maximum=120),
                       'price': _clean_number(lab.get('price'), f'card.labels[{i}].price')})
    return {'rows': rows, 'labels': labels}


def validate_heartbeat(payload: Any) -> dict[str, Any]:
    """Validate the heartbeat body from the PC agent; unknown keys are dropped."""
    if not isinstance(payload, dict):
        raise CompanionError('body must be a JSON object')
    as_of = _clean_text(payload.get('as_of'), 'as_of', maximum=64, required=True)
    if _parse_iso(as_of) is None:
        raise CompanionError('as_of must be an ISO datetime')
    tv_ok = payload.get('tv_ok')
    if not isinstance(tv_ok, bool):
        raise CompanionError('tv_ok must be a boolean')
    chart_in = payload.get('chart') or {}
    if not isinstance(chart_in, dict):
        raise CompanionError('chart must be an object')

    studies_in = chart_in.get('studies') or []
    if not isinstance(studies_in, list) or len(studies_in) > 40:
        raise CompanionError('chart.studies must be a list of at most 40 items')
    studies = []
    for i, s in enumerate(studies_in):
        if isinstance(s, str):
            studies.append({'name': _clean_text(s, f'chart.studies[{i}]', maximum=80)})
        elif isinstance(s, dict):
            name = s.get('name') or s.get('title') or ''
            entry = {'name': _clean_text(str(name), f'chart.studies[{i}].name', maximum=80)}
            values = _scalar_map(s.get('values'))
            if values:
                entry['values'] = values
            studies.append(entry)
        else:
            raise CompanionError(f'chart.studies[{i}] must be a string or object')

    drawings_in = chart_in.get('drawings') or []
    if not isinstance(drawings_in, list) or len(drawings_in) > 100:
        raise CompanionError('chart.drawings must be a list of at most 100 items')
    drawings = [_scalar_map(d) if isinstance(d, dict) else {'name': _CTRL.sub(' ', str(d))[:120]} for d in drawings_in]

    events_in = payload.get('events') or []
    if not isinstance(events_in, list) or len(events_in) > 5:
        raise CompanionError('events must be a list of at most 5 items')
    events = []
    for i, ev in enumerate(events_in):
        if not isinstance(ev, dict):
            raise CompanionError(f'events[{i}] must be an object')
        kind = ev.get('kind')
        if kind not in EVENT_KINDS:
            raise CompanionError(f'events[{i}].kind must be setup_watch or info')
        events.append({'kind': kind, 'text': _clean_text(ev.get('text'), f'events[{i}].text', maximum=200, required=True)})

    return {
        'as_of': as_of,
        'tv_ok': tv_ok,
        'card': _safe_card(payload.get('card')),
        'symbol': _clean_text(payload.get('symbol'), 'symbol', maximum=40),
        'timeframe': _clean_text(payload.get('timeframe'), 'timeframe', maximum=16),
        'last_price': _clean_number(payload.get('last_price'), 'last_price'),
        'chart': {
            'visible_range': _scalar_map(chart_in.get('visible_range'), max_keys=4),
            'studies': studies,
            'drawings': drawings,
            'levels': _clean_levels(chart_in.get('levels'), 'chart.levels'),
        },
        'events': events,
    }


# ── job arguments, one validator per kind ─────────────────────────────────

def _args_none(args: dict) -> dict:
    return {}


def _args_optional_index(args: dict) -> dict:
    return {'trade_index': _clean_index(args['trade_index'])} if 'trade_index' in args else {}


def _args_index(args: dict) -> dict:
    if 'trade_index' not in args:
        raise CompanionError('trade_index is required')
    return {'trade_index': _clean_index(args['trade_index'])}


def _args_set_alerts(args: dict) -> dict:
    levels = _clean_levels(args.get('levels'), 'levels', maximum=30)
    if not levels:
        raise CompanionError('levels must not be empty')
    return {'levels': levels}


def _args_mark_done(args: dict) -> dict:
    return {'text': _clean_text(args.get('text'), 'text', maximum=120, required=True)}


def _args_replay_start(args: dict) -> dict:
    text = _clean_text(args.get('date'), 'date', maximum=10, required=True)
    try:
        date.fromisoformat(text)
    except ValueError:
        raise CompanionError('date must be YYYY-MM-DD')
    return {'date': text}


def _args_replay_step(args: dict) -> dict:
    bars = args.get('bars', 1)
    if isinstance(bars, bool) or not isinstance(bars, int) or not 1 <= bars <= 50:
        raise CompanionError('bars must be an integer from 1 to 50')
    return {'bars': bars}


def _args_pine_check(args: dict) -> dict:
    return {'name': _clean_text(args.get('name'), 'name', maximum=80, required=True)}


_ARGS = {
    'screenshot': ({'trade_index'}, _args_optional_index),
    'level_map': (set(), _args_none),
    'set_alerts': ({'levels'}, _args_set_alerts),
    'mark_done': ({'text'}, _args_mark_done),
    'clear_marks': (set(), _args_none),
    'chart_brief': (set(), _args_none),
    'review_trade': ({'trade_index'}, _args_index),
    'replay_start': ({'date'}, _args_replay_start),
    'replay_step': ({'bars'}, _args_replay_step),
    'replay_stop': (set(), _args_none),
    'pine_stats': (set(), _args_none),
    'pine_check': ({'name'}, _args_pine_check),
    'gallery_add': ({'trade_index'}, _args_index),
    'fill_details': ({'trade_index'}, _args_index),
}
assert set(_ARGS) == ALLOWED_KINDS


def validate_request(kind: Any, args: Any) -> tuple[str, dict]:
    if not isinstance(kind, str) or kind not in ALLOWED_KINDS:
        raise CompanionError('unknown job kind')
    if args is None:
        args = {}
    if not isinstance(args, dict):
        raise CompanionError('args must be an object')
    allowed, fn = _ARGS[kind]
    extra = sorted(set(args) - allowed)
    if extra:
        raise CompanionError(f'unexpected args for {kind}: {extra}')
    return kind, fn(args)


# ── the store ─────────────────────────────────────────────────────────────

class CompanionStore:
    """Latest heartbeat (memory only) + job queue (memory, mirrored to DATA_DIR)."""

    def __init__(self, data_dir: Path | None = None):
        self._data_dir = data_dir
        self._lock = threading.RLock()
        self._jobs: dict[str, dict] | None = None
        self._heartbeat: dict | None = None
        self._received_at: datetime | None = None
        self._events: list[dict] = []

    # persistence
    def _path(self) -> Path:
        return Path(self._data_dir if self._data_dir is not None else DATA_DIR) / JOBS_FILE

    def _load(self) -> dict[str, dict]:
        if self._jobs is not None:
            return self._jobs
        jobs: dict[str, dict] = {}
        try:
            raw = json.loads(self._path().read_text(encoding='utf-8'))
            for job in (raw.get('jobs') if isinstance(raw, dict) else []) or []:
                if (isinstance(job, dict) and job.get('kind') in ALLOWED_KINDS
                        and job.get('status') in JOB_STATUSES and isinstance(job.get('id'), str)
                        and _parse_iso(job.get('created_at')) is not None):
                    jobs[job['id']] = job
        except (OSError, ValueError, TypeError, AttributeError):
            jobs = {}
        self._jobs = jobs
        return jobs

    def _save(self) -> None:
        path = self._path()
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            fd, temp_name = tempfile.mkstemp(prefix=f'.{path.name}.', suffix='.tmp', dir=path.parent)
            try:
                with os.fdopen(fd, 'w', encoding='utf-8') as stream:
                    json.dump({'jobs': list((self._jobs or {}).values())}, stream, indent=1, allow_nan=False)
                    stream.write('\n')
                    stream.flush()
                    os.fsync(stream.fileno())
                os.replace(temp_name, path)
            except BaseException:
                try:
                    os.unlink(temp_name)
                except FileNotFoundError:
                    pass
                raise
        except OSError:
            # Persistence is best effort: the queue still works from memory.
            pass

    def _prune(self, now: datetime) -> bool:
        jobs = self._load()
        changed = False
        for job_id, job in list(jobs.items()):
            created = _parse_iso(job.get('created_at'))
            if created is None or (now - created).total_seconds() > JOB_TTL_SECONDS:
                del jobs[job_id]
                changed = True
        if len(jobs) > MAX_STORED:
            finished = sorted((j for j in jobs.values() if j['status'] in ('done', 'error')), key=lambda j: j['created_at'])
            for job in finished[: len(jobs) - MAX_STORED]:
                del jobs[job['id']]
                changed = True
        self._events = [e for e in self._events
                        if (now - (_parse_iso(e['received_at']) or now)).total_seconds() <= EVENT_TTL_SECONDS]
        return changed

    # heartbeat / status
    def heartbeat(self, clean: dict, now: datetime | None = None) -> list[dict]:
        """Store the heartbeat; hand back queued jobs and mark them running."""
        now = now or _now()
        with self._lock:
            changed = self._prune(now)
            self._heartbeat = {k: v for k, v in clean.items() if k != 'events'}
            self._received_at = now
            for ev in clean.get('events') or []:
                self._events.append({**ev, 'received_at': _iso(now)})
            self._events = self._events[-MAX_EVENTS_KEPT:]
            out = []
            for job in sorted(self._load().values(), key=lambda j: j['created_at']):
                if job['status'] == 'queued':
                    job['status'] = 'running'
                    job['updated_at'] = _iso(now)
                    out.append({'id': job['id'], 'kind': job['kind'], 'args': job['args'], 'created_at': job['created_at']})
                    changed = True
            if changed:
                self._save()
            return out

    def _age(self, now: datetime) -> float | None:
        if self._received_at is None:
            return None
        return (now - self._received_at).total_seconds()

    def is_online(self, now: datetime | None = None) -> bool:
        age = self._age(now or _now())
        return age is not None and age <= ONLINE_SECONDS

    def status(self, now: datetime | None = None) -> dict:
        now = now or _now()
        with self._lock:
            self._prune(now)
            hb = self._heartbeat or {}
            online = self.is_online(now)
            return {
                'status': 'ok',
                'online': online,
                'last_seen': _iso(self._received_at) if self._received_at else None,
                'tv_ok': bool(hb.get('tv_ok')) and online,
                'symbol': hb.get('symbol') or None,
                'timeframe': hb.get('timeframe') or None,
                'last_price': hb.get('last_price'),
                'events': [dict(e) for e in self._events],
            }

    def card(self, now: datetime | None = None) -> dict:
        """Latest NOVA Companion card text, with whether the companion is online."""
        now = now or _now()
        with self._lock:
            hb = self._heartbeat or {}
            return {
                'online': self.is_online(now),
                'tv_ok': bool(hb.get('tv_ok')) and self.is_online(now),
                'last_seen': _iso(self._received_at) if self._received_at else None,
                'symbol': hb.get('symbol') or None,
                'last_price': hb.get('last_price'),
                'card': hb.get('card'),
            }

    # jobs
    def enqueue(self, kind: Any, args: Any, now: datetime | None = None) -> dict:
        now = now or _now()
        kind, clean_args = validate_request(kind, args)
        with self._lock:
            if not self.is_online(now):
                raise CompanionError('companion is offline', 409)
            changed = self._prune(now)
            jobs = self._load()
            if sum(1 for j in jobs.values() if j['status'] == 'queued') >= MAX_QUEUED:
                if changed:
                    self._save()
                raise CompanionError('too many queued jobs', 429)
            job_id = uuid.uuid4().hex[:12]
            while job_id in jobs:
                job_id = uuid.uuid4().hex[:12]
            job = {'id': job_id, 'kind': kind, 'args': clean_args, 'status': 'queued',
                   'created_at': _iso(now), 'updated_at': _iso(now), 'result': None, 'error': None}
            jobs[job_id] = job
            self._save()
            return dict(job)

    def get_job(self, job_id: str, now: datetime | None = None) -> dict | None:
        now = now or _now()
        with self._lock:
            if self._prune(now):
                self._save()
            job = self._load().get(str(job_id))
            return dict(job) if job else None

    def submit_result(self, job_id: str, payload: Any, now: datetime | None = None) -> dict:
        now = now or _now()
        if not isinstance(payload, dict):
            raise CompanionError('body must be a JSON object')
        ok = payload.get('ok')
        if not isinstance(ok, bool):
            raise CompanionError('ok must be a boolean')
        extra = sorted(set(payload) - {'ok', 'error', 'result'})
        if extra:
            raise CompanionError(f'unexpected fields: {extra}')
        error = _clean_text(payload.get('error'), 'error', maximum=500) if payload.get('error') is not None else ''
        with self._lock:
            if self._prune(now):
                self._save()
            job = self._load().get(str(job_id))
            if job is None:
                raise CompanionError('job not found', 404)
            if job['status'] in ('done', 'error'):
                raise CompanionError('job already finished', 409)
            job['status'] = 'done' if ok else 'error'
            job['result'] = payload.get('result') if ok else None
            job['error'] = None if ok else (error or 'failed')
            job['updated_at'] = _iso(now)
            self._save()
            return dict(job)

    # chat context
    def chart_context(self, now: datetime | None = None) -> str:
        now = now or _now()
        with self._lock:
            age = self._age(now)
            hb = self._heartbeat
            if hb is None or age is None or age > CONTEXT_STALE_SECONDS or not hb.get('tv_ok'):
                return ''
            symbol = hb.get('symbol') or 'unknown symbol'
            head = f'{symbol} {_timeframe_label(hb.get("timeframe"))}'.strip()
            price = hb.get('last_price')
            line = ("YOUR CHART (live from TradingView on Pedro's PC, read-only): " + head
                    + (f', last {_price(price)}' if price is not None else '') + '.')
            chart = hb.get('chart') or {}
            levels = chart.get('levels') or []
            if levels:
                line += ' Levels: ' + ', '.join(
                    (f"{lv['label']} {_price(lv['price'])}" if lv.get('label') else _price(lv['price'])) for lv in levels[:20]) + '.'
            studies = [s.get('name') for s in chart.get('studies') or [] if s.get('name')]
            if studies:
                line += ' Studies: ' + ', '.join(studies[:12]) + '.'
            recent = [e for e in self._events if e['kind'] == 'setup_watch'
                      and (now - (_parse_iso(e['received_at']) or now)).total_seconds() <= 600]
            if recent:
                line += ' Chart watcher heads-up (not a signal): ' + recent[-1]['text'] + '.'
            line += f' Updated {int(age)} s ago.'
            return line

    def reset(self) -> None:
        """Forget memory state (tests)."""
        with self._lock:
            self._jobs = None
            self._heartbeat = None
            self._received_at = None
            self._events = []


def _price(value: Any) -> str:
    try:
        return format(float(value), ',.2f')
    except (TypeError, ValueError):
        return str(value)


def _timeframe_label(tf: Any) -> str:
    text = str(tf or '').strip()
    if text.isdigit():
        minutes = int(text)
        if minutes and minutes % 60 == 0:
            return f'{minutes // 60}h'
        return f'{minutes}m'
    return text


STORE = CompanionStore()


def chart_context() -> str:
    """'YOUR CHART ...' line for NOVA's chat, or '' when offline or stale (> 120 s)."""
    return STORE.chart_context()
