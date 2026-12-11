"""Auto-log of trades taken in TradingView: POST /companion/fills (Pedro, 2026-12-11)."""
import pytest
from fastapi.testclient import TestClient

import main
from ui.companion_fills import contract_of

TOKEN = 'test-token-123'


@pytest.fixture
def client(monkeypatch):
    store = {'trades': []}
    monkeypatch.setenv('NOVA_COMPANION_TOKEN', TOKEN)
    monkeypatch.setattr(main, 'load_journal', lambda: list(store['trades']))
    monkeypatch.setattr(main, 'save_journal', lambda trades: store.__setitem__('trades', list(trades)))
    import ui.companion_fills as cf
    monkeypatch.setattr(cf, 'fetch_bars', lambda: store.get('bars'))   # never the network in tests
    c = TestClient(main.app)
    c.store = store
    return c


def _post(client, body, token=TOKEN):
    return client.post('/companion/fills', json=body, headers={'X-Nova-Companion-Token': token} if token else {})


SHORT = [
    {'id': 'a', 'symbol': 'CME_MINI:MNQZ2026', 'side': 'sell', 'qty': 2, 'price': 26046.0, 'time': '2026-12-11T08:40:00-05:00'},
    {'id': 'b', 'symbol': 'CME_MINI:MNQZ2026', 'side': 'buy', 'qty': 1, 'price': 26029.0, 'time': '2026-12-11T08:52:00-05:00'},
    {'id': 'c', 'symbol': 'CME_MINI:MNQZ2026', 'side': 'buy', 'qty': 1, 'price': 26012.5, 'time': '2026-12-11T09:05:00-05:00'},
]


def test_symbols_normalise():
    assert contract_of('CME_MINI:MNQZ2026') == 'MNQZ26'
    assert contract_of('MNQ1!') == 'MNQ'
    assert contract_of('MNQZ26') == 'MNQZ26'


def test_token_is_required(client):
    assert _post(client, {'broker': 'paper', 'fills': SHORT}, token=None).status_code == 401
    assert _post(client, {'broker': 'paper', 'fills': SHORT}, token='wrong').status_code == 401


def test_paper_round_trip_is_logged_once(client):
    r = _post(client, {'broker': 'paper', 'fills': SHORT})
    assert r.status_code == 200, r.text
    out = r.json()
    assert out['added'] == 1 and out['book'] == 'PAPER' and out['open_positions'] == []
    t = client.store['trades'][0]
    assert t['trade_mode'] == 'PAPER' and t['direction'] == 'SHORT' and t['ticker'] == 'MNQ'
    assert t['size'] == 2 and t['entry_time'] == '08:40' and t['exit_time'] == '09:05'
    # MNQ is $2 a point: (26046-26029) + (26046-26012.5) = 50.5 points -> $101
    assert t['realized_pnl'] == 101.0 and t['source'] == 'auto:tradingview-paper'
    assert not t.get('setup_type')
    # sending the same history again adds nothing
    again = _post(client, {'broker': 'paper', 'fills': SHORT}).json()
    assert again['added'] == 0 and again['skipped_duplicates'] == 1 and len(client.store['trades']) == 1


def test_open_position_waits_and_tradovate_goes_to_live(client):
    out = _post(client, {'broker': 'tradovate', 'fills': SHORT[:2]}).json()
    assert out['added'] == 0 and out['open_positions'] == [{'contract': 'MNQZ26', 'qty': 1.0}]
    out = _post(client, {'broker': 'tradovate', 'fills': SHORT}).json()
    assert out['added'] == 1 and client.store['trades'][0]['trade_mode'] == 'LIVE'


def test_bad_fills_are_refused_not_guessed(client):
    bad = [dict(SHORT[0], time='2026-12-11T08:40:00'), dict(SHORT[1], side='hold'), dict(SHORT[2], symbol='XYZ')]
    out = _post(client, {'broker': 'paper', 'fills': bad}).json()
    reasons = ' '.join(r['reason'] for r in out['rejected'])
    assert out['added'] == 0 and 'no timezone' in reasons and 'buy or sell' in reasons and 'unknown contract' in reasons
    assert _post(client, {'broker': 'robinhood', 'fills': SHORT}).status_code == 400


def test_epoch_milliseconds_become_new_york_clock_times(client):
    # 2026-12-11 09:38:24 and 09:43:11 New York, sent as epoch ms the way TradingView reports them
    fills = [
        {'id': 'x1', 'symbol': 'CME_MINI:MNQZ2026', 'side': 'sell', 'qty': 2, 'price': 25998.0, 'time': 1796999904000},
        {'id': 'x2', 'symbol': 'CME_MINI:MNQZ2026', 'side': 'buy', 'qty': 2, 'price': 26051.0, 'time': 1797000191000},
    ]
    out = _post(client, {'broker': 'paper', 'fills': fills}).json()
    t = client.store['trades'][0]
    assert out['added'] == 1 and t['entry_time'] == '09:38' and t['exit_time'] == '09:43' and t['trade_date'] == '2026-12-11'
    assert t['realized_pnl'] == -212.0


def test_stop_target_and_ten_am_tags_are_added(client):
    from datetime import datetime, timedelta
    from zoneinfo import ZoneInfo
    ny = ZoneInfo('America/New_York')
    bars = []
    for k in range(390):
        t = datetime(2026, 12, 10, 9, 30, tzinfo=ny) + timedelta(minutes=k)
        bars.append((t, 26050.0, 26100.0, 26000.0, 26050.0))
    path = [(570, 26050), (585, 26060), (599, 26040), (600, 26050), (615, 26020), (630, 26070), (645, 26090)]
    for (a, p1), (b, p2) in zip(path, path[1:]):
        for k in range(a, b):
            x, y = p1 + (p2 - p1) * (k - a) / (b - a), p1 + (p2 - p1) * (k + 1 - a) / (b - a)
            bars.append((datetime(2026, 12, 11, k // 60, k % 60, tzinfo=ny), x, max(x, y) + .5, min(x, y) - .5, y))
    client.store['bars'] = bars
    t0 = int(datetime(2026, 12, 11, 10, 40, tzinfo=ny).timestamp() * 1000)
    fills = [
        {'id': 'e', 'symbol': 'CME_MINI:MNQZ2026', 'side': 'buy', 'qty': 1, 'price': 26080.0, 'time': t0},
        {'id': 'x', 'symbol': 'CME_MINI:MNQZ2026', 'side': 'sell', 'qty': 1, 'price': 26140.0, 'time': t0 + 600_000},
    ]
    orders = [
        {'id': 's', 'symbol': 'CME_MINI:MNQZ2026', 'side': -1, 'type': 3, 'status': 1, 'stop_price': 26018.0, 'placed': t0 + 2000},
        {'id': 't', 'symbol': 'CME_MINI:MNQZ2026', 'side': -1, 'type': 1, 'status': 2, 'limit_price': 26140.0, 'placed': t0 + 2000},
    ]
    r = _post(client, {'broker': 'paper', 'fills': fills, 'orders': orders})
    assert r.status_code == 200, r.text
    t = client.store['trades'][0]
    assert t['stop'] == 26018.0 and t['tp1'] == 26140.0 and t['planned_rr'] == 0.97 and t['result_r'] == 0.97
    assert t['setup_type'] == 'POWELL_10AM' and t['setup_source'] == 'auto'
    assert set(t['confluence_tags']) == {'KEY_OPEN', 'LIQUIDITY_SWEEP'} and t['stop_protection'] == 'SWEEP_POINT'
    assert t['ten_am']['sweep'] == '9:30 range low' and t['ten_am']['retest'] is False


def test_no_bars_means_no_ten_am_tags(client):
    from datetime import datetime
    from zoneinfo import ZoneInfo
    t0 = int(datetime(2026, 12, 11, 10, 40, tzinfo=ZoneInfo('America/New_York')).timestamp() * 1000)
    fills = [
        {'id': 'e', 'symbol': 'MNQZ26', 'side': 'sell', 'qty': 1, 'price': 26080.0, 'time': t0},
        {'id': 'x', 'symbol': 'MNQZ26', 'side': 'buy', 'qty': 1, 'price': 26070.0, 'time': t0 + 60_000},
    ]
    assert _post(client, {'broker': 'paper', 'fills': fills}).status_code == 200
    t = client.store['trades'][0]
    assert not t.get('setup_type') and 'ten_am' not in t and t.get('stop') is None


def test_tradingview_commission_comes_off_the_pnl(client):
    # 2 contracts in, 1 + 1 out; TradingView paper charges $2.50 a contract a side
    fills = [dict(f, commission=2.5 * (2 if f['id'] == 'a' else 1)) for f in SHORT]
    r = _post(client, {'broker': 'paper', 'fills': fills})
    assert r.status_code == 200, r.text
    t = client.store['trades'][0]
    assert t['gross_pnl'] == 101.0 and t['commission'] == 10.0 and t['realized_pnl'] == 91.0
    assert t['outcome'] == 'WIN'


def test_commission_can_turn_a_small_win_into_a_loss_and_missing_fees_deduct_nothing(client):
    tiny = [
        {'id': 'p', 'symbol': 'MNQZ26', 'side': 'buy', 'qty': 4, 'price': 26000.0, 'time': '2026-12-11T09:40:00-05:00', 'commission': 10},
        {'id': 'q', 'symbol': 'MNQZ26', 'side': 'sell', 'qty': 4, 'price': 26001.0, 'time': '2026-12-11T09:41:00-05:00', 'commission': 10},
    ]
    _post(client, {'broker': 'paper', 'fills': tiny})
    t = client.store['trades'][0]
    assert t['gross_pnl'] == 8.0 and t['realized_pnl'] == -12.0 and t['outcome'] == 'LOSS'
    client.store['trades'] = []
    _post(client, {'broker': 'paper', 'fills': [dict(tiny[0], commission=None), tiny[1]]})
    t = client.store['trades'][0]
    assert t['realized_pnl'] == 8.0 and 'gross_pnl' not in t and not t.get('commission')


def test_a_reversal_fill_shares_its_fee_per_contract(client):
    rev = [
        {'id': 'r1', 'symbol': 'MNQZ26', 'side': 'buy', 'qty': 1, 'price': 26000.0, 'time': '2026-12-11T09:40:00-05:00', 'commission': 2.5},
        {'id': 'r2', 'symbol': 'MNQZ26', 'side': 'sell', 'qty': 2, 'price': 26010.0, 'time': '2026-12-11T09:45:00-05:00', 'commission': 5.0},
        {'id': 'r3', 'symbol': 'MNQZ26', 'side': 'buy', 'qty': 1, 'price': 26005.0, 'time': '2026-12-11T09:50:00-05:00', 'commission': 2.5},
    ]
    out = _post(client, {'broker': 'paper', 'fills': rev}).json()
    assert out['added'] == 2
    fees = sorted(t['commission'] for t in client.store['trades'])
    assert fees == [5.0, 5.0]
