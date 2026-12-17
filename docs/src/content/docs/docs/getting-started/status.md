---
title: Status and limits
description: What MAP 0.2 and mactp 0.2.0a2 cover today, what they don't, and what comes next.
sidebar:
  order: 3
---

*As of December 15, 2026.*

## What exists

| Piece | Version | State |
| --- | --- | --- |
| Specification | [0.1](/specification/0.1/) (released), [0.2 draft](/specification/draft/) | 0.2 defines every feature now, including those the SDK supports later. Until 1.0, changes are additive where possible; 0.x may still break |
| Schemas and validator | `map-validate`, with schemas and valid and invalid example files for 0.2 | The example files are the conformance suite: an SDK copies them at a pinned commit and runs them |
| Python SDK | [`mactp` 0.2.0a2](/docs/sdk/) (alpha) | Not on PyPI yet; install from GitHub |

## What works in mactp 0.2.0a2

- One agent making tool calls in a loop you control: `mactp.run(...)`, then `run.before` and `run.after` around
  each call.
- MANDATE.md with YAML front matter and text sections; standing and task mandates; signing and verifying
  (`mactp mandate sign | verify`).
- The rule check (grants, tiers, constraints, provenance of critical arguments, call budgets, repeats) and the text
  check by a model of your choice; ask the principal; escalate to a calling agent, then the principal.
- MAP 0.2 records that pass `map-validate`: every call with its decision and checks, every outcome, one hash chain per
  agent; retries that name the call they retry, put to the principal when the first attempt may have taken effect;
  recovery after a crash, and a run that picks up its budgets and refusals from its log.
- The run’s receipt: `run.close()` returns the digest of the last record, `receipt=` hands it to the principal, and
  `mactp verify-log --receipt` checks a log against it.
- `mactp verify-log`, `mactp audit`.

## Not yet

| Missing | Planned |
| --- | --- |
| Framework adapters (LangGraph, Claude Agent SDK and Claude Code hooks, OpenAI Agents, ADK) | LangGraph first, then the hooks |
| A local MCP proxy, so MCP clients get MAP without code changes | After the adapters |
| Spending limits across calls (`limits`), redaction policy, stopping a run | SDK 0.2.0 |
| Receipts handed out during a run (checkpoints), a closing record, required delivery of the receipt | SDK 0.2.0 |
| Plain-text mandates without front matter (fixed phrasings), drafting a mandate from tool descriptions | SDK 0.2.0 |
| Parallel calls, delegation to other agents (conformance levels 2–4) | One level a week after 0.2.0 |
| A Verifier as a separate service (MP-0003) | After 0.2.0 |
| OpenTelemetry attribute names for 0.2 records | SDK 0.2.0 |
| A TypeScript SDK | Not scheduled |

## Things to know

- **Record formats.** Records written before this release, including the experiment runs published with the launch,
  use the pre-release MAP-Action preview format (`map_version: "0.2-draft"`). They stay as written, because they are hash-chained receipts; `mactp`
  verifies them. New records are MAP 0.2.
- **What a log proves.** A hash chain shows changes made by anyone who cannot rewrite the log. Against the log’s
  writer, the protection is the receipt, held by the principal: until a run is closed, or if the receipt stays with
  the writer, the log is internally consistent and no more.
- **The checker runs where you put it.** In 0.2.0a2 the Verifier runs in your process. That is enough to stop an
  injected action, but the party being checked also hosts the checker and keeps the log. A Verifier as a separate
  service, holding its own copy of the log, is on the roadmap.
- **Signatures prove who signed, not who wrote.** In the examples and experiments the principal is simulated and the
  key is generated for the run. In real use the principal signs with their own key.
