"""Research-notes feed (2026-12-08): read-only, labelled, fails open, never authority."""
import os
from unittest.mock import patch

import pytest

from intelligence import research_notes as rn

_NOTE = """---
project: NOVA
area: research
type: research-note
status: draft
classification: {cls}
---
# {title}

## Plain summary
{body}

## Sources
1. A source that must never be retrieved because the Sources section is skipped, inverse fair value gap.
"""


@pytest.fixture()
def notes(tmp_path, monkeypatch):
    def write(name, cls, title, body):
        (tmp_path / f"{name}.md").write_text(_NOTE.format(cls=cls, title=title, body=body), encoding="utf-8")
    write("ICT 21 IFVG Model - Dodgy", "RESEARCH", "IFVG Model",
          "An inverse fair value gap is a gap that a candle body closes through. Educators say the retest of the inverted gap can be an entry, with the stop beyond the sweep.")
    write("ICT 33 Pedro's Three Models", "PEDRO DIRECT DECISION", "Pedro's Models",
          "Pedro takes the inverse fair value gap only after a liquidity sweep and a full body close; a wick close does not count.")
    write("ICT 10 Killzones", "RESEARCH", "Killzones", "Killzone windows in Eastern time differ between educators by thirty to ninety minutes.")
    write("Ledger", "VERIFIED ARTIFACT", "Ledger", "inverse fair value gap ledger bookkeeping text that should be skipped by type")
    led = tmp_path / "Ledger.md"
    led.write_text(led.read_text(encoding="utf-8").replace("type: research-note", "type: ledger-entry"), encoding="utf-8")
    (tmp_path / "bad.md").write_text("---\nclassification: SECRET\n---\n# x\n\n## s\ninverse fair value gap " * 5, encoding="utf-8")
    monkeypatch.setenv("NOVA_RESEARCH_NOTES_DIR", str(tmp_path))
    return tmp_path


def test_inert_when_the_folder_does_not_exist(monkeypatch, tmp_path):
    monkeypatch.setenv("NOVA_RESEARCH_NOTES_DIR", str(tmp_path / "nope"))
    assert not rn.retrieve_research_notes("what is an inverse fair value gap")


def test_relevant_question_returns_labelled_bounded_chunks(notes):
    sel = rn.retrieve_research_notes("What is an inverse fair value gap and where is the stop?")
    assert sel and sel.text.startswith("REFERENCE RESEARCH NOTES")
    assert "NOT verified fact" in sel.text and "NOT trading authority" in sel.text
    assert "[RESEARCH NOTE: ICT 21 IFVG Model - Dodgy.md | section: Plain summary | classification: RESEARCH]" in sel.text
    assert len(sel.sources) == len(sel.source_hashes) == len(sel.classifications)
    assert all(len(h) == 64 for h in sel.source_hashes)
    assert len(sel.text) <= 4500 + len(rn.HEADER) + 50


def test_pedros_own_rule_ranks_first_on_a_tie(notes):
    sel = rn.retrieve_research_notes("inverse fair value gap full body close sweep")
    assert sel.sources[0].startswith("ICT 33")
    assert sel.classifications[0] == "PEDRO DIRECT DECISION"


def test_unrelated_question_returns_nothing(notes):
    assert not rn.retrieve_research_notes("what is the weather in Boston today")
    assert not rn.retrieve_research_notes("")


def test_skips_sources_sections_ledgers_and_unknown_classifications(notes):
    sel = rn.retrieve_research_notes("inverse fair value gap", max_chunks=10)
    assert "must never be retrieved" not in sel.text
    assert "ledger bookkeeping" not in sel.text
    assert "bad.md" not in sel.text
    assert "Ledger.md" not in sel.sources


def test_symlinks_and_oversized_files_are_ignored(notes, tmp_path):
    outside = tmp_path.parent / "outside_secret.md"
    outside.write_text(_NOTE.format(cls="RESEARCH", title="Out", body="inverse fair value gap secret outside text " * 5), encoding="utf-8")
    try:
        os.symlink(outside, tmp_path / "link.md")
    except (OSError, NotImplementedError):
        pytest.skip("symlinks unavailable")
    sel = rn.retrieve_research_notes("inverse fair value gap secret outside text", max_chunks=10)
    assert "secret outside" not in sel.text
    (tmp_path / "huge.md").write_text(_NOTE.format(cls="RESEARCH", title="Huge", body="inverse fair value gap " * 40000), encoding="utf-8")
    assert "Huge" not in rn.retrieve_research_notes("inverse fair value gap", max_chunks=10).text


def test_fails_open_when_loading_explodes(notes):
    with patch.object(rn, "load_chunks", side_effect=RuntimeError("boom")):
        assert not rn.retrieve_research_notes("inverse fair value gap")


def test_assistant_adds_notes_to_context_and_reports_provenance(notes):
    from services import assistant

    seen = {}

    def fake(feature, payload, **kw):
        seen["payload"] = payload

        class R:
            success = True
            cached = False
            structured_data = {"action": "none", "value": "", "reply": "ok"}
        return R()

    with patch.object(assistant, "request_intelligence", fake):
        out = assistant.call_assistant_llm("What is an inverse fair value gap?")
    assert "REFERENCE RESEARCH NOTES" in seen["payload"]["system_context"]
    assert out["knowledge_authority"] == "research"
    assert out["knowledge_sources"] and out["knowledge_provenance"][0]["classification"] in {"RESEARCH", "PEDRO DIRECT DECISION"}


def test_assistant_unchanged_without_notes(monkeypatch, tmp_path):
    from services import assistant

    monkeypatch.setenv("NOVA_RESEARCH_NOTES_DIR", str(tmp_path / "missing"))
    seen = {}

    def fake(feature, payload, **kw):
        seen["payload"] = payload

        class R:
            success = True
            cached = False
            structured_data = {"action": "none", "value": "", "reply": "ok"}
        return R()

    with patch.object(assistant, "request_intelligence", fake):
        out = assistant.call_assistant_llm("What is an inverse fair value gap?")
    assert "REFERENCE RESEARCH NOTES" not in seen["payload"]["system_context"]
    assert out["knowledge_authority"] == "none" and out["knowledge_sources"] == []


def test_research_module_never_touches_trading_code():
    src = open(rn.__file__, encoding="utf-8").read()
    for banned in ("execution", "broker", "webhook", "risk_state", "requests", "httpx", "socket"):
        assert banned not in src.replace("Failure mode", ""), banned
