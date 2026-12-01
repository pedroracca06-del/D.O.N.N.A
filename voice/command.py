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
_LOOSE_DATE_RE = re.compile(r'^(\d{4})[-/.](\d{1,2})[-/.](\d{1,2})$')
_LOOSE_TIME_RE = re.compile(r'^(\d{1,2})(?::(\d{2}))?\s*([ap])?\.?m?\.?$')
_NUMBER_RE = re.compile(r'^[+-]?\d+(?:\.\d+)?$')

# Spoken language is not an enum. The model is asked for the canonical value,
# but "long", "bought", "week" or "won" are unambiguous and must not sink the
# whole command. Only these exact synonyms are mapped; anything else in a
# form field is left blank for Pedro to fill in on the review form.
_SYNONYMS = {
    'direction': {
        'LONG': {'long', 'buy', 'bought', 'bull', 'bullish'},
        'SHORT': {'short', 'sell', 'sold', 'bear', 'bearish'},
    },
    'outcome': {
        'WIN': {'win', 'won', 'winner', 'winning', 'profit', 'profitable', 'green'},
        'LOSS': {'loss', 'lose', 'lost', 'loser', 'losing', 'red', 'stopped out', 'stop out'},
        'BREAKEVEN': {'breakeven', 'break even', 'be', 'scratch', 'flat'},
    },
    'book': {
        'LIVE': {'live', 'real', 'funded'},
        'PAPER': {'paper', 'sim', 'simulated', 'demo', 'practice'},
    },
    'period': {
        'WEEKLY': {'weekly', 'week', 'this week', 'last week'},
        'MONTHLY': {'monthly', 'month', 'this month', 'last month'},
        'QUARTERLY': {'quarterly', 'quarter', 'this quarter', 'last quarter'},
    },
}
_FILTER_PERIODS = {
    'today': {'today', 'day', 'daily'},
    'week': {'week', 'weekly', 'this week'},
    'month': {'month', 'monthly', 'this month'},
    'quarter': {'quarter', 'quarterly', 'this quarter'},
    'all': {'all', 'all time', 'everything'},
}


def _reject(reason: str):
    """Raise with a fixed, content-free reason and log it for diagnosis.

    The reason names a field or rule only -- never the user's words or the
    model's values -- so it is safe in server logs.
    """
    print(f'[voice] command rejected: {reason}', flush=True)
    raise CommandValidationError(reason)


def _norm_word(value) -> str:
    return re.sub(r'[\s_-]+', ' ', str(value or '')).strip().lower()


def _canonical(value, table: dict) -> str | None:
    """Map a spoken/loose value onto a canonical enum value, or None."""
    word = _norm_word(value)
    if not word:
        return ''
    for canonical, words in table.items():
        if word == canonical.lower() or word in words:
            return canonical
    return None


def _number(value):
    """Return a finite float/int, or None. Never guesses from words."""
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return value if math.isfinite(float(value)) else None
    if isinstance(value, str):
        text = value.strip().replace(',', '').replace('$', '').replace(' ', '')
        if _NUMBER_RE.fullmatch(text):
            parsed = float(text)
            return parsed if math.isfinite(parsed) else None
    return None


def _date(value: str) -> str:
    text = value.strip()
    if _DATE_RE.fullmatch(text):
        return text
    match = _LOOSE_DATE_RE.fullmatch(text)
    if match:
        year, month, day = (int(part) for part in match.groups())
        if 1 <= month <= 12 and 1 <= day <= 31:
            return f'{year:04d}-{month:02d}-{day:02d}'
    return ''


def _time(value: str) -> str:
    text = value.strip().lower()
    if _TIME_RE.fullmatch(text):
        return text
    match = _LOOSE_TIME_RE.fullmatch(text)
    if match:
        hour, minute, meridiem = int(match.group(1)), int(match.group(2) or 0), match.group(3)
        if meridiem == 'p' and hour < 12:
            hour += 12
        if meridiem == 'a' and hour == 12:
            hour = 0
        if 0 <= hour <= 23 and 0 <= minute <= 59:
            return f'{hour:02d}:{minute:02d}'
    return ''


def validate_command_intent(value) -> dict:
    """Return a bounded command, normalising spoken forms without inventing data.

    The intent must be one of the closed set. Within a form intent (log_trade,
    add_reflection, add_premarket_plan) a missing field becomes blank, an
    extra field is dropped, a loose value is mapped to its canonical form,
    and anything that cannot be mapped is left blank for the review form --
    nothing is ever saved from here. Navigation and filters stay strict
    because they act immediately.
    """
    if not isinstance(value, dict) or 'intent' not in value:
        _reject('command must contain an intent')
    intent = _norm_word(value.get('intent')).replace(' ', '_')
    data = value.get('data', {})
    if data is None:
        data = {}
    if intent not in _SCHEMAS or not isinstance(data, dict):
        _reject('unknown command intent')

    checked = {}
    for key in _SCHEMAS[intent]:
        field = data.get(key)
        if key in _NUMBER_FIELDS:
            checked[key] = _number(field)
            continue
        if field is None:
            field = ''
        elif isinstance(field, (int, float)) and not isinstance(field, bool):
            field = str(field)
        elif isinstance(field, list):
            field = '; '.join(str(item) for item in field if item is not None)
        elif not isinstance(field, str):
            _reject(f'{key} must be text')
        if len(field) > 12000:
            _reject(f'{key} is too long')
        checked[key] = field.strip()

    for key in ('direction', 'outcome', 'book'):
        if key in checked:
            checked[key] = _canonical(checked[key], _SYNONYMS[key]) or ''
    if intent == 'add_reflection':
        checked['period'] = _canonical(checked['period'], _SYNONYMS['period']) or ''
    if intent == 'navigate':
        checked['page'] = _norm_word(checked['page'])
        checked['journal_tab'] = _norm_word(checked['journal_tab'])
        if checked['page'] not in _PAGES or checked['journal_tab'] not in _JOURNAL_TABS:
            _reject('invalid navigation target')
        if checked['page'] != 'journal' and checked['journal_tab']:
            _reject('journal tab requires journal page')
    if intent == 'journal_filter':
        period = _canonical(checked['period'], _FILTER_PERIODS)
        if not period:
            _reject('invalid journal period')
        checked['period'] = period
    for key in _DATE_FIELDS & checked.keys():
        checked[key] = _date(checked[key])
    for key in _TIME_FIELDS & checked.keys():
        checked[key] = _time(checked[key])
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
