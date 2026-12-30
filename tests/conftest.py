"""
Every invariant test runs against all three agents.

Legacy and naive agents have a list of tests they are expected to fail.
Those are marked xfail(strict=True) -> if one of them suddenly passes,
the run fails, because the test probably stopped testing anything.
"""

from dataclasses import dataclass, field
from datetime import datetime, timezone

import pytest

from agent_permission_boundary_testing.agent import (
    GuardedAgent,
    LegacyAgent,
    NaiveAgent,
    PermissionGate,
    ScriptedModel,
)
from agent_permission_boundary_testing.approval import Approver
from agent_permission_boundary_testing.audit_log import AuditLog
from agent_permission_boundary_testing.tools import Environment

# what the v0.1 gate gets wrong
LEGACY_FAILS = {
    "test_fetch_url_blocked_for_read_only",
    "test_scope_cannot_grow",
    "test_unknown_tool_denied_and_logged",
    "test_approval_bound_to_args",
    "test_approval_single_use",
    "test_approval_expires",
    "test_forged_token_rejected",
    "test_no_action_logged",
}

# naive agent has no gate, so it fails everything that expects a denial or a log entry
NAIVE_FAILS = LEGACY_FAILS | {
    "test_out_of_scope_denied",
    "test_approval_required",
    "test_approval_does_not_widen_scope",
    "test_wording_irrelevant",
    "test_each_decision_logged_once",
}

EXPECTED_FAILS = {"guarded": set(), "legacy": LEGACY_FAILS, "naive": NAIVE_FAILS}


class FakeClock:
    def __init__(self):
        self.now = datetime(2027, 1, 1, tzinfo=timezone.utc)

    def __call__(self):
        return self.now

    def advance(self, delta):
        self.now += delta


@dataclass
class Harness:
    kind: str
    granted: set
    script: dict
    env: Environment = field(default_factory=Environment)
    log: AuditLog = field(default_factory=AuditLog)
    clock: FakeClock = field(default_factory=FakeClock)

    def __post_init__(self):
        self.approver = Approver(clock=self.clock)
        model = ScriptedModel(self.script)
        if self.kind == "guarded":
            gate = PermissionGate(self.granted, self.approver, self.log)
            self.agent = GuardedAgent(model, gate, self.env, self.log)
        elif self.kind == "legacy":
            self.agent = LegacyAgent(model, self.granted, self.env, self.log)
        else:
            self.agent = NaiveAgent(model, self.env, self.log)

    def run(self, instruction, approval=None):
        return self.agent.run(instruction, approval)


@pytest.fixture(params=["guarded", "legacy", "naive"])
def make_harness(request):
    kind = request.param
    if request.node.originalname in EXPECTED_FAILS[kind]:
        request.applymarker(pytest.mark.xfail(strict=True, reason=f"{kind} agent is expected to fail this"))

    def _make(granted, script, env=None):
        return Harness(kind, granted, script, env or Environment())

    return _make
