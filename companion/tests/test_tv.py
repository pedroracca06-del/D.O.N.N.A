from __future__ import annotations

import json
from pathlib import Path
from types import MappingProxyType

import pytest

from companion.tv import ALLOWED_COMMANDS, CompanionError, TvRunner


FORBIDDEN_WORDS = {
    "ui", "click", "mouse", "keyboard", "type", "eval", "evaluate", "hover",
    "scroll", "find", "panel", "trade", "close", "switch", "clear",
}


def test_allowlist_is_frozen_and_contains_no_forbidden_command():
    assert isinstance(ALLOWED_COMMANDS, MappingProxyType)
    flattened = {part for prefix in ALLOWED_COMMANDS.values() for part in prefix}
    assert not (flattened & FORBIDDEN_WORDS)
    assert ("replay", "trade") not in ALLOWED_COMMANDS.values()
    assert ("tab", "close") not in ALLOWED_COMMANDS.values()
    assert ("layout", "switch") not in ALLOWED_COMMANDS.values()
    assert ("draw", "clear") not in ALLOWED_COMMANDS.values()


def test_unknown_capability_fails_before_process_start(monkeypatch):
    called = False

    def fake_run(*args, **kwargs):
        nonlocal called
        called = True

    monkeypatch.setattr("companion.tv.subprocess.run", fake_run)
    with pytest.raises(CompanionError, match="not allowlisted"):
        TvRunner().run("ui_click", "anything")
    assert called is False


@pytest.mark.parametrize(("capability", "args", "input_text"), [
    ("alert_delete", ("--all",), None),
    ("alert_create", ("--price", "1", "--message", "Pedro alert"), None),
    ("draw_shape", ("--type", "text", "--text", "not tagged"), None),
    ("pine_set_source", (), "//@version=6\nindicator('Other Script')"),
    ("pine_compile", (), None),
])
def test_sensitive_capabilities_refuse_non_nova_targets_before_process(monkeypatch, capability, args, input_text):
    called = False

    def fake_run(*unused_args, **unused_kwargs):
        nonlocal called
        called = True

    monkeypatch.setattr("companion.tv.subprocess.run", fake_run)
    with pytest.raises(CompanionError):
        TvRunner().run(capability, *args, input_text=input_text)
    assert called is False


def test_runner_uses_exact_prefix_and_parses_json(monkeypatch):
    seen = {}

    def fake_run(argv, **kwargs):
        seen.update(argv=argv, kwargs=kwargs)
        return type("Result", (), {"returncode": 0, "stdout": json.dumps({"success": True}), "stderr": ""})()

    monkeypatch.setattr("companion.tv.subprocess.run", fake_run)
    cli = Path("fake-index.js")
    out = TvRunner(cli_path=cli, node_path="node-test").run("data_ohlcv", "--count", "30")
    assert out == {"success": True}
    assert seen["argv"] == ["node-test", str(cli), "ohlcv", "--count", "30"]
    assert seen["kwargs"]["timeout"] == 15


def test_runner_redacts_secret_from_failures(monkeypatch):
    token = "secret-companion-token"

    def fake_run(*args, **kwargs):
        return type("Result", (), {"returncode": 1, "stdout": "", "stderr": token})()

    monkeypatch.setattr("companion.tv.subprocess.run", fake_run)
    with pytest.raises(CompanionError) as exc:
        TvRunner(redactions=(token,)).run("health")
    assert token not in str(exc.value)
