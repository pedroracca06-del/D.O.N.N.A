"""services/pocket_setup.py -- "Today's setup" for NOVA Pocket, plus setup alerts (2026-12-12).

The companion on Pedro's PC reads the NOVA Companion card off his TradingView chart
(the read-only `tv data tables` / `tv data labels` commands) and sends the raw text
with each heartbeat. This module turns that text into a small structured setup the
phone can show: bias, setup name and time, status, entry / stop / TP1-TP3 and warnings.

When a new setup goes LIVE it sends a Web Push notification to every phone/iPad that
turned on setup alerts in NOVA Pocket. Display and notifications only: nothing here
places, changes or cancels an order, and nothing reads the broker.

Web Push uses the optional `pywebpush` package. The VAPID key pair is created on first
use and kept in DATA_DIR (or read from NOVA_VAPID_PRIVATE_KEY if set). If pywebpush is
missing, alerts are reported as unavailable and everything else keeps working.
"""
from __future__ import annotations

import base64
import json
import os
import re
import tempfile
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urlparse

from core.config import DATA_DIR

SUBS_FILE = 'push_subscriptions.json'
VAPID_FILE = 'push_vapid.json'
NOTIFIED_FILE = 'push_last_setup.json'
MAX_SUBS = 20
SAME_SETUP_HOURS = 20          # a setup key seen again inside this window is not re-sent
VAPID_SUB = 'https://d-o-n-n-a.onrender.com'

# Only real browser push services; anything else is refused (no requests to arbitrary hosts).
PUSH_HOSTS = ('fcm.googleapis.com', 'web.push.apple.com', 'updates.push.services.mozilla.com')
PUSH_HOST_SUFFIXES = ('.push.apple.com', '.push.services.mozilla.com', '.notify.windows.com')

_lock = threading.RLock()
_NUM = r'(-?\d[\d,]*(?:\.\d+)?)'


# ── parsing the card ──────────────────────────────────────────────────────

def _num(text: str | None) -> float | None:
    if not text:
        return None
    try:
        return float(text.replace(',', ''))
    except ValueError:
        return None


def _after(label: str, text: str) -> float | None:
    m = re.search(r'\b' + re.escape(label) + r'\s+' + _NUM, text)
    return _num(m.group(1)) if m else None


def _parts(text: str) -> list[str]:
    return [p.strip() for p in re.split(r'\s{2,}·\s{2,}', text) if p.strip()]


def _parse_setup(line: str, plan: str) -> dict[str, Any] | None:
    """One setup from its card line ("IFVG long  ·  10:25  ·  LIVE  ·  against 4H") and plan line."""
    parts = _parts(line)
    if len(parts) < 3:
        return None
    name_dir = parts[0].split()
    direction = 'long' if 'long' in name_dir else 'short' if 'short' in name_dir else ''
    name = ' '.join(w for w in name_dir if w not in ('long', 'short', 'SMT'))
    status = parts[2]
    low = status.lower()
    state = ('live' if low == 'live' else 'stopped' if low.startswith('stopped')
             else 'no_result' if low.startswith('no result') else 'done' if 'done' in low
             else 'tp' if low.startswith('hit tp') else 'other')
    extras = [p.lower() for p in parts[3:]]
    setup: dict[str, Any] = {
        'name': name, 'direction': direction, 'smt': 'SMT' in name_dir, 'time': parts[1],
        'status': status, 'state': state, 'against_4h': 'against 4h' in extras,
        'with_4h': 'with 4h' in extras, 'ifvg_be': 'ifvg be' in extras,
        'entry': None, 'stop': None, 'tp1': None, 'tp2': None, 'tp3': None, 'rr': None,
    }
    if plan.startswith('entry'):
        setup['entry'] = _after('entry', plan)
        setup['stop'] = _after('stop', plan)
        setup['tp1'] = _after('TP1', plan)
        m = re.search(_NUM + r'R\s*$', plan.strip())
        setup['rr'] = _num(m.group(1)) if m else None
    return setup


def parse_card(rows: list[str] | None, labels: list[dict] | None = None) -> dict[str, Any]:
    """Structured setups from the NOVA Companion card rows (and its chart labels).

    Row layout (services/companion_pine.py): 0 "NOVA | 4H BEARISH ▼", 1 "flips above … · setups read on 5m",
    2 NOVA's setup line (IFVG / 10 AM) or "no setup yet today", 3 its plan line, 4 the odds line (may start with a
    "⚠ … just broke against this trade" warning), 5 the OTE line (this chart's timeframe), 6 the OTE plan line,
    then the stats table and the record rows. TP2/TP3 of the NOVA setup only exist as chart labels while it is live.
    """
    rows = [str(r) for r in (rows or []) if isinstance(r, str)]
    out: dict[str, Any] = {'found': bool(rows), 'bias': None, 'bias_text': '', 'flip': '',
                           'setup': None, 'ote': None, 'warnings': [], 'odds': '', 'record': '', 'ote_record': ''}
    if not rows:
        return out
    head = rows[0]
    if '|' in head:
        out['bias_text'] = head.split('|', 1)[1].strip()
    up = out['bias_text'].upper()
    out['bias'] = 'BULLISH' if 'BULLISH' in up else 'BEARISH' if 'BEARISH' in up else None
    if len(rows) > 1:
        out['flip'] = _parts(rows[1])[0] if _parts(rows[1]) and 'flip' in rows[1] else ''
    for r in rows:
        if r.startswith('NOVA record'):
            out['record'] = r.split(':', 1)[1].strip() if ':' in r else r
        if r.startswith('OTE record'):
            out['ote_record'] = r.split(':', 1)[1].strip() if ':' in r else r
    if len(rows) > 6 and rows[5].startswith('OTE') and 'none on this' not in rows[5]:
        out['ote'] = _parse_setup(rows[5], rows[6])
    if len(rows) < 3 or 'no setup yet' in rows[2].lower():
        return out
    setup = _parse_setup(rows[2], rows[3] if len(rows) > 3 else '')
    if setup is None:
        return out
    for lab in labels or []:
        text = str(lab.get('text') or '') if isinstance(lab, dict) else ''
        m = re.match(r'^(?:✓\s*)?TP([123])\b', text.strip())
        if m:
            price = lab.get('price')
            if isinstance(price, (int, float)):
                setup['tp' + m.group(1)] = float(price)
    if setup['against_4h']:
        out['warnings'].append('Against the 4H bias')
    if len(rows) > 4 and ('odds' in rows[4] or 'broke' in rows[4]):
        odds = rows[4]
        if odds.startswith('⚠'):
            warn, _, rest = odds.partition('  ·  ')
            out['warnings'].append(warn.lstrip('⚠ ').strip())
            odds = rest
        out['odds'] = odds.strip()
    if setup['tp1'] is None and 'none clean' in (rows[3] if len(rows) > 3 else ''):
        out['warnings'].append('No clean TP1')
    out['setup'] = setup
    return out


def _key(s: dict | None) -> str | None:
    return f"{s.get('name')}|{s.get('direction')}|{s.get('time')}" if s else None


def setup_key(parsed: dict, kind: str = 'setup') -> str | None:
    return _key(parsed.get(kind) if isinstance(parsed, dict) else None)


def notification_for(parsed: dict, kind: str = 'setup') -> dict[str, str]:
    s = parsed[kind]
    title = f"NOVA · {s['name']} {s['direction']} at {s['time']}".strip()
    bits = []
    if s.get('entry') is not None:
        bits.append(f"entry {s['entry']:,.2f}")
    if s.get('stop') is not None:
        bits.append(f"stop {s['stop']:,.2f}")
    if s.get('tp1') is not None:
        bits.append(f"TP1 {s['tp1']:,.2f}" + (f" ({s['rr']:g}R)" if s.get('rr') else ''))
    body = '  ·  '.join(bits)
    if kind == 'setup' and parsed.get('warnings'):
        body += '\n⚠ ' + '; '.join(parsed['warnings'])
    if kind == 'ote' and s.get('against_4h'):
        body += '\n⚠ Against the 4H bias'
    return {'title': title, 'body': body or 'New setup on your chart', 'tag': 'nova-' + kind, 'url': '/pocket'}


# ── storage helpers ───────────────────────────────────────────────────────

def _data_dir() -> Path:
    return Path(DATA_DIR)


def _read(name: str, default: Any) -> Any:
    try:
        return json.loads((_data_dir() / name).read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return default


def _write(name: str, value: Any) -> None:
    path = _data_dir() / name
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=f'.{name}.', suffix='.tmp', dir=path.parent)
    try:
        with os.fdopen(fd, 'w', encoding='utf-8') as fh:
            json.dump(value, fh, indent=2)
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


# ── Web Push ──────────────────────────────────────────────────────────────

def push_available() -> bool:
    try:
        import pywebpush  # noqa: F401
        import py_vapid  # noqa: F401
    except Exception:
        return False
    return True


def _b64url(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b'=').decode('ascii')


def _vapid_pem() -> bytes:
    env = (os.getenv('NOVA_VAPID_PRIVATE_KEY') or '').strip()
    if env:
        return env.replace('\\n', '\n').encode('ascii')
    with _lock:
        stored = _read(VAPID_FILE, {})
        if isinstance(stored, dict) and stored.get('private_pem'):
            return str(stored['private_pem']).encode('ascii')
        from cryptography.hazmat.primitives import serialization
        from cryptography.hazmat.primitives.asymmetric import ec
        key = ec.generate_private_key(ec.SECP256R1())
        pem = key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                                serialization.NoEncryption())
        _write(VAPID_FILE, {'private_pem': pem.decode('ascii'),
                            'created_at': datetime.now(timezone.utc).isoformat()})
        return pem


def public_key() -> str:
    """applicationServerKey for the browser: the uncompressed P-256 point, base64url."""
    from cryptography.hazmat.primitives import serialization
    key = serialization.load_pem_private_key(_vapid_pem(), password=None)
    raw = key.public_key().public_bytes(serialization.Encoding.X962,
                                        serialization.PublicFormat.UncompressedPoint)
    return _b64url(raw)


def valid_endpoint(endpoint: Any) -> bool:
    if not isinstance(endpoint, str) or len(endpoint) > 1024:
        return False
    try:
        url = urlparse(endpoint)
    except ValueError:
        return False
    host = (url.hostname or '').lower()
    return (url.scheme == 'https' and not url.username and url.port in (None, 443)
            and (host in PUSH_HOSTS or host.endswith(PUSH_HOST_SUFFIXES)))


def clean_subscription(value: Any) -> dict:
    if not isinstance(value, dict):
        raise ValueError('subscription must be an object')
    endpoint = value.get('endpoint')
    keys = value.get('keys')
    if not valid_endpoint(endpoint):
        raise ValueError('endpoint is not a known browser push service')
    if not isinstance(keys, dict):
        raise ValueError('keys must be an object')
    p256dh, auth = keys.get('p256dh'), keys.get('auth')
    for label, v, mx in (('p256dh', p256dh, 200), ('auth', auth, 64)):
        if not isinstance(v, str) or not v or len(v) > mx or not re.fullmatch(r'[A-Za-z0-9_\-=]+', v):
            raise ValueError(f'keys.{label} is invalid')
    return {'endpoint': endpoint, 'keys': {'p256dh': p256dh, 'auth': auth}}


def subscriptions() -> list[dict]:
    subs = _read(SUBS_FILE, [])
    return [s for s in subs if isinstance(s, dict) and valid_endpoint(s.get('endpoint'))] if isinstance(subs, list) else []


def add_subscription(sub: dict) -> int:
    with _lock:
        subs = [s for s in subscriptions() if s['endpoint'] != sub['endpoint']]
        subs.append({**sub, 'added_at': datetime.now(timezone.utc).isoformat()})
        subs = subs[-MAX_SUBS:]
        _write(SUBS_FILE, subs)
        return len(subs)


def remove_subscription(endpoint: str) -> int:
    with _lock:
        subs = [s for s in subscriptions() if s['endpoint'] != endpoint]
        _write(SUBS_FILE, subs)
        return len(subs)


def _default_sender(sub: dict, payload: str) -> int:
    from py_vapid import Vapid
    from pywebpush import WebPushException, webpush
    try:
        resp = webpush(subscription_info={'endpoint': sub['endpoint'], 'keys': sub['keys']},
                       data=payload, vapid_private_key=Vapid.from_pem(_vapid_pem()),
                       vapid_claims={'sub': VAPID_SUB}, ttl=600, timeout=10)
        return int(getattr(resp, 'status_code', 201) or 201)
    except WebPushException as exc:
        return int(getattr(getattr(exc, 'response', None), 'status_code', 0) or 0)


SENDER: Callable[[dict, str], int] = _default_sender
BACKGROUND = True   # tests switch this off to send inline


def send_to_all(message: dict) -> dict:
    """Send one notification to every saved device; drop devices the push service says are gone."""
    payload = json.dumps(message)
    sent, gone = 0, []
    for sub in subscriptions():
        try:
            code = SENDER(sub, payload)
        except Exception:
            code = 0
        if code in (404, 410):
            gone.append(sub['endpoint'])
        elif 200 <= code < 300:
            sent += 1
    for endpoint in gone:
        remove_subscription(endpoint)
    return {'sent': sent, 'removed': len(gone)}


def should_notify(parsed: dict, now: datetime | None = None, kind: str = 'setup') -> bool:
    """True once per new LIVE setup of this kind ('setup' = IFVG / 10 AM, 'ote'); recorded so repeats do not re-send."""
    s = parsed.get(kind) if isinstance(parsed, dict) else None
    key = _key(s)
    if not key or s.get('state') != 'live':
        return False
    now = now or datetime.now(timezone.utc)
    with _lock:
        last = _read(NOTIFIED_FILE, {})
        if not isinstance(last, dict):
            last = {}
        mine = last.get(kind) if isinstance(last.get(kind), dict) else (last if kind == 'setup' and 'key' in last else {})
        if mine.get('key') == key:
            try:
                then = datetime.fromisoformat(str(mine.get('at')))
                if (now - then).total_seconds() < SAME_SETUP_HOURS * 3600:
                    return False
            except ValueError:
                pass
        last = {k: v for k, v in last.items() if k in ('setup', 'ote')}
        last[kind] = {'key': key, 'at': now.isoformat()}
        _write(NOTIFIED_FILE, last)
    return True


def on_heartbeat(card: dict | None, *, background: bool | None = None) -> bool:
    """Called with each companion heartbeat. Returns True when an alert was started."""
    if not card:
        return False
    try:  # TradingView's own alerts are flowing (services/tv_alerts.py): they send, so no double pings
        from services import tv_alerts
        if tv_alerts.active():
            return False
    except Exception:
        pass
    parsed = parse_card(card.get('rows'), card.get('labels'))
    sent = False
    for kind in ('setup', 'ote'):
        if not should_notify(parsed, kind=kind) or not subscriptions():
            continue
        message = notification_for(parsed, kind)
        if BACKGROUND if background is None else background:
            threading.Thread(target=send_to_all, args=(message,), daemon=True).start()
        else:
            send_to_all(message)
        sent = True
    return sent
