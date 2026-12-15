"""services/tv_alerts.py -- TradingView alerts from NOVA Companion, passed on to NOVA Pocket (2026-12-15).

Pedro sets ONE TradingView alert on the NOVA Companion indicator ("Any alert() function call") with NOVA's webhook
URL. TradingView's own servers send the alert text here, so it works with his PC and TradingView closed. Each alert
becomes a Web Push to every device that turned on setup alerts in NOVA Pocket (phone, iPad, the PC's browser), and the
last few are kept for GET /companion/tv-alerts. Notifications only: nothing here places, changes or cancels an order.

The webhook URL carries a key (?key=...). Only its SHA-256 is in the code; the key itself is in Pedro's
NOVA-Work-Progress/_private/tv_alert_key.txt. NOVA_TV_ALERT_KEY, when set on the server, replaces it.
"""
from __future__ import annotations

import hashlib
import hmac
import os
import threading
from datetime import datetime, timedelta, timezone

from services import pocket_setup

KEY_SHA256 = 'b883748ca553ba98c2cd71f25fcb56b9968d85bbd70d3e9558e367899fdf05c8'
ALERTS_FILE = 'tv_alerts.json'
KEEP = 30                  # alerts kept for the list
SAME_TEXT_MINUTES = 10     # the same text again inside this window is not re-sent
ACTIVE_HOURS = 24          # while TradingView alerts arrive, the PC heartbeat does not send its own (no doubles)
MAX_BYTES = 4000

_lock = threading.RLock()


def key_ok(key: str | None) -> bool:
    if not key or len(key) > 200:
        return False
    env = (os.getenv('NOVA_TV_ALERT_KEY') or '').strip()
    if env:
        return hmac.compare_digest(key.encode('utf-8'), env.encode('utf-8'))
    return hmac.compare_digest(hashlib.sha256(key.encode('utf-8')).hexdigest(), KEY_SHA256)


def parse(text: str) -> list[dict]:
    """'NOVA · IFVG long 1m 10:27 · entry 26302.25 · stop 26220.50 · TP1 26545.00 (3.0R) · MNQ1!' -> title + body.

    One line per setup (two setups on one candle arrive as two lines). Any other text is passed on as it is."""
    out = []
    for line in (text or '').splitlines():
        parts = [p.strip() for p in line.split('·') if p.strip()]
        if len(parts) < 2 or parts[0] != 'NOVA':
            continue
        out.append({'title': ('NOVA · ' + parts[1])[:120], 'body': '  ·  '.join(parts[2:])[:300] or 'New setup on your chart'})
    if not out and (text or '').strip():
        out.append({'title': 'NOVA', 'body': text.strip()[:300]})
    return out


def _load() -> list:
    rows = pocket_setup._read(ALERTS_FILE, [])
    return [r for r in rows if isinstance(r, dict)] if isinstance(rows, list) else []


def list_alerts() -> list[dict]:
    return list(reversed(_load()))


def active(now: datetime | None = None) -> bool:
    """True when a TradingView alert arrived in the last ACTIVE_HOURS."""
    rows = _load()
    if not rows:
        return False
    try:
        last = datetime.fromisoformat(str(rows[-1].get('at')))
    except ValueError:
        return False
    return (now or datetime.now(timezone.utc)) - last < timedelta(hours=ACTIVE_HOURS)


def receive(text: str, now: datetime | None = None, background: bool | None = None) -> dict:
    """Store the alert and push it to every subscribed device. Returns what happened."""
    now = now or datetime.now(timezone.utc)
    items = parse(text)
    if not items:
        return {'status': 'empty', 'sent': False}
    raw = (text or '').strip()[:MAX_BYTES]
    with _lock:
        rows = _load()
        for r in reversed(rows):
            try:
                then = datetime.fromisoformat(str(r.get('at')))
            except ValueError:
                continue
            if now - then >= timedelta(minutes=SAME_TEXT_MINUTES):
                break
            if r.get('text') == raw:
                return {'status': 'repeat', 'sent': False}
        rows.append({'at': now.isoformat(), 'text': raw, 'items': items})
        pocket_setup._write(ALERTS_FILE, rows[-KEEP:])
    devices = len(pocket_setup.subscriptions())
    if devices:
        messages = [{**it, 'tag': 'nova-tv-' + str(abs(hash(it['title'])) % 100000), 'url': '/pocket'} for it in items]

        def _send() -> None:
            for m in messages:
                pocket_setup.send_to_all(m)
        if pocket_setup.BACKGROUND if background is None else background:
            threading.Thread(target=_send, daemon=True).start()
        else:
            _send()
    return {'status': 'ok', 'sent': bool(devices), 'devices': devices, 'setups': len(items)}
