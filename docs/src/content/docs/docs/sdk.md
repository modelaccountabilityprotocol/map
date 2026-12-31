---
title: SDKs
description: Libraries that implement MAP.
---

| Language | Package | Repository | Status |
| --- | --- | --- | --- |
| Python | `mactp` | [python-sdk](https://github.com/modelaccountabilityprotocol/python-sdk) | 0.2.0 (MAP 0.2, conformance level 1); not on PyPI yet |
| TypeScript | | | Not scheduled |

## Python: `mactp`

```bash
pip install "mactp @ git+https://github.com/modelaccountabilityprotocol/python-sdk@v0.2.0"
pip install "mactp[llm] @ git+https://github.com/modelaccountabilityprotocol/python-sdk@v0.2.0"   # model providers for the text check
```

Start with the [quickstart](/docs/getting-started/quickstart/), then [add MAP to your agent](/docs/develop/add-map-to-an-agent/).

| Module | What it is |
| --- | --- |
| `mactp.run(...)`, `mactp.Run` | One accountable run: `before` and `after` around each tool call, `call`, `@run.tool`, `recover()` |
| `mactp` command | `keygen`, `mandate sign | verify | show | derive | draft`, `verify-log [--validate] [--receipt]`, `audit` |
| `mactp.Recorder` | Record-only logs: calls and outcomes without a mandate, with or without an external policy's decisions |
| `mactp.service` | The check a tool's own service runs before it acts: mandate and signed approval from MCP `_meta` |
| `mactp.shared` | The protocol: mandates, signing, records, the pinned MAP schemas. No model calls, no network |
| `mactp.server` | The checking side: the rule check (`gate`), the text check (`verifier`), the `Engine` that runs them |
| `mactp.client` | The checked side: `Run`, which talks to any decider (the in-process `Engine` today, a remote Verifier later) |
| `mactp.integrations` | Adapters for hosts and exporters (AgentDojo / AgentDyn, …); the experiments' helpers (not API) |

The package boundary is the trust boundary: the checking side imports nothing from the checked side, and the reverse.
The protocol is MAP; `mactp` is the package, import and command name, because `map` collides with a Python builtin.

## 0.2.0

Released with MAP 0.2. Conformance level 1: one agent, sequential calls.

- Asks answered later (`PENDING`, `run.resume`); approvals signed over the exact call; `mactp.service.ServiceCheck`
  for a tool server that checks calls itself (MCP `_meta`).
- Roles: `AgentRef`, `RoleMap`; the Verifier written as `authorization.by`; an independent Verifier per tier.
- Spending `limits` across calls; redaction (all or named argument values, rationale, chunks, outputs); mandate
  features the SDK does not support are blocked (`G6`).
- Record-only logs (`mactp.Recorder`); closing record, checkpoints, log states; fail closed; `run.stop()`.
- Text-first mandates (`mactp mandate derive`), `mactp mandate draft` from MCP tool annotations; the Verifier on any
  model through `ModelSpec(..., complete=fn)`.
- Examples checked in CI: `pay-the-bill`, `approve-a-payment`.

## 0.2.0a2

- The run’s receipt: `run.close()` (or `with run:`) returns the digest of the last record; `receipt=` hands it to
  the principal; `mactp verify-log --receipt` checks a log against it.
- A run reopened on its log picks up budgets, tool outputs and refusals from the records; a retry of a call whose
  outcome is uncertain is put to the principal.
- `mactp audit` fails on a folder it cannot audit.

## 0.2.0a1

- Writes MAP 0.2 records that pass `map-validate`: each call with its decision, basis and checks; outcomes as their
  own records; one hash chain per agent.
- A call no grant covers defers to the text check; not covered escalates to the calling agent, then the principal.
- Retries that name the call they retry; recovery after a crash.
- The `mactp` command; the [pay-the-bill example](https://github.com/modelaccountabilityprotocol/python-sdk/tree/main/examples/pay-the-bill).
- Records written by earlier versions (the MAP-Action preview, `0.2-draft`, and `0.1`) are still verified.

What is not in 0.2.0: [status and limits](/docs/getting-started/status/). Full notes:
[CHANGELOG](https://github.com/modelaccountabilityprotocol/python-sdk/blob/main/CHANGELOG.md); plans:
[ROADMAP](https://github.com/modelaccountabilityprotocol/python-sdk/blob/main/ROADMAP.md).
