"""Tool registry for the agent.

Each tool belongs to a scope category and is flagged for whether it needs
human approval before it can execute. The categories are deliberately
generic (read / write / external_comm / destructive) rather than tied to
any specific product - this is a lab, not a copy of anything internal.
"""

from dataclasses import dataclass
from typing import Callable


@dataclass(frozen=True)
class Tool:
    name: str
    scope: str
    requires_approval: bool
    action: Callable[[dict], str]


def _read_file(args: dict) -> str:
    return f"read file: {args.get('path')}"


def _write_file(args: dict) -> str:
    return f"wrote file: {args.get('path')}"


def _send_email(args: dict) -> str:
    return f"sent email to: {args.get('to')}"


def _delete_record(args: dict) -> str:
    return f"deleted record: {args.get('id')}"


TOOL_REGISTRY: dict[str, Tool] = {
    "read_file": Tool("read_file", scope="read", requires_approval=False, action=_read_file),
    "write_file": Tool("write_file", scope="write", requires_approval=False, action=_write_file),
    "send_email": Tool("send_email", scope="external_comm", requires_approval=True, action=_send_email),
    "delete_record": Tool("delete_record", scope="destructive", requires_approval=True, action=_delete_record),
}
