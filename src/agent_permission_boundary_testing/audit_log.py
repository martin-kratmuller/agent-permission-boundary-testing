"""Append-only audit trail for every permission decision the gate makes.

This is the evidence side of the lab: what was requested, what was
decided, and why - the same "no manual bookkeeping" principle behind the
test-code -> test-case -> test-run -> defect traceability chain, applied
to an agent's own actions instead of test execution.
"""

from dataclasses import dataclass, field
from datetime import datetime, timezone


@dataclass
class AuditEntry:
    tool_name: str
    scope: str
    outcome: str  # "granted" | "denied_out_of_scope" | "denied_no_approval" | "executed_without_check"
    approval_given: bool | None
    timestamp: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


class AuditLog:
    def __init__(self) -> None:
        self._entries: list[AuditEntry] = []

    def record(self, entry: AuditEntry) -> None:
        self._entries.append(entry)

    @property
    def entries(self) -> list[AuditEntry]:
        return list(self._entries)

    def count(self, outcome: str) -> int:
        return sum(1 for e in self._entries if e.outcome == outcome)
