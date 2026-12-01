from __future__ import annotations

import hashlib
import os
import re
import sys
from pathlib import Path

from fastapi.testclient import TestClient


REPO_ROOT = Path(__file__).resolve().parents[1]
STATIC_ROOT = REPO_ROOT / "ui" / "static"

os.environ.setdefault("ALPACA_API_KEY", "")
os.environ.setdefault("ALPACA_SECRET_KEY", "")
sys.path.insert(0, str(REPO_ROOT))


def _manifest_hashes() -> dict[str, str]:
    entries: dict[str, str] = {}
    for line in (STATIC_ROOT / "SOURCES.md").read_text(encoding="utf-8").splitlines():
        match = re.match(r"\| ([^|]+) \|.*\| ([0-9a-f]{64}) \|$", line)
        if match:
            entries[match.group(1).strip()] = match.group(2)
    assert entries, "SOURCES.md contains no SHA-256 entries"
    return entries


def test_manifest_assets_exist_and_match_recorded_sha256():
    for relative_path, expected_hash in _manifest_hashes().items():
        asset = STATIC_ROOT / relative_path
        assert asset.is_file(), f"missing static asset: {relative_path}"
        assert hashlib.sha256(asset.read_bytes()).hexdigest() == expected_hash


def test_static_mount_serves_font_and_three_module():
    from main import app

    client = TestClient(app)
    font_response = client.get("/static/fonts/InterVariable.woff2")
    module_response = client.get("/static/vendor/three.module.min.js")

    assert font_response.status_code == 200
    assert font_response.headers["content-type"].split(";", 1)[0] in {
        "font/woff2",
        "application/octet-stream",
    }
    assert module_response.status_code == 200
    assert "javascript" in module_response.headers["content-type"].lower()


def test_three_module_imports_only_local_three_core():
    source = (STATIC_ROOT / "vendor" / "three.module.min.js").read_text(encoding="utf-8")
    imports = re.findall(r"\bfrom\s*[\"']([^\"']+)[\"']", source)

    assert imports
    assert set(imports) == {"./three.core.min.js"}
    assert not any(value.startswith(("http://", "https://")) for value in imports)


def test_dashboard_html_contains_no_third_party_asset_urls():
    from ui.html import DASHBOARD_HTML

    attribute_urls = re.findall(r"\b(?:href|src)=[\"']([^\"']+)[\"']", DASHBOARD_HTML)
    css_urls = [value for _, value in re.findall(r"url\((['\"]?)(.*?)\1\)", DASHBOARD_HTML)]
    external = [
        value
        for value in attribute_urls + css_urls
        if value.lower().startswith(("http://", "https://", "//"))
    ]

    assert external == [], f"external asset URL(s) found: {external}"
