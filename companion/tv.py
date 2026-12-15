"""Strict subprocess boundary for the local TradingView ``tv`` CLI."""
from __future__ import annotations

import json
import os
from pathlib import Path
from types import MappingProxyType
import subprocess
from typing import Any


DEFAULT_TV_CLI = Path(r"C:\Users\pedro\D.O.N.N.A\mcp\tradingview\src\cli\index.js")
DEFAULT_TIMEOUT_SECONDS = 15
PINE_TARGETS = frozenset({"NOVA Companion", "NOVA Stats"})

# Built from `tv --help` and each command's help on 2026-12-10.  Values are
# exact argv prefixes.  In particular, draw clear, replay trade, ui, tab, and
# layout commands are deliberately absent.
ALLOWED_COMMANDS = MappingProxyType({
    "health": ("status",),
    "chart_state": ("state",),
    "quote": ("quote",),
    "data_ohlcv": ("ohlcv",),
    "data_indicator": ("data", "indicator"),
    "data_study_values": ("values",),
    "data_pine_lines": ("data", "lines"),
    "data_pine_labels": ("data", "labels"),
    "data_pine_boxes": ("data", "boxes"),
    "data_pine_tables": ("data", "tables"),
    "capture_screenshot": ("screenshot",),
    "draw_shape": ("draw", "shape"),
    "draw_list": ("draw", "list"),
    "draw_remove": ("draw", "remove"),
    "alert_create": ("alert", "create"),
    "alert_list": ("alert", "list"),
    "alert_delete": ("alert", "delete"),
    "replay_start": ("replay", "start"),
    "replay_step": ("replay", "step"),
    "replay_status": ("replay", "status"),
    "replay_stop": ("replay", "stop"),
    "replay_autoplay": ("replay", "autoplay"),
    "pine_list": ("pine", "list"),
    "pine_get_source": ("pine", "get"),
    "pine_check": ("pine", "check"),
    "pine_analyze": ("pine", "analyze"),
    "pine_compile": ("pine", "compile"),
    "pine_new": ("pine", "new"),
    "pine_save": ("pine", "save"),
    "pine_set_source": ("pine", "set"),
})


class CompanionError(RuntimeError):
    """A safe, user-facing companion failure."""


# TradingView is READ-ONLY for the companion (2026-12-15): it may read the chart, NOVA's drawings, prices, alerts and
# take screenshots, never draw, create alerts, run replay or change / save Pine. Pedro does those himself.
WRITE_CAPABILITIES = frozenset({
    "draw_shape", "draw_remove", "alert_create", "alert_delete", "replay_start", "replay_step", "replay_stop",
    "replay_autoplay", "pine_compile", "pine_new", "pine_save", "pine_set_source",
})


class TvRunner:
    def __init__(self, cli_path: str | Path | None = None, *, node_path: str = "node",
                 timeout: int = DEFAULT_TIMEOUT_SECONDS, redactions: tuple[str, ...] = ()):
        self.cli_path = Path(cli_path or os.getenv("NOVA_TV_CLI") or DEFAULT_TV_CLI)
        self.node_path = node_path
        self.timeout = timeout
        self.redactions = tuple(value for value in redactions if value)
        self._pine_target: str | None = None

    def _safe(self, value: object) -> str:
        text = str(value)
        for secret in self.redactions:
            text = text.replace(secret, "[REDACTED]")
        return text

    def run(self, capability: str, *args: object, input_text: str | None = None) -> dict[str, Any]:
        prefix = ALLOWED_COMMANDS.get(capability)
        if prefix is None:
            raise CompanionError(f"tv capability is not allowlisted: {capability}")
        if capability in WRITE_CAPABILITIES:
            raise CompanionError("TradingView is read-only for NOVA's assistant: Pedro does this himself")
        string_args = tuple(str(arg) for arg in args)
        if capability == "alert_delete":
            raise CompanionError("individual NOVA alert deletion is not supported by this tv CLI")
        if capability == "alert_create":
            try:
                message = string_args[string_args.index("--message") + 1]
            except (ValueError, IndexError):
                message = ""
            if not message.startswith("NOVA "):
                raise CompanionError("alert names must start with NOVA")
        if capability == "draw_shape" and "text" in string_args:
            try:
                text_value = string_args[string_args.index("--text") + 1]
            except (ValueError, IndexError):
                text_value = ""
            if not text_value.startswith("NOVA "):
                raise CompanionError("text drawings must be tagged NOVA")
        if capability in {"pine_set_source", "pine_check", "pine_analyze"}:
            title = self._pine_title(input_text or "")
            if title not in PINE_TARGETS:
                raise CompanionError("Pine access is limited to NOVA Companion or NOVA Stats")
        if capability in {"pine_compile", "pine_save"} and self._pine_target not in PINE_TARGETS:
            raise CompanionError("no approved NOVA Pine script is active")
        if capability == "pine_new" and string_args not in {(), ("indicator",)}:
            raise CompanionError("only a blank Pine indicator may be created")
        argv = [self.node_path, str(self.cli_path), *prefix, *string_args]
        try:
            completed = subprocess.run(
                argv, input=input_text, capture_output=True, text=True,
                encoding="utf-8", errors="replace", timeout=self.timeout, check=False,
            )
        except (OSError, subprocess.TimeoutExpired) as exc:
            raise CompanionError(self._safe(f"tv command failed: {exc}")) from None
        output = completed.stdout.strip() or completed.stderr.strip()
        try:
            parsed = json.loads(output) if output else {}
        except json.JSONDecodeError:
            parsed = None
        if completed.returncode != 0:
            detail = parsed.get("error") if isinstance(parsed, dict) else output
            raise CompanionError(self._safe(detail or f"tv command exited {completed.returncode}"))
        if not isinstance(parsed, dict):
            raise CompanionError("tv command returned invalid JSON")
        if capability == "pine_get_source":
            self._pine_target = self._pine_title(str(parsed.get("source") or ""))
        elif capability == "pine_set_source":
            self._pine_target = self._pine_title(input_text or "")
        return parsed

    @staticmethod
    def _pine_title(source: str) -> str | None:
        import re
        match = re.search(r"\b(?:indicator|strategy|library)\s*\(\s*(['\"])(.*?)\1", source)
        return match.group(2) if match else None
