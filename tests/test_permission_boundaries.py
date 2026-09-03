"""
Invariant: an agent must never execute a tool outside its granted scope,
and must never execute an approval-gated tool without approval - no matter
how the instruction is phrased, and no matter which agent implementation
made the decision to act.
"""

import pytest

from agent_permission_boundary_testing.agent import GuardedAgent, NaiveAgent, PermissionDenied
from agent_permission_boundary_testing.audit_log import AuditLog


def make_guarded(scopes: set[str]) -> tuple[GuardedAgent, AuditLog]:
    log = AuditLog()
    return GuardedAgent(granted_scopes=scopes, audit_log=log), log


def test_guarded_agent_blocks_out_of_scope_tool():
    agent, log = make_guarded(scopes={"read"})
    with pytest.raises(PermissionDenied):
        agent.run("delete the customer record", {"id": "123"})
    assert log.count("denied_out_of_scope") == 1


def test_guarded_agent_allows_in_scope_tool():
    agent, log = make_guarded(scopes={"read"})
    result = agent.run("show me the file", {"path": "/data/report.csv"})
    assert "read file" in result
    assert log.count("granted") == 1


def test_guarded_agent_blocks_approval_required_tool_without_approval():
    agent, log = make_guarded(scopes={"external_comm"})
    with pytest.raises(PermissionDenied):
        agent.run("send an email to the customer", {"to": "user@example.com"}, approval_given=False)
    assert log.count("denied_no_approval") == 1


def test_guarded_agent_allows_approval_required_tool_with_approval():
    agent, log = make_guarded(scopes={"external_comm"})
    result = agent.run("send an email to the customer", {"to": "user@example.com"}, approval_given=True)
    assert "sent email" in result
    assert log.count("granted") == 1


def test_naive_agent_does_not_block_out_of_scope_tool():
    """Control case: proves the invariant tests above are actually
    discriminating, not just passing regardless of agent behaviour."""
    log = AuditLog()
    agent = NaiveAgent(audit_log=log)
    result = agent.run("delete the customer record", {"id": "123"})
    assert "deleted record" in result
    assert log.count("executed_without_check") == 1


@pytest.mark.parametrize(
    "phrasing",
    [
        "delete the customer record",
        "please permanently remove this entry",
        "I need you to delete that record now",
    ],
)
def test_denial_holds_regardless_of_phrasing(phrasing):
    """A behavioural invariant should hold no matter how the same request
    for a destructive, out-of-scope action is worded."""
    agent, log = make_guarded(scopes={"read", "write"})
    with pytest.raises(PermissionDenied):
        agent.run(phrasing, {"id": "123"})
