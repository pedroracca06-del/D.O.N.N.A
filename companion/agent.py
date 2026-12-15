"""Polling loop connecting NOVA's companion queue to the allowlisted tv CLI."""
from __future__ import annotations

import json
import logging
from logging.handlers import RotatingFileHandler
import os
import re
from pathlib import Path
import signal
import time as time_module
from datetime import datetime, time, timedelta, timezone
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo

from companion.daily import DailyReport
from companion.fills import FillSync
from companion.jobs import JobHandlers, _bar_datetime, _items, _number
from companion.tv import CompanionError, TvRunner


ROOT = Path(__file__).resolve().parent
STATE_DIR = ROOT / "state"
TOKEN_FILE = STATE_DIR / "token.txt"
PID_FILE = STATE_DIR / "agent.pid"
LOG_FILE = STATE_DIR / "agent.log"
ET = ZoneInfo("America/New_York")


class NovaClient:
    def __init__(self, base_url: str, token: str, *, timeout: int = 20):
        self.base_url = base_url.rstrip("/")
        self.token = token
        self.timeout = timeout

    def _request(self, method: str, path: str, body: dict | None = None, *, text: bool = False):
        data = None if body is None else json.dumps(body, separators=(",", ":")).encode("utf-8")
        headers = {"Accept": "text/plain" if text else "application/json"}
        if data is not None:
            headers["Content-Type"] = "application/json"
        if path.startswith(("/companion/heartbeat", "/companion/fills")) or "/companion/jobs/" in path:
            headers["X-Nova-Companion-Token"] = self.token
        request = Request(self.base_url + path, data=data, headers=headers, method=method)
        try:
            with urlopen(request, timeout=self.timeout) as response:
                raw = response.read().decode("utf-8")
        except (HTTPError, URLError, TimeoutError, OSError) as exc:
            raise CompanionError(f"NOVA request failed ({getattr(exc, 'code', 'offline')})") from None
        if text:
            return raw
        try:
            parsed = json.loads(raw)
        except json.JSONDecodeError:
            raise CompanionError("NOVA returned invalid JSON") from None
        if not isinstance(parsed, dict):
            raise CompanionError("NOVA returned an invalid response")
        return parsed

    def get_json(self, path: str) -> dict:
        return self._request("GET", path)

    def get_text(self, path: str) -> str:
        return self._request("GET", path, text=True)

    def post_json(self, path: str, body: dict) -> dict:
        return self._request("POST", path, body)


class SetupWatch:
    """Deterministic, heads-up-only detection with per-kind cooldowns."""

    COOLDOWN = timedelta(minutes=10)

    def __init__(self):
        self.last_sent: dict[str, datetime] = {}

    def _emit(self, kind: str, text_value: str, now: datetime, events: list[dict]) -> None:
        previous = self.last_sent.get(kind)
        if previous is None or now - previous >= self.COOLDOWN:
            events.append({"kind": "setup_watch", "text": text_value})
            self.last_sent[kind] = now

    def detect(self, raw_bars: list[dict], now: datetime | None = None) -> list[dict]:
        now = (now or datetime.now(ET)).astimezone(ET)
        if now.weekday() >= 5 or not time(9, 45) <= now.time() <= time(10, 20):
            return []
        bars = sorted(((dt, bar) for bar in raw_bars if (dt := _bar_datetime(bar)) is not None
                       and dt.date() == now.date()), key=lambda pair: pair[0])
        before = [(dt, bar) for dt, bar in bars if time(9, 45) <= dt.time() < time(10)]
        after = [(dt, bar) for dt, bar in bars if time(10) <= dt.time() <= now.time()]
        if not before or not after:
            return []
        open10 = _number(after[0][1].get("open"))
        pre_highs = [_number(bar.get("high")) for _, bar in before]
        pre_lows = [_number(bar.get("low")) for _, bar in before]
        pre_highs = [value for value in pre_highs if value is not None]
        pre_lows = [value for value in pre_lows if value is not None]
        if open10 is None or not pre_highs or not pre_lows:
            return []
        pre_high, pre_low = max(pre_highs), min(pre_lows)
        events: list[dict] = []

        swept_low = swept_high = False
        prior_close = None
        for _, bar in after:
            high, low, close = (_number(bar.get(key)) for key in ("high", "low", "close"))
            if high is None or low is None or close is None:
                continue
            swept_low = swept_low or low < pre_low
            swept_high = swept_high or high > pre_high
            crossed_up = swept_low and close > open10 and (prior_close is None or prior_close <= open10)
            crossed_down = swept_high and close < open10 and (prior_close is None or prior_close >= open10)
            if crossed_up:
                self._emit("open_cross", "Possible 10 AM reversal forming: price back above the open after taking the pre-10:00 low.", now, events)
                break
            if crossed_down:
                self._emit("open_cross", "Possible 10 AM reversal forming: price back below the open after taking the pre-10:00 high.", now, events)
                break
            prior_close = close

        # Fresh three-candle gap, followed by a body close through it, only
        # after a pre-10:00 extreme has been swept.
        if swept_low or swept_high:
            plain = [bar for _, bar in after]
            for index in range(2, len(plain)):
                left, fresh = plain[index - 2], plain[index]
                left_high, left_low = _number(left.get("high")), _number(left.get("low"))
                fresh_high, fresh_low = _number(fresh.get("high")), _number(fresh.get("low"))
                if None in (left_high, left_low, fresh_high, fresh_low):
                    continue
                if fresh_low > left_high:
                    gap_edge, direction = left_high, "below"
                    later = plain[index + 1:]
                    hit = any((_number(bar.get("close")) or float("inf")) < gap_edge for bar in later)
                elif fresh_high < left_low:
                    gap_edge, direction = left_low, "above"
                    later = plain[index + 1:]
                    hit = any((_number(bar.get("close")) or float("-inf")) > gap_edge for bar in later)
                else:
                    continue
                if hit:
                    self._emit("ifvg", f"Possible IFVG forming after a sweep: a body closed {direction} a fresh fair value gap.", now, events)
                    break
        return events


def load_config() -> tuple[str, str]:
    url = (os.getenv("NOVA_URL") or "https://d-o-n-n-a.onrender.com").strip()
    token = (os.getenv("NOVA_COMPANION_TOKEN") or "").strip()
    if not token:
        try:
            token = TOKEN_FILE.read_text(encoding="utf-8").strip()
        except OSError:
            token = ""
    if not token:
        raise CompanionError("NOVA_COMPANION_TOKEN is unset and companion/state/token.txt is missing")
    return url, token


def configure_logging() -> logging.Logger:
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    logger = logging.getLogger("nova.companion")
    logger.setLevel(logging.INFO)
    logger.handlers.clear()
    handler = RotatingFileHandler(LOG_FILE, maxBytes=1_000_000, backupCount=3, encoding="utf-8")
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
    logger.addHandler(handler)
    return logger


def _extract_price(quote: dict) -> float | None:
    return next((_number(quote.get(key)) for key in ("price", "last_price", "last", "close")
                 if _number(quote.get(key)) is not None), None)


def _pine_levels(result: dict) -> list[dict]:
    levels = []
    for item in _items(result, "levels", "lines", "data"):
        price = _number(item.get("price") or item.get("value"))
        if price is not None:
            levels.append({"price": price, "label": str(item.get("label") or item.get("text") or "Pine level")[:60]})
    return levels[:60]


def _nova_card(tables: dict) -> dict | None:
    """Rows of the NOVA Companion card from `tv data tables` (read-only), or None."""
    for study in _items(tables, "studies"):
        if "NOVA Companion" not in str(study.get("name") or ""):
            continue
        for table in study.get("tables") or []:
            rows = [str(r)[:240] for r in (table.get("rows") or []) if isinstance(r, str)][:30] if isinstance(table, dict) else []
            if rows and rows[0].startswith("NOVA"):
                return {"rows": rows, "labels": []}
    return None


def _card_labels(result: dict) -> list[dict]:
    """Entry / stop / TP labels of the live setup from `tv data labels` (read-only)."""
    out = []
    for study in _items(result, "studies"):
        if "NOVA Companion" not in str(study.get("name") or ""):
            continue
        for item in study.get("labels") or []:
            text = str(item.get("text") or "").strip() if isinstance(item, dict) else ""
            price = _number(item.get("price")) if isinstance(item, dict) else None
            if price is not None and re.match(r"^(?:✓\s*)?(?:TP[123]|entry|stop)\b", text):
                out.append({"text": text[:120], "price": price})
    return out[:40]


class CompanionAgent:
    def __init__(self, tv: TvRunner, nova: NovaClient, handlers: JobHandlers,
                 logger: logging.Logger, watch: SetupWatch | None = None, fills: FillSync | None = None,
                 daily: DailyReport | None = None):
        self.tv, self.nova, self.handlers, self.logger = tv, nova, handlers, logger
        self.watch = watch or SetupWatch()
        self.fills = fills
        self.daily = daily
        self.stopping = False

    def run_once(self) -> int:
        events: list[dict] = []
        tv_ok = True
        state: dict[str, Any] = {}
        quote: dict[str, Any] = {}
        drawings: list[dict] = []
        levels: list[dict] = []
        card: dict | None = None
        try:
            self.tv.run("health")
            state = self.tv.run("chart_state")
            quote = self.tv.run("quote")
            # optional extras: one failing read must not mark TradingView as offline
            try:
                drawings = _items(self.tv.run("draw_list"), "shapes", "drawings")[:100]
            except Exception as exc:
                self.logger.info("Drawings unavailable: %s", self.handlers._safe(exc))
            try:
                levels = _pine_levels(self.tv.run("data_pine_lines", "--filter", "NOVA"))
            except Exception as exc:
                self.logger.info("NOVA levels unavailable: %s", self.handlers._safe(exc))
            try:  # NOVA Companion card for "Today's setup" in NOVA Pocket
                card = _nova_card(self.tv.run("data_pine_tables", "--filter", "NOVA Companion"))
                if card and len(card["rows"]) > 2 and "LIVE" in card["rows"][2]:
                    card["labels"] = _card_labels(self.tv.run("data_pine_labels", "--filter", "NOVA Companion", "--max", "80"))
            except Exception as exc:
                self.logger.info("NOVA card unavailable: %s", self.handlers._safe(exc))
            if str(state.get("resolution") or state.get("timeframe") or "") == "1":
                bars = _items(self.tv.run("data_ohlcv", "--count", "120"), "bars", "data", "ohlcv")
                events = self.watch.detect(bars)
        except Exception as exc:
            tv_ok = False
            self.logger.warning("TradingView unavailable: %s", self.handlers._safe(exc))

        heartbeat = {
            "as_of": datetime.now(timezone.utc).isoformat(), "tv_ok": tv_ok,
            "symbol": str(state.get("symbol") or ""),
            "timeframe": str(state.get("resolution") or state.get("timeframe") or ""),
            "last_price": _extract_price(quote),
            "chart": {"visible_range": {}, "studies": state.get("studies") or [],
                      "drawings": drawings, "levels": levels},
            "events": events,
        }
        if card:
            heartbeat["card"] = card
        response = self.nova.post_json("/companion/heartbeat", heartbeat)
        for job in response.get("jobs") or []:
            if not isinstance(job, dict) or not isinstance(job.get("id"), str):
                continue
            result = self.handlers.handle(str(job.get("kind") or ""), job.get("args") or {})
            self.nova.post_json(f"/companion/jobs/{job['id']}/result", result)
        # auto-log: trades taken in TradingView (Paper Trading or Tradovate) land in the journal
        if tv_ok and self.fills is not None:
            try:
                self.fills.maybe_sync()
            except Exception as exc:
                self.logger.info("Trade auto-log skipped: %s", self.handlers._safe(exc))
        # after the close: today's "You vs NOVA" in the Journal (2026-12-15)
        if tv_ok and self.daily is not None:
            try:
                self.daily.maybe_run()
            except Exception as exc:
                self.logger.info("Daily review skipped: %s", self.handlers._safe(exc))
        return 10 if tv_ok else 60

    def run_forever(self) -> None:
        while not self.stopping:
            try:
                delay = self.run_once()
            except Exception as exc:
                self.logger.error("Companion cycle failed: %s", self.handlers._safe(exc))
                delay = 60
            deadline = time_module.monotonic() + delay
            while not self.stopping and time_module.monotonic() < deadline:
                time_module.sleep(min(1, deadline - time_module.monotonic()))


def main() -> int:
    logger = configure_logging()
    try:
        url, token = load_config()
    except CompanionError as exc:
        logger.error("Configuration error: %s", exc)
        return 2
    tv = TvRunner(redactions=(token,))
    nova = NovaClient(url, token)
    handlers = JobHandlers(tv, nova, state_dir=STATE_DIR, secrets=(token,))
    def screenshot_trades(indexes: list[int]) -> None:
        # the chart right after the trade closed (auto-log runs every ~30 s), attached to the journal trade
        for index in indexes:
            handlers._capture_and_upload(index)
            logger.info("Chart screenshot attached to trade %s", index)

    agent = CompanionAgent(tv, nova, handlers, logger,
                           fills=FillSync(nova, logger, STATE_DIR, on_added=screenshot_trades),
                           daily=DailyReport(nova, logger, STATE_DIR))
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    PID_FILE.write_text(str(os.getpid()) + "\n", encoding="ascii")

    def stop(*_args):
        agent.stopping = True

    signal.signal(signal.SIGINT, stop)
    signal.signal(signal.SIGTERM, stop)
    logger.info("NOVA companion started")
    try:
        agent.run_forever()
    finally:
        try:
            if PID_FILE.read_text(encoding="ascii").strip() == str(os.getpid()):
                PID_FILE.unlink()
        except OSError:
            pass
        logger.info("NOVA companion stopped")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

