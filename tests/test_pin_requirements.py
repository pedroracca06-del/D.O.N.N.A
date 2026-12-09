from pathlib import Path

from scripts.pin_requirements import pin


def test_pin_uses_installed_versions_and_reports_missing(tmp_path: Path):
    req = tmp_path / "requirements.txt"
    req.write_text("pytest\n# comment\nnot-a-real-package-xyz\n", encoding="utf-8")
    pinned, missing = pin(req)
    assert len(pinned) == 1 and pinned[0].startswith("pytest==")
    assert missing == ["not-a-real-package-xyz"]
