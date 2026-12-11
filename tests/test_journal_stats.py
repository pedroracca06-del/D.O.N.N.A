"""services/journal_stats.py: the numbers behind the Journal "Stats" tab."""
from datetime import date, datetime

import pytest

from services import journal_stats as js
from services.journal_stats import compute_journal_stats


def _t(pnl, setup='IFVG', day='2026-12-01', entry='09:45', **extra):
    outcome = 'WIN' if pnl > 0 else ('LOSS' if pnl < 0 else 'BREAKEVEN')
    row = {'ticker': 'MNQ', 'trade_mode': 'LIVE', 'setup_type': setup, 'realized_pnl': pnl,
           'pnl': pnl, 'outcome': outcome, 'trade_date': day, 'entry_time': entry}
    row.update(extra)
    return row


def _setup(stats, code):
    return next(c for c in stats['setups'] if c['code'] == code)


def test_empty_journal_is_honest():
    s = compute_journal_stats([], today=date(2026, 12, 10))
    assert s['status'] == 'ok' and s['book'] == 'LIVE' and s['n_closed'] == 0
    assert [c['code'] for c in s['setups']] == ['POWELL_10AM', 'IFVG', 'OTE']
    for c in s['setups']:
        assert c['n'] == 0 and c['win_rate'] is None and c['avg'] is None and c['ci'] is None
        assert c['verdict'] == 'not_enough' and c['verdict_text'] == 'Not enough trades yet (0 of 20)'
        assert c['baseline']['source'] in ('H-011', 'H-009', 'H-010')
    assert s['untagged']['n'] == 0 and s['untagged']['win_rate'] is None
    assert all(b['win_rate'] is None and b['avg'] is None for b in s['by_time'])
    assert s['targets']['known'] == 0 and s['targets']['T1']['share'] is None
    assert s['min_n'] == 20 and s['as_of'] == '2026-12-10'


def test_only_closed_trades_of_the_book_count_and_legacy_bot_trades_are_left_out():
    trades = [
        _t(100), _t(-50),
        {**_t(999), 'outcome': 'OPEN'},
        {**_t(999), 'outcome': 'REJECTED'},
        {**_t(30), 'trade_mode': 'PAPER'},
        {**_t(77), 'notes': 'DONNA autonomous trade #4'},
        {**_t(-20, setup='OTE'), 'outcome': 'EOD_CLOSE'},
    ]
    live = compute_journal_stats(trades)
    assert live['n_closed'] == 3
    ifvg = _setup(live, 'IFVG')
    assert (ifvg['n'], ifvg['wins'], ifvg['losses'], ifvg['net']) == (2, 1, 1, 50.0)
    assert _setup(live, 'OTE')['losses'] == 1  # EOD_CLOSE classified by its sign
    paper = compute_journal_stats(trades, book='PAPER')
    assert paper['n_closed'] == 1 and _setup(paper, 'IFVG')['net'] == 30.0
    with pytest.raises(ValueError):
        compute_journal_stats(trades, book='DEMO')


def test_pnl_reads_realized_then_pnl_then_zero():
    assert js.trade_pnl({'realized_pnl': 5, 'pnl': 9}) == 5
    assert js.trade_pnl({'realized_pnl': None, 'pnl': 9}) == 9
    assert js.trade_pnl({'entry_price': 1, 'exit_price': 2}) == 0.0


def test_setup_codes_labels_and_untagged_never_guessed_from_text():
    trades = [_t(10, setup='powell_10am'), _t(10, setup=''),
              _t(10, setup='', notes='this was an IFVG', protocol='OTE'), _t(10, setup='KLR')]
    s = compute_journal_stats(trades)
    ten = _setup(s, 'POWELL_10AM')
    assert ten['label'] == '10 AM reversal' and ten['n'] == 1
    assert _setup(s, 'IFVG')['n'] == 0 and _setup(s, 'OTE')['n'] == 0
    klr = _setup(s, 'KLR')
    assert klr['label'] == 'KLR' and klr['baseline'] is None
    assert s['untagged']['n'] == 2 and s['untagged']['baseline'] is None


def test_time_buckets_use_entry_then_exit_time():
    trades = [_t(1, entry='08:15'), _t(1, entry='09:30'), _t(1, entry='09:59'), _t(1, entry='10:00'),
              _t(1, entry='10:45'), _t(1, entry='13:00'), _t(1, entry='17:30'),
              _t(1, entry='', exit_time='10:10'), _t(1, entry='', exit_time=''), _t(1, entry='nonsense')]
    by = {b['key']: b['n'] for b in compute_journal_stats(trades)['by_time']}
    assert by == {'08:00-09:30': 1, '09:30-10:00': 2, '10:00-10:30': 2, '10:30-11:30': 1,
                  '11:30-16:00': 1, 'other': 1, 'unknown': 2}


def test_weekday_and_news_buckets():
    trades = [_t(10, day='2026-12-07', news_day=True), _t(-10, day='2026-12-08', news_day=False),
              _t(5, day='2026-12-08'), _t(5, day='bad')]
    s = compute_journal_stats(trades)
    wd = {b['key']: b['n'] for b in s['by_weekday']}
    assert wd['Mon'] == 1 and wd['Tue'] == 2 and wd['unknown'] == 1 and 'Sat' not in wd
    assert s['news']['news_day']['n'] == 1 and s['news']['quiet_day']['n'] == 1 and s['news']['unknown']['n'] == 2


def test_behaviour_orders_each_day_by_entry_time_unknown_last():
    day = '2026-12-02'
    trades = [
        _t(-40, day=day, entry='', timestamp='2026-12-02T14:00:00Z'),   # unknown time: last
        _t(100, day=day, entry='10:30'),                               # second
        _t(-20, day=day, entry='09:35'),                               # first
        _t(70, day='2026-12-03', entry='09:40'),                       # first of its own day
    ]
    b = compute_journal_stats(trades)['behaviour']
    assert b['first_trade']['n'] == 2 and b['first_trade']['net'] == 50.0
    assert b['later_trades']['n'] == 2 and b['later_trades']['net'] == 60.0
    # 10:30 trade follows a loss; the unknown-time trade follows the 10:30 win.
    assert b['after_loss']['n'] == 1 and b['after_loss']['net'] == 100.0
    assert b['after_win']['n'] == 1 and b['after_win']['net'] == -40.0


def test_rules_followed_broken_and_mistake_flags():
    trades = [
        _t(50, risk_checklist=['SIZE_WITHIN_PLAN']),
        _t(-50, risk_checklist=['SIZE_WITHIN_PLAN'], behavioral_flags=['FOMO']),
        _t(-30, behavioral_flags=['revenge', 'FOMO']),
        _t(10),  # no checklist, no flag: not counted either way
    ]
    b = compute_journal_stats(trades)['behaviour']
    assert b['rules_followed']['n'] == 1 and b['rules_broken']['n'] == 2
    flags = {m['key']: m['n'] for m in b['mistake_flags']}
    assert flags == {'FOMO': 2, 'REVENGE': 1}
    assert b['mistake_flags'][0]['key'] == 'FOMO'


def test_confluences_compare_with_vs_without_among_tagged_trades_only():
    trades = ([_t(100, confluence_tags=['LIQUIDITY_SWEEP', 'FVG'])] * 5
              + [_t(-20, confluence_tags=['FVG'])] * 5
              + [_t(500)] * 3                               # no tags: excluded from the section
              + [_t(1, confluence_tags=['NOT_A_TAG'])])     # unknown only: no tags at all
    conf = {c['tag']: c for c in compute_journal_stats(trades)['confluences']}
    sweep = conf['LIQUIDITY_SWEEP']
    assert sweep['with']['n'] == 5 and sweep['without']['n'] == 5
    assert sweep['delta_avg'] == 120.0
    fvg = conf['FVG']
    assert fvg['with']['n'] == 10 and fvg['without']['n'] == 0 and fvg['delta_avg'] is None
    assert fvg['without']['avg'] is None
    assert len(conf) == 11 and conf['IFVG']['label'] == 'Inverse FVG'


def test_confluence_delta_needs_five_each_side():
    trades = [_t(10, confluence_tags=['SMT'])] * 4 + [_t(-10, confluence_tags=['FVG'])] * 9
    smt = next(c for c in compute_journal_stats(trades)['confluences'] if c['tag'] == 'SMT')
    assert smt['with']['n'] == 4 and smt['delta_avg'] is None


def test_targets_shares_and_stop_protection():
    trades = [_t(-50, target_reached='STOP', stop_protection='FVG'),
              _t(100, target_reached='T1', stop_protection='SWEEP_POINT'),
              _t(150, target_reached='T1', stop_protection='fvg'),
              _t(20, target_reached='BOGUS'), _t(20)]
    s = compute_journal_stats(trades)
    t = s['targets']
    assert t['n'] == 5 and t['known'] == 3 and t['unknown']['n'] == 2
    assert t['T1']['n'] == 2 and t['T1']['share'] == round(2 / 3, 4) and t['T3']['share'] == 0.0
    assert t['T3']['win_rate'] is None
    ps = {b['key']: b['n'] for b in s['protected_stop']}
    assert ps == {'FVG': 2, 'SWEEP_POINT': 1, 'OTE_RANGE': 0, 'HTF_LEVEL': 0, 'SWING': 0, 'OTHER': 0, 'unknown': 2}


def test_verdict_thresholds():
    assert js.verdict(19, [1.0, 2.0])[0] == 'not_enough'
    assert js.verdict(20, [0.01, 9.0])[0] == 'positive'
    assert js.verdict(20, [-9.0, -0.01])[0] == 'negative'
    assert js.verdict(20, [-1.0, 1.0])[0] == 'unclear'
    assert js.verdict(20, [0.0, 5.0])[0] == 'unclear'   # never rounded up
    assert js.verdict(25, None)[0] == 'not_enough'


def test_setup_verdict_end_to_end():
    winners = [_t(100 + i, setup='OTE') for i in range(20)]
    losers = [_t(-100 - i, setup='IFVG') for i in range(20)]
    mixed = [_t(100 if i % 2 else -100, setup='POWELL_10AM') for i in range(20)]
    s = compute_journal_stats(winners + losers + mixed)
    assert _setup(s, 'OTE')['verdict'] == 'positive'
    assert _setup(s, 'IFVG')['verdict'] == 'negative'
    assert _setup(s, 'POWELL_10AM')['verdict'] == 'unclear'


def test_ci_is_deterministic_and_only_from_five_trades():
    pnls = [120, -80, 45, -200, 310, -15, 60]
    a, b = js.bootstrap_ci(pnls), js.bootstrap_ci(list(pnls))
    assert a == b and a[0] < sum(pnls) / len(pnls) < a[1]
    assert js.bootstrap_ci([1, 2, 3, 4]) is None
    trades = [_t(p) for p in pnls]
    assert _setup(compute_journal_stats(trades), 'IFVG')['ci'] == a
    # computing other setups first does not change the range
    assert _setup(compute_journal_stats([_t(5, setup='OTE')] * 9 + trades), 'IFVG')['ci'] == a


def test_baselines_are_the_mechanical_constants():
    assert js.BASELINES['POWELL_10AM'] == {'source': 'H-011', 'n': 42, 'win_rate': 0.24, 'avg_1mnq': -9.1,
                                           'text': 'Mechanical rule: too rare to judge, no edge found'}
    assert js.BASELINES['IFVG']['n'] == 522 and js.BASELINES['IFVG']['avg_1mnq'] == -2.69
    assert js.BASELINES['OTE']['n'] == 711 and js.BASELINES['OTE']['avg_1mnq'] == -2.99
    assert all(b['text'].startswith('Mechanical rule') for b in js.BASELINES.values())


def test_tag_fields_validation():
    assert js.tag_fields({}) == {}
    out = js.tag_fields({'confluence_tags': ['fvg', 'FVG', 'SMT', 'nope', 3], 'target_reached': 't2',
                         'stop_protection': ''})
    assert out == {'confluence_tags': ['FVG', 'SMT'], 'target_reached': 'T2', 'stop_protection': None}
    assert js.tag_fields({'confluence_tags': 'FVG'}) == {'confluence_tags': []}
    with pytest.raises(ValueError):
        js.tag_fields({'target_reached': 'T9'})
    with pytest.raises(ValueError):
        js.tag_fields({'stop_protection': 'HOPE'})


def _payload(items, bls='ok'):
    return lambda days, now: {'status': 'ok', 'items': items,
                              'sources': [{'name': 'BLS', 'status': bls}, {'name': 'Fed', 'status': 'ok'}]}


def test_news_day_from_the_cached_calendar():
    today = date(2026, 12, 10)
    cpi = {'importance': 'high', 'time_et': '2026-12-09T08:30:00-05:00', 'title': 'Consumer Price Index'}
    low = {'importance': 'medium', 'time_et': '2026-12-08T10:00:00-05:00', 'title': '3-Year auction'}
    assert js.news_day_for('2026-12-09', _payload([cpi, low]), today) is True
    assert js.news_day_for('2026-12-08', _payload([cpi, low]), today) is False
    # BLS schedule not cached: the calendar cannot vouch for a quiet day
    assert js.news_day_for('2026-12-08', _payload([low], bls='unavailable'), today) is None
    # too old for the cache to vouch for a quiet day
    assert js.news_day_for('2026-10-01', _payload([]), today) is None
    assert js.news_day_for('2026-12-09', lambda days, now: {'status': 'none', 'items': [cpi], 'sources': []}, today) is None
    assert js.news_day_for('', _payload([]), today) is None
    assert js.news_day_for('2026-12-09', lambda **_: 1 / 0, today) is None
    assert js.news_day_for('2026-12-09', _payload([cpi]), datetime(2026, 12, 10, 9)) is True
