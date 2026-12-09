from services.trade_import import mark_duplicates, parse_trades_csv, trade_key

TOPSTEP = """Id,ContractName,EnteredAt,ExitedAt,EntryPrice,ExitPrice,Fees,PnL,Size,Type,TradeDay
1,CON.F.US.MNQ.Z25,2026-12-03T14:31:10+00:00,2026-12-03T14:40:00+00:00,25100.25,25090.25,1.48,-20.00,1,Long,2026-12-03
2,CON.F.US.MNQ.Z25,2026-12-03T15:01:00+00:00,2026-12-03T15:10:00+00:00,25090.00,25080.00,1.48,20.00,1,Short,2026-12-03
"""


def test_parses_a_topstep_style_export():
    out = parse_trades_csv(TOPSTEP)
    assert out["error"] is None and len(out["rows"]) == 2 and not out["rejected"]
    first = out["rows"][0]
    assert first["ticker"] == "MNQ" and first["direction"] == "LONG"
    assert first["realized_pnl"] == -20.0 and first["trade_date"] == "2026-12-03"
    assert first["commission"] == 1.48 and first["trade_mode"] == "LIVE"
    assert out["rows"][1]["direction"] == "SHORT"


def test_unknown_columns_are_ignored_and_bad_rows_are_reported_not_dropped():
    text = "Symbol,Side,Net P&L,Date,Mood\nNQ,Buy,\"($45.50)\",12/03/2026,calm\nNQ,Flat,10,12/03/2026,x\nNQ,Sell,abc,12/03/2026,x\n"
    out = parse_trades_csv(text)
    assert len(out["rows"]) == 1
    assert out["rows"][0]["realized_pnl"] == -45.5 and out["rows"][0]["trade_date"] == "2026-12-03"
    reasons = [r["reason"] for r in out["rejected"]]
    assert any("long or short" in r for r in reasons) and any("no P&L" in r for r in reasons)


def test_missing_columns_gives_a_clear_error_and_no_guessing():
    out = parse_trades_csv("foo,bar\n1,2\n")
    assert out["rows"] == [] and "needed columns" in out["error"]
    assert parse_trades_csv("")["error"]


def test_duplicates_against_the_journal_and_within_the_file_are_marked():
    rows = parse_trades_csv(TOPSTEP)["rows"]
    existing = [dict(rows[0])]
    marked = mark_duplicates(rows + [rows[1]], existing)
    assert [m["duplicate"] for m in marked] == [True, False, True]
    assert trade_key(rows[0]) == trade_key(existing[0])


def test_module_has_no_trading_or_network_imports():
    import services.trade_import as m
    src = open(m.__file__, encoding="utf-8").read()
    for banned in ("requests", "httpx", "execution_bridge", "broker", "main"):
        assert f"import {banned}" not in src and f"from {banned}" not in src


def test_preview_endpoint_reads_and_never_writes(monkeypatch):
    import main
    from fastapi.testclient import TestClient
    saved = []
    monkeypatch.setattr(main, "load_journal", lambda: [])
    monkeypatch.setattr(main, "save_journal", lambda t: saved.append(t))
    client = TestClient(main.app)
    res = client.post("/journal/import/preview", json={"csv": TOPSTEP})
    assert res.status_code == 200
    data = res.json()
    assert data["new_count"] == 2 and len(data["rows"]) == 2
    assert saved == []
    assert client.post("/journal/import/preview", json={"csv": 5}).status_code == 400
