"""Allowlisted NOVA companion job handlers, designed for fake-backed tests."""
from __future__ import annotations

import base64
from datetime import datetime, time, timedelta
import json
import math
from pathlib import Path
import re
from typing import Any, Callable
from zoneinfo import ZoneInfo


ET = ZoneInfo("America/New_York")
PINE_NAMES = frozenset({"NOVA Companion", "NOVA Stats"})


def _items(result: dict, *keys: str) -> list[dict]:
    for key in keys:
        value = result.get(key)
        if isinstance(value, list):
            return [item for item in value if isinstance(item, dict)]
    return []


def _number(value: Any) -> float | None:
    if isinstance(value, bool):
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def _bar_datetime(bar: dict) -> datetime | None:
    raw = bar.get("time") or bar.get("timestamp")
    try:
        if isinstance(raw, (int, float)):
            stamp = float(raw) / (1000 if raw > 10_000_000_000 else 1)
            return datetime.fromtimestamp(stamp, ET)
        parsed = datetime.fromisoformat(str(raw).replace("Z", "+00:00"))
        return (parsed if parsed.tzinfo else parsed.replace(tzinfo=ET)).astimezone(ET)
    except (ValueError, TypeError, OSError):
        return None


def _title_from_source(source: str) -> str | None:
    match = re.search(r"\b(?:indicator|strategy|library)\s*\(\s*(['\"])(.*?)\1", source)
    return match.group(2) if match else None


class JobHandlers:
    KINDS = frozenset({
        "screenshot", "level_map", "set_alerts", "mark_done", "clear_marks",
        "chart_brief", "review_trade", "fill_details", "replay_start", "replay_step",
        "replay_stop", "pine_stats", "pine_check", "gallery_add",
    })

    def __init__(self, tv, nova, *, state_dir: str | Path, now: Callable[[], float] | None = None,
                 secrets: tuple[str, ...] = ()):
        self.tv = tv
        self.nova = nova
        self.state_dir = Path(state_dir)
        self.now = now or (lambda: datetime.now().timestamp())
        self.secrets = tuple(secret for secret in secrets if secret)

    def _safe(self, exc: object) -> str:
        text = str(exc) or type(exc).__name__
        for secret in self.secrets:
            text = text.replace(secret, "[REDACTED]")
        return text[:1000]

    def handle(self, kind: str, args: dict | None) -> dict:
        if kind not in self.KINDS:
            return {"ok": False, "error": "unknown job kind"}
        try:
            result = getattr(self, f"_handle_{kind}")(args or {})
            return {"ok": True, "result": result}
        except Exception as exc:  # each job becomes an error result; the loop continues
            return {"ok": False, "error": self._safe(exc)}

    def _capture_and_upload(self, trade_index: Any) -> dict:
        if isinstance(trade_index, bool) or not isinstance(trade_index, int) or trade_index < 0:
            raise ValueError("trade_index is required to upload a screenshot")
        filename = f"nova_{trade_index}_{int(self.now())}"
        shot = self.tv.run("capture_screenshot", "--region", "chart", "--output", filename)
        path = Path(str(shot.get("file_path", "")))
        if not path.is_file():
            raise ValueError("TradingView did not return a screenshot file")
        mime = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".webp": "image/webp"}.get(path.suffix.lower())
        if mime is None:
            raise ValueError("unsupported screenshot type")
        body = {
            "index": trade_index, "filename": path.name, "mime_type": mime,
            "data_base64": base64.b64encode(path.read_bytes()).decode("ascii"),
        }
        uploaded = self.nova.post_json("/journal/screenshot/upload", body)
        return {"trade_index": trade_index, "url": uploaded.get("url"), "uploaded": True}

    def _handle_screenshot(self, args: dict) -> dict:
        return self._capture_and_upload(args.get("trade_index"))

    def _handle_gallery_add(self, args: dict) -> dict:
        return self._capture_and_upload(args.get("trade_index"))

    def _bars(self, count: int = 500) -> list[dict]:
        return _items(self.tv.run("data_ohlcv", "--count", str(count)), "bars", "data", "ohlcv")

    def _level_map(self) -> list[dict]:
        dated = [(dt, bar) for bar in self._bars() if (dt := _bar_datetime(bar)) is not None]
        if not dated:
            raise ValueError("OHLCV did not contain dated bars")
        current_day = max(dt.date() for dt, _ in dated)
        prior_days = sorted({dt.date() for dt, _ in dated if dt.date() < current_day})

        levels: list[dict] = []
        if prior_days:
            previous = [bar for dt, bar in dated if dt.date() == prior_days[-1]]
            levels.extend([
                {"price": max(float(bar["high"]) for bar in previous), "label": "PDH"},
                {"price": min(float(bar["low"]) for bar in previous), "label": "PDL"},
            ])
        regular = [bar for dt, bar in dated if dt.date() == current_day and time(9, 30) <= dt.time() <= time(16)]
        overnight_start = datetime.combine(current_day - timedelta(days=1), time(18), ET)
        overnight_end = datetime.combine(current_day, time(9, 30), ET)
        overnight = [bar for dt, bar in dated if overnight_start <= dt < overnight_end]
        for bars, high_label, low_label in (
            (regular, "Session high", "Session low"), (overnight, "Overnight high", "Overnight low"),
        ):
            if bars:
                levels.extend([
                    {"price": max(float(bar["high"]) for bar in bars), "label": high_label},
                    {"price": min(float(bar["low"]) for bar in bars), "label": low_label},
                ])

        drawings = _items(self.tv.run("draw_list"), "shapes", "drawings")
        for drawing in drawings:
            if "horizontal" not in str(drawing.get("name") or drawing.get("type") or "").lower():
                continue
            price = _number(drawing.get("price"))
            if price is None and isinstance(drawing.get("points"), list) and drawing["points"]:
                price = _number(drawing["points"][0].get("price"))
            if price is not None:
                levels.append({"price": price, "label": str(drawing.get("text") or "Pedro level")[:60]})

        unique: list[dict] = []
        seen = set()
        for level in levels:
            key = (round(float(level["price"]), 8), level["label"])
            if key not in seen:
                seen.add(key)
                unique.append({"price": float(level["price"]), "label": level["label"]})
        return unique

    def _handle_level_map(self, args: dict) -> list[dict]:
        return self._level_map()

    def _handle_set_alerts(self, args: dict) -> dict:
        existing = _items(self.tv.run("alert_list"), "alerts")
        names = {str(alert.get("name") or alert.get("message") or "") for alert in existing}
        created, skipped = [], []
        for level in args.get("levels") or []:
            name = f"NOVA {str(level.get('label') or 'level')[:50]}"
            if name in names:
                skipped.append(name)
                continue
            price = _number(level.get("price"))
            if price is None:
                raise ValueError("alert price must be numeric")
            self.tv.run("alert_create", "--price", str(price), "--condition", "crossing", "--message", name)
            names.add(name)
            created.append(name)
        return {"created": created, "skipped": skipped}

    @property
    def _marks_path(self) -> Path:
        return self.state_dir / "drawings.json"

    def _load_mark_ids(self) -> list[str]:
        try:
            value = json.loads(self._marks_path.read_text(encoding="utf-8"))
            return [item for item in value if isinstance(item, str)] if isinstance(value, list) else []
        except (OSError, ValueError):
            return []

    def _save_mark_ids(self, ids: list[str]) -> None:
        self.state_dir.mkdir(parents=True, exist_ok=True)
        self._marks_path.write_text(json.dumps(ids, indent=1) + "\n", encoding="utf-8")

    def _current_price(self) -> float:
        quote = self.tv.run("quote")
        for key in ("price", "last_price", "last", "close"):
            if (value := _number(quote.get(key))) is not None:
                return value
        return 0.0

    def _handle_mark_done(self, args: dict) -> dict:
        text_value = "NOVA " + str(args.get("text") or "done")[:110]
        made = self.tv.run("draw_shape", "--type", "text", "--time", str(int(self.now())),
                           "--price", str(self._current_price()), "--text", text_value)
        entity_id = made.get("entity_id")
        if not isinstance(entity_id, str) or not entity_id:
            raise ValueError("TradingView did not return the NOVA drawing id")
        ids = self._load_mark_ids()
        if entity_id not in ids:
            ids.append(entity_id)
            self._save_mark_ids(ids)
        return {"entity_id": entity_id, "text": text_value}

    def _handle_clear_marks(self, args: dict) -> dict:
        recorded = self._load_mark_ids()
        visible = {str(item.get("id") or item.get("entity_id")) for item in _items(
            self.tv.run("draw_list"), "shapes", "drawings")}
        removed = []
        for entity_id in recorded:
            if entity_id in visible:
                self.tv.run("draw_remove", entity_id)
                removed.append(entity_id)
        self._save_mark_ids([item for item in recorded if item not in removed])
        return {"removed": removed}

    def _handle_chart_brief(self, args: dict) -> dict:
        state = self.tv.run("chart_state")
        quote = self.tv.run("quote")
        bars = self._bars(30)
        levels = self._level_map()
        price = next((_number(quote.get(key)) for key in ("price", "last_price", "last", "close")
                      if _number(quote.get(key)) is not None), None)
        highs = [_number(bar.get("high")) for bar in bars]
        lows = [_number(bar.get("low")) for bar in bars]
        highs = [value for value in highs if value is not None]
        lows = [value for value in lows if value is not None]
        relations = [] if price is None else [f"{level['label']} {'above' if level['price'] > price else 'below'}" for level in levels[:8]]
        studies = [str(item.get("name") or item.get("title")) for item in state.get("studies", []) if isinstance(item, dict)]
        text_value = (f"{state.get('symbol', '')} {state.get('resolution', state.get('timeframe', ''))}m; "
                      f"last {price}; 30-bar range {min(lows) if lows else '-'}-{max(highs) if highs else '-'}; "
                      f"levels: {', '.join(relations) or 'none'}; studies: {', '.join(studies) or 'none'}")
        return {"text": text_value, "levels": levels}

    def _trade(self, index: Any) -> tuple[int, dict]:
        if isinstance(index, bool) or not isinstance(index, int):
            raise ValueError("trade_index must be an integer")
        trades = self.nova.get_json("/journal/data").get("trades") or []
        if not 0 <= index < len(trades) or not isinstance(trades[index], dict):
            raise ValueError("trade_index is out of range")
        return index, trades[index]

    def _bars_for_trade(self, trade: dict) -> list[dict]:
        trade_day = str(trade.get("trade_date") or "")
        return [bar for bar in self._bars() if (dt := _bar_datetime(bar)) is not None and dt.date().isoformat() == trade_day]

    def _handle_review_trade(self, args: dict) -> dict:
        index, trade = self._trade(args.get("trade_index"))
        return {"trade_index": index, "trade": trade, "bars": self._bars_for_trade(trade)}

    @staticmethod
    def _minute_close(bars: list[dict], day: str, raw_time: Any) -> float | None:
        match = re.search(r"(\d{1,2}):(\d{2})", str(raw_time or ""))
        if not match:
            return None
        target = (int(match.group(1)), int(match.group(2)))
        for bar in bars:
            dt = _bar_datetime(bar)
            if dt and dt.date().isoformat() == day and (dt.hour, dt.minute) == target:
                return _number(bar.get("close"))
        return None

    def _handle_fill_details(self, args: dict) -> dict:
        index, trade = self._trade(args.get("trade_index"))
        bars = self._bars_for_trade(trade)
        day = str(trade.get("trade_date") or "")
        return {"trade_index": index,
                "entry_price": self._minute_close(bars, day, trade.get("entry_time")),
                "exit_price": self._minute_close(bars, day, trade.get("exit_time"))}

    def _handle_replay_start(self, args: dict) -> dict:
        return self.tv.run("replay_start", "--date", str(args.get("date")))

    def _handle_replay_step(self, args: dict) -> dict:
        bars = int(args.get("bars", 1))
        if not 1 <= bars <= 50:
            raise ValueError("bars must be from 1 to 50")
        results = [self.tv.run("replay_step") for _ in range(bars)]
        return {"bars": bars, "last": results[-1]}

    def _handle_replay_stop(self, args: dict) -> dict:
        return self.tv.run("replay_stop")

    def _handle_pine_stats(self, args: dict) -> dict:
        source = self.nova.get_text("/companion/indicator.pine")
        if _title_from_source(source) != "NOVA Companion":
            raise ValueError("server Pine source is not named NOVA Companion")
        listed = self.tv.run("pine_list")
        scripts = _items(listed, "scripts", "items")
        names = {str(item.get("name") or item.get("title")) for item in scripts}
        if "NOVA Companion" in names:
            current = self.tv.run("pine_get_source")
            current_source = str(current.get("source") or "")
            if _title_from_source(current_source) != "NOVA Companion":
                raise ValueError("NOVA Companion exists but is not the active Pine editor script")
        else:
            self.tv.run("pine_new", "indicator")
        self.tv.run("pine_set_source", input_text=source)
        compiled = self.tv.run("pine_compile")
        errors = compiled.get("errors") or []
        if errors:
            raise ValueError("Pine compile errors: " + "; ".join(map(str, errors)))
        self.tv.run("pine_save")
        return {"name": "NOVA Companion", "compile": compiled}

    def _handle_pine_check(self, args: dict) -> dict:
        name = str(args.get("name") or "")
        if name not in PINE_NAMES:
            raise ValueError("pine_check is limited to NOVA Companion or NOVA Stats")
        endpoint = "/companion/indicator.pine" if name == "NOVA Companion" else "/journal/stats/pine"
        source = self.nova.get_text(endpoint)
        if _title_from_source(source) != name:
            raise ValueError(f"server Pine source is not named {name}")
        result = self.tv.run("pine_check", input_text=source)
        return {"name": name, "errors": result.get("errors") or [],
                "warnings": result.get("warnings") or [], "raw": result}

