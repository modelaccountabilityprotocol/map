---
title: Status and limits
description: What MAP 0.2 and mactp 0.2.0 cover today, what they don't, and what comes next.
sidebar:
  order: 3
---

*As of the MAP 0.2 and `mactp` 0.2.0 release.*

## What exists

| Piece | Version | State |
| --- | --- | --- |
| Specification | [0.2](/specification/0.2/) (latest), [0.1](/specification/0.1/) | 0.2 defines every feature now, including those the SDK supports later (delegation, parallel calls). 0.x may still break between versions |
| Schemas and validator | `map-validate` 0.2.0, with schemas and valid and invalid example files for 0.2 | The example files are the conformance suite: an SDK copies them at a pinned commit and runs them |
| Python SDK | [`mactp` 0.2.0](/docs/sdk/) | Conformance level 1. Not on PyPI yet; install from GitHub |

## What works in mactp 0.2.0

- One agent making tool calls in a loop you control: `mactp.run(...)`, then `run.before` and `run.after` around
  each call. Or record-only: `mactp.Recorder` writes calls and outcomes without a mandate.
- MANDATE.md with YAML front matter and text sections, or in text alone (fixed phrasings, `mactp mandate derive`);
  standing and task mandates; signing and verifying; `mactp mandate draft` from an MCP server's tool list.
- The rule check (grants, tiers, constraints, provenance of critical arguments, call budgets, spending limits across
  calls, repeats) and the text check by a model of your choice (any model, through your own `complete` function); ask
  the principal; escalate to a calling agent, then the principal.
- Asks answered later: the call waits (`PENDING`) and `run.resume` decides it when the answer comes. Approvals can be
  signed over the exact call, and a tool's own service can check the mandate and the approval itself
  (`mactp.service`, carried in MCP `_meta`).
- Roles: which agent is Accountable and which Verifier checks it (`RoleMap`), written in every decision; an
  independent Verifier where the mandate asks for one.
- MAP 0.2 records that pass `map-validate`: every call with its decision and checks, every outcome, one hash chain per
  agent; retries; recovery after a crash; a closing record, the receipt and checkpoints during a run; redaction of
  argument values, rationales and outputs; mandate features the SDK does not support are blocked (`G6`), never ignored.
- `mactp verify-log` (with `--receipt`), `mactp audit`; OpenTelemetry `act_ai.authorization.*`.

## Not yet

| Missing | Planned |
| --- | --- |
| Framework adapters (Microsoft Agent Framework, LangGraph, then OpenAI Agents, ADK, CrewAI) and Claude Code hooks | Agent Framework and LangGraph first |
| A local MCP proxy, so MCP clients get MAP without code changes | After the adapters |
| Parallel calls, delegation and handoff to other agents (conformance levels 2–4); answers that hold for the rest of a run | One level at a time after 0.2.0 |
| A Verifier as a separate service (MP-0003), and decisions it signs | After the adapters |
| Records signed one by one in-process; a URL target for checkpoints | Later |
| A model that derives a mandate's rules from free text (only the fixed phrasings today) | Later |
| A TypeScript SDK | Not scheduled |

## Things to know

- **Record formats.** Records written before the 0.2.0 alphas, including the experiment runs published with the
  launch, use the pre-release MAP-Action preview format (`map_version: "0.2-draft"`). They stay as written, because
  they are hash-chained receipts; `mactp` verifies them. New records are MAP 0.2.
- **What a log proves.** A hash chain shows changes made by anyone who cannot rewrite the log. Against the log’s
  writer, the protection is the receipt, held by the principal: until a run is closed, or if the receipt stays with
  the writer, the log is internally consistent and no more.
- **The checker runs where you put it.** In 0.2.0 the Verifier runs in your process; a tool's service can check each
  call again with `ServiceCheck`. A Verifier as a separate service, holding its own copy of the log, is on the roadmap.
- **Signatures prove who signed, not who wrote.** In the examples and experiments the principal is simulated and the
  key is generated for the run. In real use the principal signs with their own key.
