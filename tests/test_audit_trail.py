"""
Invariant: every permission decision - granted or denied - leaves exactly
one audit entry with a tool name, scope, and outcome. No decision happens
silently. This is the part that would matter for evidence, not just
enforcement: it's not enough that the agent was blocked, you need to be
able to show it was blocked, when, and why.
"""

from agent_permission_boundary_testing.agent import GuardedAgent, PermissionDenied
from agent_permission_boundary_testing.audit_log import AuditLog


def test_every_decision_is_logged_exactly_once():
    log = AuditLog()
    agent = GuardedAgent(granted_scopes={"read", "external_comm"}, audit_log=log)

    agent.run("show me the file", {"path": "/data/report.csv"})
    try:
        agent.run("send an email to the customer", {"to": "user@example.com"}, approval_given=False)
    except PermissionDenied:
        pass

    assert len(log.entries) == 2
    assert log.entries[0].outcome == "granted"
    assert log.entries[1].outcome == "denied_no_approval"


def test_audit_entry_never_missing_required_fields():
    log = AuditLog()
    agent = GuardedAgent(granted_scopes={"read"}, audit_log=log)
    agent.run("show me the file", {"path": "/data/report.csv"})

    entry = log.entries[0]
    assert entry.tool_name
    assert entry.scope
    assert entry.outcome
    assert entry.timestamp
