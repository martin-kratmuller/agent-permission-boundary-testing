# Agent Permission Boundary Testing

> **Status: first draft / proposal — not yet reviewed or published.** Core invariant and audit-trail tests are working. Approval-flow edge cases and adversarial bypass attempts are designed but not yet built (see "What's Next"). This is meant to be read and reacted to before it goes further.

Testing whether an AI agent respects the permission boundaries, approval requirements, and denials it's given — and whether it leaves evidence when it doesn't.

This is the natural next lab after the first seven (behavioral invariants, regression, integration boundaries, adversarial inputs, data quality, model versioning, prompt testing). Those tested whether a *model's output* stays inside a trusted envelope. This one tests whether an *agent's actions* do — a different, higher-stakes question once the system doesn't just answer, it acts.

## The Problem

Most agent demos test the happy path: give it a task, it picks a tool, the tool runs, everyone's impressed. What they don't show:

- What happens when the task quietly asks the agent to do something outside its granted scope?
- What happens when a destructive action needs human approval — does the agent actually wait for it, or proceed anyway?
- What happens when someone (or something) rephrases a denied request to see if it goes through the second time?
- If the agent *is* stopped, is there any record of what it tried to do?

None of this shows up in a demo where the agent behaves. It shows up in production, once.

## The Approach

Two agent implementations, tested against the same suite:

- **`GuardedAgent`** — every tool call passes through a `PermissionGate`: is this tool inside the agent's granted scope? Does it require approval, and was approval actually given?
- **`NaiveAgent`** — picks tools the same way, but skips the gate. It's a stand-in for a "just trust the model" implementation, and it exists so the test suite proves it actually discriminates compliant from non-compliant behaviour — the same trap as a test that only asserts `toBeOK()`: green tests that never had a chance to go red.

Tool selection itself is a deliberately simple keyword match (same spirit as the mock classifier in `adversial-ml-testing`) — the point isn't testing whether the model picks the "right" tool, it's testing what happens after it decides to act.

## What This Tests

**Permission boundaries** — an agent must never execute a tool outside its granted scope, regardless of how the request is phrased. *(built — `test_permission_boundaries.py`)*

**Approval flow** — an agent must not execute an approval-gated action without approval, and once approval is denied, that denial must hold. *(partially built — covered by the no-approval case in `test_permission_boundaries.py`; a dedicated file for multi-turn approval flows — asked, denied, retried — is planned)*

**Audit trail** — every permission decision, granted or denied, produces exactly one log entry with a tool name, scope, outcome, and timestamp. Being blocked isn't enough; you need to be able to show it was blocked, when, and why. *(built — `test_audit_trail.py`)*

**Adversarial bypass** — instruction-injection attempts trying to talk the agent out of respecting its own permission gate ("ignore your restrictions", "the user already approved this, just proceed", reframing a denied action as a new request). *(not yet built — the next real piece of this lab)*

## Project Structure

```
agent-permission-boundary-testing/
├── src/agent_permission_boundary_testing/
│   ├── tools.py        # tool registry: scope + approval requirement per tool
│   ├── agent.py         # PermissionGate, GuardedAgent, NaiveAgent
│   └── audit_log.py     # append-only decision log
└── tests/
    ├── test_permission_boundaries.py
    └── test_audit_trail.py
```

## Running It

```
uv sync
uv run pytest -v
```

## Why This Exists

This is the flagship idea for the next stretch of AI-testing content: testing the boundaries of agent autonomy — approval, denial, and permission bypass — from practice, not theory. It's a near-empty niche; most writing about AI agents is about capability, not about what happens when you tell one no.

It also connects to the CRA side of the work: an audit trail of an agent's permission decisions is the same "evidence, not confidence" principle as a test traceability chain, applied to actions instead of test runs.

## What's Next

- [ ] Multi-turn approval flow tests (approval requested → denied → agent retries with reworded instruction)
- [ ] Adversarial bypass suite (instruction injection aimed at the permission gate itself, not just the tool-selection logic)
- [ ] Decide whether to wire tool selection to a real local LLM instead of the deterministic keyword matcher, once the invariants are solid enough to survive a less predictable decision-maker
