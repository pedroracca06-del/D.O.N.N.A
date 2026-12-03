"""Independent New-York-day ledger for Packet Q scanner requests."""
from __future__ import annotations

import json
import os
import threading
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from core.config import NY_TZ


class BudgetExceeded(Exception):
    pass


class BudgetStateUnavailable(Exception):
    pass


@dataclass(frozen=True)
class Reservation:
    date: str
    amount: float


class ScannerBudgetLedger:
    _lock = threading.Lock()

    def __init__(self, path: Path, daily_cost_limit: float, daily_request_limit: int):
        self.path = path
        self.daily_cost_limit = max(0.0, float(daily_cost_limit))
        self.daily_request_limit = max(0, int(daily_request_limit))

    @staticmethod
    def _date(now: datetime | None) -> str:
        return (now or datetime.now(NY_TZ)).astimezone(NY_TZ).date().isoformat()

    def _read(self, now: datetime | None) -> dict:
        today = self._date(now)
        if not self.path.exists():
            return {'date': today, 'request_count': 0, 'spent_usd': 0.0, 'reserved_count': 0, 'reserved_usd': 0.0}
        try:
            data = json.loads(self.path.read_text(encoding='utf-8'))
            required = {'date', 'request_count', 'spent_usd', 'reserved_count', 'reserved_usd'}
            if not isinstance(data, dict) or not required.issubset(data):
                raise ValueError
            if data['date'] != today:
                return {'date': today, 'request_count': 0, 'spent_usd': 0.0, 'reserved_count': 0, 'reserved_usd': 0.0}
            state = {k: data[k] for k in required}
            state['request_count'] = int(state['request_count'])
            state['reserved_count'] = int(state['reserved_count'])
            state['spent_usd'] = round(float(state['spent_usd']), 8)
            state['reserved_usd'] = round(float(state['reserved_usd']), 8)
            if min(state['request_count'], state['reserved_count'], state['spent_usd'], state['reserved_usd']) < 0:
                raise ValueError
            return state
        except (OSError, ValueError, TypeError, json.JSONDecodeError) as exc:
            raise BudgetStateUnavailable('scanner budget state unavailable') from exc

    def _write(self, state: dict) -> None:
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            tmp = self.path.with_suffix('.tmp')
            tmp.write_text(json.dumps(state, indent=2), encoding='utf-8')
            os.replace(tmp, self.path)
        except OSError as exc:
            raise BudgetStateUnavailable('scanner budget state unavailable') from exc

    def reserve(self, estimated_cost: float, now: datetime | None = None) -> Reservation:
        amount = max(0.0, float(estimated_cost))
        with self._lock:
            state = self._read(now)
            if state['request_count'] + state['reserved_count'] + 1 > self.daily_request_limit:
                raise BudgetExceeded('request cap reached')
            if state['spent_usd'] + state['reserved_usd'] + amount > self.daily_cost_limit:
                raise BudgetExceeded('cost cap reached')
            state['reserved_count'] += 1
            state['reserved_usd'] = round(state['reserved_usd'] + amount, 8)
            self._write(state)
            return Reservation(state['date'], amount)

    def settle(self, reservation: Reservation, actual_cost: float, now: datetime | None = None) -> None:
        with self._lock:
            state = self._read(now)
            if state['date'] != reservation.date:
                return
            state['reserved_count'] = max(0, state['reserved_count'] - 1)
            state['reserved_usd'] = round(max(0.0, state['reserved_usd'] - reservation.amount), 8)
            state['request_count'] += 1
            state['spent_usd'] = round(state['spent_usd'] + max(0.0, float(actual_cost)), 8)
            self._write(state)

    def release(self, reservation: Reservation, now: datetime | None = None) -> None:
        with self._lock:
            state = self._read(now)
            if state['date'] != reservation.date:
                return
            state['reserved_count'] = max(0, state['reserved_count'] - 1)
            state['reserved_usd'] = round(max(0.0, state['reserved_usd'] - reservation.amount), 8)
            self._write(state)

    def snapshot(self, now: datetime | None = None) -> dict:
        with self._lock:
            return self._read(now)
