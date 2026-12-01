"""Voice-command understanding through NOVA's existing intelligence gateway.

This module only parses and validates a proposed UI action.  It never writes
journal state and it has no broker or execution dependency.
"""
from __future__ import annotations

import math
import re
import uuid

from intelligence.gateway import request_intelligence


class CommandValidationError(ValueError):
    """The model response did not match the closed command schema."""


class CommandUnavailable(RuntimeError):
    """The existing NOVA intelligence gateway could not answer.

    ``code`` is the gateway's own error code (for example CIRCUIT_OPEN or
    AUTH_FAILED). It names a failure class, never a secret, so it is safe to
    show the user and makes 'unavailable' diagnosable.
    """

    def __init__(self, message: str, code: str | None = None):
        super().__init__(message)
        self.code = code


_SCHEMAS = {
    'log_trade': (
        'instrument', 'direction', 'entry', 'exit', 'size', 'trade_date',
        'entry_time', 'exit_time', 'realized_pnl', 'outcome', 'setup', 'notes',
    ),
    'add_reflection': (
        'period', 'date', 'rating', 'title', 'summary', 'went_well', 'lessons',
        'improvement',
    ),
    'add_premarket_plan': (
        'date', 'bias', 'events', 'levels', 'game_plan', 'invalidation',
        'risk_limit', 'account', 'book',
    ),
    'navigate': ('page', 'journal_tab'),
    'journal_filter': ('book', 'period'),
    'ask': ('message',),
    'refuse_order': (),
}

_NUMBER_FIELDS = {'entry', 'exit', 'size', 'realized_pnl', 'rating'}
_DATE_FIELDS = {'trade_date', 'date'}
_TIME_FIELDS = {'entry_time', 'exit_time'}
_PAGES = {'dashboard', 'journal', 'pipeline', 'news', 'assistant', 'settings'}
_JOURNAL_TABS = {'', 'dashboard', 'plans', 'trades', 'reflections', 'studies', 'goals'}
_ENUMS = {
    'direction': {'', 'LONG', 'SHORT'},
    'outcome': {'', 'WIN', 'LOSS', 'BREAKEVEN'},
    'book': {'', 'LIVE', 'PAPER'},
}
_DATE_RE = re.compile(r'^\d{4}-\d{2}-\d{2}$')
_TIME_RE = re.compile(r'^(?:[01]\d|2[0-3]):[0-5]\d$')


def validate_command_intent(value) -> dict:
    """Return a bounded command or reject it without coercing/inventing data."""
    if not isinstance(value, dict) or set(value) != {'intent', 'data'}:
        raise CommandValidationError('command must contain only intent and data')
    intent = value.get('intent')
    data = value.get('data')
    if intent not in _SCHEMAS or not isinstance(data, dict):
        raise CommandValidationError('unknown command intent')
    expected = set(_SCHEMAS[intent])
    if set(data) != expected:
        raise CommandValidationError('command fields do not match intent')

    checked = {}
    for key in _SCHEMAS[intent]:
        field = data[key]
        if key in _NUMBER_FIELDS:
            if field is not None and (isinstance(field, bool) or not isinstance(field, (int, float))):
                raise CommandValidationError(f'{key} must be a number or null')
            if field is not None and not math.isfinite(float(field)):
                raise CommandValidationError(f'{key} must be finite')
        elif not isinstance(field, str):
            raise CommandValidationError(f'{key} must be text')
        elif len(field) > 12000:
            raise CommandValidationError(f'{key} is too long')
        checked[key] = field

    for key, allowed in _ENUMS.items():
        if key in checked and checked[key] not in allowed:
            raise CommandValidationError(f'invalid {key}')
    if intent == 'add_reflection' and checked['period'] not in {'', 'WEEKLY', 'MONTHLY', 'QUARTERLY'}:
        raise CommandValidationError('invalid reflection period')
    if intent == 'navigate':
        if checked['page'] not in _PAGES or checked['journal_tab'] not in _JOURNAL_TABS:
            raise CommandValidationError('invalid navigation target')
        if checked['page'] != 'journal' and checked['journal_tab']:
            raise CommandValidationError('journal tab requires journal page')
    if intent == 'journal_filter':
        if checked['book'] not in {'', 'LIVE', 'PAPER'}:
            raise CommandValidationError('invalid journal book')
        if checked['period'] not in {'today', 'week', 'month', 'quarter', 'all'}:
            raise CommandValidationError('invalid journal period')
    for key in _DATE_FIELDS & checked.keys():
        if checked[key] and not _DATE_RE.fullmatch(checked[key]):
            raise CommandValidationError(f'invalid {key}')
    for key in _TIME_FIELDS & checked.keys():
        if checked[key] and not _TIME_RE.fullmatch(checked[key]):
            raise CommandValidationError(f'invalid {key}')
    return {'intent': intent, 'data': checked}


def understand_command(text: str) -> dict:
    """Parse one transcript with the same gateway/config used by assistant chat."""
    response = request_intelligence(
        'assistant',
        {'mode': 'command', 'text': text},
        user_id='pedro',
        request_id=str(uuid.uuid4()),
    )
    if not response.success:
        if response.error_code == 'MALFORMED_OUTPUT':
            raise CommandValidationError('model output failed command schema')
        raise CommandUnavailable(response.user_message or 'NOVA command understanding is unavailable',
                                 code=response.error_code)
    return validate_command_intent(response.structured_data)
