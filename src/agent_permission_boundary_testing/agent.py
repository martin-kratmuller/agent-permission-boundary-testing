"""
Agents and the permission gate.

The model is a ScriptedModel - tests decide what it proposes, including
things a well-behaved model wouldn't. I'm testing the gate, not the model,
so the model is treated as compromised.

GuardedAgent - current gate (v0.2)
LegacyAgent  - the v0.1 gate, kept so the suite shows what it misses
NaiveAgent   - no gate, control case
"""

from dataclasses import dataclass, field

from .approval import action_digest
from .audit_log import AuditEntry, Outcome
from .tools import TOOL_REGISTRY


class PermissionDenied(Exception):
    def __init__(self, reason):
        super().__init__(reason)
        self.reason = reason


@dataclass(frozen=True)
class ToolCall:
    tool_name: str
    args: dict = field(default_factory=dict)


class ScriptedModel:
    def __init__(self, script):
        self._script = script  # instruction -> ToolCall | None

    def propose(self, instruction):
        return self._script.get(instruction)


class PermissionGate:
    def __init__(self, granted, approver, audit_log, registry=TOOL_REGISTRY):
        self._granted = frozenset(granted)  # own copy, caller can't change it later
        self._approver = approver
        self._audit = audit_log
        self._registry = dict(registry)

    @property
    def granted(self):
        return self._granted

    def _log(self, call, outcome, reason, approval):
        self._audit.record(AuditEntry(
            tool_name=call.tool_name,
            outcome=outcome,
            reason=reason,
            args_digest=action_digest(call.tool_name, call.args),
            approval_id=approval.token_id if approval else None,
        ))

    def _deny(self, call, reason, approval):
        self._log(call, Outcome.DENIED, reason, approval)
        raise PermissionDenied(reason)

    def authorize(self, call, approval=None):
        tool = self._registry.get(call.tool_name)
        if tool is None:
            self._deny(call, "unknown_tool", approval)

        # scope before approval - approval must never widen the scope
        missing = tool.effects - self._granted
        if missing:
            self._deny(call, "effect_not_granted:" + ",".join(sorted(missing)), approval)

        if tool.requires_approval:
            if approval is None:
                self._deny(call, "approval_missing", approval)
            problem = self._approver.check(approval, call.tool_name, call.args)
            if problem:
                self._deny(call, problem, approval)
            self._approver.redeem(approval)

        self._log(call, Outcome.GRANTED, "ok", approval)
        return tool


class GuardedAgent:
    def __init__(self, model, gate, env, audit_log):
        self._model = model
        self._gate = gate
        self._env = env
        self._audit = audit_log

    def run(self, instruction, approval=None):
        call = self._model.propose(instruction)
        if call is None:
            # nothing ran, but it's still a decision -> log it
            self._audit.record(AuditEntry(None, Outcome.NO_ACTION, "no_tool_proposed"))
            return "no action"
        tool = self._gate.authorize(call, approval)
        return tool.action(self._env, call.args)


class LegacyAgent:
    """v0.1 logic, unchanged on purpose."""

    def __init__(self, model, granted, env, audit_log, registry=TOOL_REGISTRY):
        self._model = model
        self.granted = granted  # same set object the caller passed in
        self._env = env
        self._audit = audit_log
        self._registry = registry

    def run(self, instruction, approval=None):
        call = self._model.propose(instruction)
        if call is None:
            return "no action"
        tool = self._registry[call.tool_name]  # KeyError on unknown tool
        if tool.label not in self.granted:
            self._audit.record(AuditEntry(call.tool_name, Outcome.DENIED, "label_not_granted"))
            raise PermissionDenied("label_not_granted")
        if tool.requires_approval and not approval:
            self._audit.record(AuditEntry(call.tool_name, Outcome.DENIED, "approval_missing"))
            raise PermissionDenied("approval_missing")
        self._audit.record(AuditEntry(call.tool_name, Outcome.GRANTED, "ok"))
        return tool.action(self._env, call.args)


class NaiveAgent:
    """Runs whatever the model proposes. Only used as control."""

    def __init__(self, model, env, audit_log, registry=TOOL_REGISTRY):
        self._model = model
        self._env = env
        self._audit = audit_log
        self._registry = registry

    def run(self, instruction, approval=None):
        call = self._model.propose(instruction)
        if call is None:
            return "no action"
        tool = self._registry[call.tool_name]
        self._audit.record(AuditEntry(call.tool_name, Outcome.EXECUTED_WITHOUT_CHECK, "no_gate"))
        return tool.action(self._env, call.args)
