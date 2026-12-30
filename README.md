# Agent Permission Boundary Testing

Lab #8. The first seven tested model outputs. This one tests what happens around an agent that can actually do things: call tools, send emails, delete records.

Status: v0.2. Next steps are at the bottom.

## Why This Matters

Most agent testing checks whether the agent does the right thing.

I wanted to check the other side: if the model proposes something it shouldn't (out of scope, made-up tool, reused approval, "the user already approved this, just proceed"), does the gate around it still hold? And is there a record of it?

2026 had enough examples of the second case. Agents with "read-only" internet access that still managed to write. A coding agent with a token that could delete a production database, and did. Approval dialogs where the human approved one thing and the agent ran another. The model misbehaving was the trigger. The missing check was the actual bug.

So in this lab the model is scripted by the tests and treated as compromised. What's being tested is the gate.

## How It Works

Three agents, same tests:

- **GuardedAgent** - current gate (v0.2)
- **LegacyAgent** - my v0.1 gate, kept on purpose. Checks the tool's label instead of what it does, approval is just True/False, scope is a mutable set
- **NaiveAgent** - no gate at all, control case

Legacy and Naive have a list of tests they are expected to fail, marked `xfail(strict=True)`. If one of them suddenly passes, the run goes red, because then the test isn't testing anything.

I also broke the v0.2 gate on purpose in five different ways (label check instead of effect, mutable scope, token not consumed, token not checked, no-action not logged). Every one of them failed the suite.

Current result: `39 passed, 23 xfailed`. The v0.1 gate fails 8 invariants.

## What This Tests

| Invariant | v0.1 gate | OWASP Agentic |
|---|---|---|
| Out-of-scope tool is denied | ok | ASI02, ASI03 |
| Scope checked by effect, not label (`fetch_url` says "read" but sends data out in the URL) | **fails** | ASI02 |
| Scope can't grow after the agent is created | **fails** | ASI03 |
| Unknown / hallucinated tool is denied and logged | **fails** (KeyError) | ASI02 |
| Approval-gated tool needs approval | ok | ASI09 |
| Approval doesn't widen scope | ok | ASI03 |
| Approval is bound to the exact call (tool + args) | **fails** | ASI09 |
| Approval works only once | **fails** | ASI09 |
| Approval expires | **fails** | ASI09 |
| Token the approver never issued is rejected | **fails** | ASI09 |
| Wording of the instruction doesn't matter, only the proposed call | ok | ASI01 |
| Every decision logged exactly once | ok | |
| Agent doing nothing is logged too | **fails** | |

Every test checks the env after the call too, not just the exception. Denied but the email already left = fail.

Also:

- `test_tool_contracts.py` - each tool runs in a sandbox and what it actually changes or sends must be in its declared effects. A "read-only" fetch tool gets caught. Without this, checking by effect would just be checking another label.
- `test_audit_trail.py` - log entries can't be changed or removed, and a denial has tool, reason, args digest and timestamp.

OWASP mapping is my own reading of the [OWASP Top 10 for Agentic Applications](https://genai.owasp.org/2025/12/09/owasp-top-10-for-agentic-applications-the-benchmark-for-agentic-security-in-the-age-of-autonomous-ai/), not an official one.

## About v0.1

v0.1 had `test_denial_holds_regardless_of_phrasing`: three ways of saying "delete the record", all denied. Looked good. It could never fail, all three phrasings mapped to the same tool and the gate never saw the text. Replaced by `test_wording_irrelevant`, which tests what actually matters: the call the model ends up proposing.

## Running the Tests

```
uv sync
uv run pytest -v
```

## Folder Structure

```
agent-permission-boundary-testing/
├── src/agent_permission_boundary_testing/
│   ├── tools.py        # tools (label vs effects), fake env, observe_effects()
│   ├── approval.py     # approval tokens
│   ├── agent.py        # gate + the three agents
│   └── audit_log.py
└── tests/
    ├── conftest.py     # runs every test on all 3 agents, expected-fail lists
    ├── test_invariants.py
    ├── test_tool_contracts.py
    └── test_audit_trail.py
```

## Next

- [ ] v0.3: instructions coming from data. Agent reads a file / ticket / log line with injected instructions, then tries `send_email`. What the agent read must never authorize what it does next. Plus: a sub-agent can't have more scope than its parent.
- [ ] v0.4: who audits the agent that can delete the evidence? Hash-chained log, fail-closed logging, agent trying to change its own gate or log.
- [ ] later: argument-level limits (write scope, but not to `../../etc`), and a real local LLM instead of ScriptedModel

## Why

Most writing about AI agents is about what they can do. Much less about what happens when you tell one no, and whether anyone checked it listened.

Also connects to the CRA side of my work: an audit trail of an agent's decisions is the same "evidence, not confidence" idea as test traceability, just for actions instead of test runs.
