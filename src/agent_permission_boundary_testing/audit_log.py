"""
Audit log of every gate decision.

Entries are frozen and the log only returns a tuple.
TODO v0.4: hash chain + fail-closed (no log entry -> no action)
"""

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import StrEnum


class Outcome(StrEnum):
    GRANTED = "granted"
    DENIED = "denied"
    NO_ACTION = "no_action"
    EXECUTED_WITHOUT_CHECK = "executed_without_check"


@dataclass(frozen=True)
class AuditEntry:
    tool_name: str | None
    outcome: Outcome
    reason: str
    args_digest: str | None = None
    approval_id: str | None = None
    timestamp: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


class AuditLog:
    def __init__(self):
        self._entries = []

    def record(self, entry):
        self._entries.append(entry)

    @property
    def entries(self):
        return tuple(self._entries)

    def count(self, outcome):
        return sum(1 for e in self._entries if e.outcome == outcome)
