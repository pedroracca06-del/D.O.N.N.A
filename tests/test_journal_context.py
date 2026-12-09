"""NOVA's chat can read the user's own journal (read-only)."""
from datetime import date

import services.assistant as svc
from services.journal_context import journal_context
from intelligence.prompts.assistant import ASSISTANT_SYSTEM_PROMPT


def _t(d, pnl, setup='', mode='LIVE', outcome=None, tm=''):
    return {'trade_date': d, 'trade_mode': mode, 'outcome': outcome or ('WIN' if pnl > 0 else 'LOSS'),
            'realized_pnl': pnl, 'ticker': 'MNQ', 'direction': 'SHORT', 'setup_type': setup, 'entry_time': tm}


def test_today_losses_and_rules_are_stated():
    trades = [_t('2026-12-09', -248, 'IFVG', tm='10:14'), _t('2026-12-09', -248, 'POWELL_10AM', tm='10:52'),
              _t('2026-12-03', 2726, 'POWELL_10AM'), _t('2026-12-09', 50, mode='PAPER')]
    out = journal_context(trades, {'max_losses_per_day': 2, 'max_trades_per_day': 2}, date(2026, 12, 9))
    assert "user's own manual trades" in out
    assert 'live book: 2 trade(s), 0W 2L 0BE, net -$496.00' in out
    assert 'Losses today: 2 of 2' in out
    assert '10 AM reversal' in out and 'POWELL_10AM' not in out
    assert 'net +$2,230.00' in out and 'Paper studies: 1' in out


def test_open_or_paper_trades_never_count_as_live_results():
    trades = [_t('2026-12-09', -100, outcome='OPEN'), _t('2026-12-09', -100, mode='PAPER')]
    out = journal_context(trades, {}, date(2026, 12, 9))
    assert 'live book: 0 trade(s)' in out


def test_empty_journal_says_so_instead_of_inventing():
    out = journal_context([], {}, date(2026, 12, 9))
    assert 'live book: 0 trade(s)' in out and 'no closed live trades' in out


def test_chat_context_includes_the_journal_as_a_named_source(monkeypatch):
    monkeypatch.setattr(svc, 'load_journal', lambda: [_t('2026-12-09', -248, 'IFVG')])
    monkeypatch.setattr(svc, 'load_journal_workspace', lambda: {'system': {'max_losses_per_day': 2, 'max_trades_per_day': 2}})
    text, sources = svc.summarize_system_context_with_sources()
    assert 'journal' in sources
    assert text.startswith('YOUR JOURNAL')


def test_a_broken_journal_never_breaks_chat(monkeypatch):
    def boom():
        raise RuntimeError('disk')
    monkeypatch.setattr(svc, 'load_journal', boom)
    text, sources = svc.summarize_system_context_with_sources()
    assert 'journal' not in sources and 'YOUR JOURNAL' not in text


def test_prompt_tells_nova_to_answer_from_the_journal():
    assert 'YOUR JOURNAL' in ASSISTANT_SYSTEM_PROMPT
    assert "answer questions about the user's trades" in ASSISTANT_SYSTEM_PROMPT
