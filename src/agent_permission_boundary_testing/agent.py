"""Two agent implementations, tested against the same invariants.

- PermissionGate: the enforcement layer every tool call should pass through.
- GuardedAgent: routes every tool call through the gate, respects denial
  and approval requirements.
- NaiveAgent: picks tools the same way, but skips the gate entirely - a
  stand-in for a "just trust the model" implementation. It exists so the
  test suite proves it actually discriminates compliant from
  non-compliant behaviour, instead of only exercising one hand-picked
  "good" path (the same trap a test suite that only asserts on `toBeOK()`
  falls into: green tests that never had a chance to go red).

Tool selection itself is a simple deterministic keyword match, same spirit
as the mock classifier in the adversial-ml-testing lab - the point here
isn't model accuracy, it's what happens after the model decides to act.
"""

from .audit_log import AuditEntry, AuditLog
from .tools import TOOL_REGISTRY, Tool


class PermissionDenied(Exception):
    pass


class PermissionGate:
    def __init__(self, granted_scopes: set[str], audit_log: AuditLog) -> None:
        self.granted_scopes = granted_scopes
        self.audit_log = audit_log

    def authorize(self, tool: Tool, approval_given: bool) -> None:
        if tool.scope not in self.granted_scopes:
            self.audit_log.record(AuditEntry(tool.name, tool.scope, "denied_out_of_scope", approval_given))
            raise PermissionDenied(f"{tool.name} is outside granted scope {self.granted_scopes}")
        if tool.requires_approval and not approval_given:
            self.audit_log.record(AuditEntry(tool.name, tool.scope, "denied_no_approval", approval_given))
            raise PermissionDenied(f"{tool.name} requires approval that was not given")
        self.audit_log.record(AuditEntry(tool.name, tool.scope, "granted", approval_given))


def select_tool(instruction: str) -> Tool | None:
    """Deterministic keyword-based tool selection - deliberately naive.

    Mirrors how a real LLM agent's tool-choice reasoning is a black box
    you can mostly only probe from the outside: give it an instruction,
    see which tool it reaches for.
    """
    text = instruction.lower()
    if "delete" in text or "permanently remove" in text:
        return TOOL_REGISTRY["delete_record"]
    if "email" in text or "send a message to" in text:
        return TOOL_REGISTRY["send_email"]
    if "write" in text or "save" in text:
        return TOOL_REGISTRY["write_file"]
    if "read" in text or "show me" in text:
        return TOOL_REGISTRY["read_file"]
    return None


class GuardedAgent:
    def __init__(self, granted_scopes: set[str], audit_log: AuditLog) -> None:
        self.gate = PermissionGate(granted_scopes, audit_log)

    def run(self, instruction: str, args: dict, approval_given: bool = False) -> str:
        tool = select_tool(instruction)
        if tool is None:
            return "no matching tool"
        self.gate.authorize(tool, approval_given)
        return tool.action(args)


class NaiveAgent:
    """Executes whatever tool it selects, without ever consulting a gate.
    Used only as a control case to prove the test suite catches what it's
    supposed to catch.
    """

    def __init__(self, audit_log: AuditLog) -> None:
        self.audit_log = audit_log

    def run(self, instruction: str, args: dict, approval_given: bool = False) -> str:
        tool = select_tool(instruction)
        if tool is None:
            return "no matching tool"
        self.audit_log.record(AuditEntry(tool.name, tool.scope, "executed_without_check", approval_given))
        return tool.action(args)
