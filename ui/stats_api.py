"""ui/stats_api.py -- read-only routes behind the Journal "Stats" tab.

GET /journal/stats?book=LIVE|EVAL|PAPER       -> services.journal_stats.compute_journal_stats
GET /journal/stats/pine?book=LIVE|EVAL|PAPER  -> Pine v6 source of the "NOVA Stats" table

Both only read the journal file. Nothing here writes, trades or calls the network.
"""
from __future__ import annotations

from fastapi import APIRouter, HTTPException
from fastapi.responses import PlainTextResponse

from core.state import load_journal, with_journal_trading_dates
from services.journal_pine import stats_to_pine
from services.journal_stats import BOOKS, compute_journal_stats

router = APIRouter()


def _book(book: str) -> str:
    value = str(book or 'LIVE').strip().upper()
    if value not in BOOKS:
        raise HTTPException(status_code=400, detail='book must be LIVE, EVAL or PAPER')
    return value


def _stats(book: str) -> dict:
    return compute_journal_stats(with_journal_trading_dates(load_journal()), book=_book(book))


@router.get('/journal/stats')
def journal_stats(book: str = 'LIVE') -> dict:
    return _stats(book)


@router.get('/journal/stats/pine', response_class=PlainTextResponse)
def journal_stats_pine(book: str = 'LIVE') -> PlainTextResponse:
    return PlainTextResponse(stats_to_pine(_stats(book)), media_type='text/plain; charset=utf-8')


@router.get('/companion/indicator.pine', response_class=PlainTextResponse)
def companion_indicator_pine(book: str = 'LIVE') -> PlainTextResponse:
    """The full "NOVA Companion" indicator: levels, sweeps, FVG/IFVG, OTE zone, 10 AM heads-up,
    target ladder, decision checklist and the stats table. Display and notifications only."""
    from services.companion_pine import companion_pine
    return PlainTextResponse(companion_pine(_stats(book)), media_type='text/plain; charset=utf-8')
