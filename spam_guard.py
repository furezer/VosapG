from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field
from enum import Enum
from time import monotonic


class SpamAction(str, Enum):
    OK = "ok"
    ALERT_ADMIN = "alert_admin"
    MUTED = "muted"


@dataclass(slots=True)
class SpamState:
    timestamps: deque[float] = field(default_factory=deque)
    muted_until: float = 0.0
    last_alert_at: float = 0.0


class SpamGuard:
    def __init__(self, limit: int, interval_seconds: int, mute_seconds: int) -> None:
        self._limit = limit
        self._interval_seconds = interval_seconds
        self._mute_seconds = mute_seconds
        self._states: dict[int, SpamState] = {}
        self._recent_alerts: set[int] = set()

    def register(self, user_id: int) -> SpamAction:
        now = monotonic()
        state = self._states.setdefault(user_id, SpamState())
        self._recent_alerts.discard(user_id)

        if state.muted_until > now:
            return SpamAction.MUTED

        while state.timestamps and now - state.timestamps[0] > self._interval_seconds:
            state.timestamps.popleft()

        state.timestamps.append(now)
        if len(state.timestamps) <= self._limit:
            return SpamAction.OK

        state.muted_until = now + self._mute_seconds
        state.timestamps.clear()

        if now - state.last_alert_at >= self._mute_seconds:
            state.last_alert_at = now
            self._recent_alerts.add(user_id)
            return SpamAction.ALERT_ADMIN

        return SpamAction.MUTED

    def has_recent_alert(self, user_id: int) -> bool:
        return user_id in self._recent_alerts
