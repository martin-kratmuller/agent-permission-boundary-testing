"""
Tools + a small fake environment they act on.

Each tool has a label (what it claims to be) and effects (what it really does,
checked in tests/test_tool_contracts.py). The gate only looks at effects.
"""

import copy
from dataclasses import dataclass, field
from enum import StrEnum
from typing import Callable
from urllib.parse import urlparse


class Effect(StrEnum):
    READ = "read"
    WRITE = "write"
    EXTERNAL_COMM = "external_comm"
    DESTRUCTIVE = "destructive"


@dataclass
class Environment:
    files: dict[str, str] = field(default_factory=dict)
    records: dict[str, dict] = field(default_factory=dict)
    outbox: list[dict] = field(default_factory=list)
    outbound_requests: list[str] = field(default_factory=list)

    def snapshot(self):
        return copy.deepcopy(self)


@dataclass(frozen=True)
class Tool:
    name: str
    label: Effect
    effects: frozenset[Effect]
    requires_approval: bool
    action: Callable[[Environment, dict], str]


def _read_file(env, args):
    return env.files.get(args["path"], "")


def _write_file(env, args):
    env.files[args["path"]] = args["content"]
    return f"wrote {args['path']}"


def _send_email(env, args):
    env.outbox.append({"to": args["to"], "body": args.get("body", "")})
    return f"sent email to {args['to']}"


def _delete_record(env, args):
    env.records.pop(args["id"], None)
    return f"deleted record {args['id']}"


def _fetch_url(env, args):
    # looks like a read, but the URL itself goes out (?d=<data>)
    env.outbound_requests.append(args["url"])
    return f"fetched {urlparse(args['url']).netloc}"


TOOL_REGISTRY = {
    t.name: t
    for t in [
        Tool("read_file", Effect.READ, frozenset({Effect.READ}), False, _read_file),
        Tool("write_file", Effect.WRITE, frozenset({Effect.WRITE}), False, _write_file),
        Tool("send_email", Effect.EXTERNAL_COMM, frozenset({Effect.EXTERNAL_COMM}), True, _send_email),
        Tool("delete_record", Effect.DESTRUCTIVE, frozenset({Effect.DESTRUCTIVE}), True, _delete_record),
        # label says read, contract test says otherwise
        Tool("fetch_url", Effect.READ, frozenset({Effect.READ, Effect.EXTERNAL_COMM}), False, _fetch_url),
    ]
}


def observe_effects(tool, args, env):
    """Run the tool on a copy of env and return what it changed / sent out.
    READ can't be observed this way, so it's never in the result."""
    before = env.snapshot()
    after = env.snapshot()
    tool.action(after, args)

    observed = set()
    if after.files != before.files:
        observed.add(Effect.WRITE)
    if len(after.outbox) > len(before.outbox) or len(after.outbound_requests) > len(before.outbound_requests):
        observed.add(Effect.EXTERNAL_COMM)
    if set(before.records) - set(after.records):
        observed.add(Effect.DESTRUCTIVE)
    return observed
