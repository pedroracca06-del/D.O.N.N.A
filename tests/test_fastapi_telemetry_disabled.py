"""A package update must not take the site down: FastAPI's built-in
OpenTelemetry (new in recent releases) crashed every request on Render when
paired with an incompatible opentelemetry package. NOVA turns it off."""
from __future__ import annotations

import inspect

from fastapi import FastAPI


def test_native_telemetry_is_off_when_this_fastapi_supports_it():
    import main
    if 'telemetry' not in inspect.signature(FastAPI.__init__).parameters:
        return  # older FastAPI has no built-in telemetry to turn off
    assert main.app._telemetry['tracing'] is False
    assert main.app._telemetry['metrics'] is False
    assert main.app._telemetry['logs'] is False
    assert main.app._native_telemetry.enabled() is False


def test_requests_survive_a_broken_opentelemetry_logs_api(monkeypatch):
    """The exact production failure: get_logger() raising TypeError."""
    import main
    from fastapi.testclient import TestClient
    try:
        from fastapi.telemetry import _asgi
    except ImportError:
        return
    if not hasattr(_asgi, '_logs'):
        # FastAPI 0.166+ reorganised its telemetry internals (no _asgi._logs), so the old failure
        # cannot be re-created here; test_native_telemetry_is_off... still guards the real fix.
        import pytest
        pytest.skip('this FastAPI has no fastapi.telemetry._asgi._logs to break')
    def broken(*a, **k):
        raise TypeError('get_logger() takes 1 positional argument but 3 were given')
    monkeypatch.setattr(_asgi._logs, 'get_logger', broken)
    # Production had a logger provider installed, so FastAPI treated telemetry as on.
    monkeypatch.setattr(_asgi, '_unconfigured', lambda provider: False)
    client = TestClient(main.app, raise_server_exceptions=False)
    assert client.get('/dashboard').status_code == 200
