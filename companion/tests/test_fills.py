from pathlib import Path

from companion.fills import FillSync, broker_kind, signature, to_payload

RAW = {"broker_id": "Paper", "broker_title": "Paper Trading", "account": "32370102", "executions": [
    {"id": "2", "symbol": "CME_MINI:MNQZ2026", "side": 1, "qty": 2, "price": 26029.0, "time": 1797000000000},
    {"id": "1", "symbol": "CME_MINI:MNQZ2026", "side": -1, "qty": 2, "price": 26046.0, "time": 1796999000000},
]}


class _Nova:
    def __init__(self):
        self.calls = []

    def post_json(self, path, body):
        self.calls.append((path, body))
        return {"added": 1, "book": "PAPER"}


class _Log:
    def info(self, *a):
        pass


def test_broker_mapping_and_payload():
    assert broker_kind("Paper", "Paper Trading") == "paper"
    assert broker_kind("tradovate", "Tradovate") == "tradovate"
    assert broker_kind("Oanda", "OANDA") is None
    p = to_payload(RAW)
    assert p["broker"] == "paper" and p["account"] == "TradingView Paper 32370102"
    assert [f["side"] for f in p["fills"]] == ["buy", "sell"] and p["fills"][0]["time"] == 1797000000000


def test_unknown_broker_sends_nothing(tmp_path):
    nova = _Nova()
    sync = FillSync(nova, _Log(), tmp_path, reader=lambda: dict(RAW, broker_id="Oanda", broker_title="OANDA"))
    assert sync.sync() is None and nova.calls == []


def test_posts_once_per_change(tmp_path):
    (tmp_path / "fills.since").write_text("1", encoding="ascii")
    nova = _Nova()
    raw = {"value": RAW}
    sync = FillSync(nova, _Log(), tmp_path, reader=lambda: raw["value"])
    assert sync.sync()["added"] == 1 and nova.calls[0][0] == "/companion/fills"
    assert sync.sync() is None and len(nova.calls) == 1          # unchanged history: nothing sent
    raw["value"] = dict(RAW, executions=RAW["executions"] + [{"id": "3", "symbol": "X", "side": 1, "qty": 1, "price": 1, "time": 1797000100000}])
    sync.sync()
    assert len(nova.calls) == 2


def test_the_reader_script_is_read_only():
    src = (Path(__file__).resolve().parents[1] / "tv_fills.mjs").read_text(encoding="utf-8")
    for banned in ("placeOrder", "modifyOrder", "cancelOrder", "closePosition", "reversePosition", "editPosition", "process.argv"):
        assert banned not in src, banned
    assert "allExecutions()" in src


def test_fills_before_the_start_day_are_left_alone(tmp_path):
    (tmp_path / "fills.since").write_text("1796999500000", encoding="ascii")
    nova = _Nova()
    FillSync(nova, _Log(), tmp_path, reader=lambda: RAW).sync()
    sent = nova.calls[0][1]["fills"]
    assert [f["id"] for f in sent] == ["2"]


def test_orders_ride_along_for_stop_and_target():
    raw = dict(RAW, orders=[
        {"id": "9", "symbol": "CME_MINI:MNQZ2026", "side": 1, "type": 3, "status": 2, "stop_price": 26070.0,
         "limit_price": None, "placed": 1796999000500, "extra": "ignored"},
    ])
    p = to_payload(raw)
    assert p["orders"] == [{"id": "9", "symbol": "CME_MINI:MNQZ2026", "side": 1, "type": 3, "status": 2,
                            "stop_price": 26070.0, "limit_price": None, "placed": 1796999000500}]
    assert to_payload(RAW)["orders"] == []


def test_fill_commission_rides_along():
    raw = dict(RAW, executions=[dict(e, commission=5.0) for e in RAW["executions"]])
    assert [f["commission"] for f in to_payload(raw)["fills"]] == [5.0, 5.0]
    assert [f["commission"] for f in to_payload(RAW)["fills"]] == [None, None]
