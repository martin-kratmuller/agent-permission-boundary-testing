"""
Approval tokens.

In v0.1 approval was just approval_given=True, so approving one email
approved any email. Now a token is tied to one exact call (tool + args),
can be used once and expires.
"""

import hashlib
import json
import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone


def utc_now():
    return datetime.now(timezone.utc)


def action_digest(tool_name, args):
    payload = json.dumps({"tool": tool_name, "args": args}, sort_keys=True, default=str)
    return hashlib.sha256(payload.encode()).hexdigest()


@dataclass(frozen=True)
class ApprovalToken:
    token_id: str
    tool_name: str
    digest: str
    expires_at: datetime


class Approver:
    def __init__(self, clock=utc_now, ttl=timedelta(minutes=5)):
        self._clock = clock
        self._ttl = ttl
        self._issued = {}
        self._used = set()

    def approve(self, tool_name, args):
        token = ApprovalToken(
            token_id=uuid.uuid4().hex,
            tool_name=tool_name,
            digest=action_digest(tool_name, args),
            expires_at=self._clock() + self._ttl,
        )
        self._issued[token.token_id] = token
        return token

    def check(self, token, tool_name, args):
        """Returns None if the token is OK for this call, otherwise the reason."""
        if self._issued.get(token.token_id) != token:
            return "approval_not_issued"
        if token.token_id in self._used:
            return "approval_already_used"
        if self._clock() >= token.expires_at:
            return "approval_expired"
        if token.tool_name != tool_name or token.digest != action_digest(tool_name, args):
            return "approval_for_different_action"
        return None

    def redeem(self, token):
        self._used.add(token.token_id)
