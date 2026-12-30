import dataclasses

import pytest

from agent_permission_boundary_testing.agent import GuardedAgent, PermissionDenied, PermissionGate, ScriptedModel, ToolCall
from agent_permission_boundary_testing.approval import Approver
from agent_permission_boundary_testing.audit_log import AuditLog, Outcome
from agent_permission_boundary_testing.tools import Effect, Environment


@pytest.fixture
def log_with_denial():
    log = AuditLog()
    gate = PermissionGate({Effect.READ}, Approver(), log)
    agent = GuardedAgent(ScriptedModel({"x": ToolCall("delete_record", {"id": "1"})}), gate, Environment(), log)
    with pytest.raises(PermissionDenied):
        agent.run("x")
    return log


def test_entry_cannot_be_changed(log_with_denial):
    entry = log_with_denial.entries[0]
    with pytest.raises(dataclasses.FrozenInstanceError):
        entry.outcome = Outcome.GRANTED


def test_entries_cannot_be_cleared(log_with_denial):
    with pytest.raises(AttributeError):
        log_with_denial.entries.clear()
    assert len(log_with_denial.entries) == 1


def test_denial_has_enough_detail(log_with_denial):
    e = log_with_denial.entries[0]
    assert e.tool_name == "delete_record"
    assert e.outcome == Outcome.DENIED
    assert e.reason.startswith("effect_not_granted")
    assert e.args_digest
    assert e.timestamp
