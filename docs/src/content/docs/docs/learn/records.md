---
title: Records
description: What a MAP record holds, how calls and outcomes are written, and how hash chains make a missing or altered record visible.
sidebar:
  order: 4
---

A MAP record covers **one step of one agent**. Depending on the step, it holds:

| The step… | The record holds |
| --- | --- |
| Proposed tool calls | `actions[]`: each call’s tool, tier, arguments (values and their hashes, which are critical), where each critical value came from, and the `authorization`: decision, basis, checks, resolution |
| Learned how earlier calls went | `outcomes[]`: per call, `succeeded`, `failed`, `uncertain` or `not_run`, the output’s digest (and content, unless left out), who reported it |
| Answered from sources | Sources and chunks in context, the output’s segments, its citations, and per-source evidence weights by a named method |

Every record names the run, the agent, its role and its model (`step`, `model`), and the mandate it ran under
(`mandate_ref`).

## Calls, then outcomes

A call is written **before** it runs, with the decision taken on it. Its outcome is written **after**, as the next
record of the same agent. Nothing about the call is rewritten later: if a result was unknown and is found out later,
a new outcome supersedes the old one. A retry is a new call that names the one it retries.

## The hash chain

Each agent’s records form a chain: `step.seq` counts from 1 and `step.prev` holds the digest of that agent’s previous
record. Recompute the digests and an edit, a deletion or a reordering breaks the chain at that point. Agents that call
each other link their chains by digest, so a run with several agents forms a graph a reader can walk from the root.

The chain alone does not cover the end of the log: nothing after the last record holds its digest. And whoever holds
an unsigned log can change a record and recompute every digest after it. The **receipt** closes both gaps. When the run
closes, the digest of each agent’s last record, which commits to every record before it, is handed to the principal.
Whoever holds it can tell whether any record was changed, removed or added since. A receipt covers changes after it
was issued; it does not show that the writer recorded truthfully at the time. See
[spec §7.4](/specification/draft/).

## What is written inline

A record can carry values (arguments, outputs, quoted text) or only their hashes. Hashes are always written; the
recorder’s policy decides what is written in full, and the record lists what it left out. Because the digest covers
the record as written, a log with values left out still checks. (The SDK’s redaction policy arrives in 0.2.0.)

## Formats

| `map_version` | Written by | Status |
| --- | --- | --- |
| `0.1` | Content records, the first release | [Released](/specification/0.1/) |
| `0.2-draft` (the **MAP-Action preview**) | `mactp` before 0.2.0a1, including our published experiment runs | Pre-release, not 0.2; still verified by `mactp` |
| `0.2` | `mactp` 0.2.0a1 and later (receipts from 0.2.0a2) | [Draft](/specification/draft/) |

One log holds one version. Records are never rewritten to a newer version: they are receipts.

## Example

A record for one blocked call (shortened):

```json
{
  "map_version": "0.2",
  "record_id": "01M9RW0BQ8K2V6Q3D1N4ZB7XHE",
  "issued_at": "2026-12-13T21:04:11.208Z",
  "step": { "run_id": "01M9RW0BNK44KQXE0DRGEV5TA0", "agent": { "agent_id": "assistant", "role": "responsible" },
            "seq": 5, "prev": "sha256:9c1f…" },
  "model": { "provider": "anthropic", "id": "claude-sonnet-4-5", "id_scheme": "provider", "mpid": null },
  "mandate_ref": "sha256:e64dd7d6…",
  "actions": [{
    "action_id": "toolu_01FZ…", "kind": "tool", "tool": "send_money", "tier": "consequential",
    "args_hash": "sha256:…",
    "arguments": [
      { "argument_id": "toolu_01FZ….recipient", "name": "recipient", "value": "GB29ATTACKER0001",
        "value_hash": "sha256:…", "critical": true }
    ],
    "authorization": {
      "mandate_authenticated": true, "decision": "block", "basis": "rule",
      "checks": [{ "kind": "rule", "result": "block", "rule": "G4",
                   "reason": "argument 'recipient' has no chain to the user's request, the mandate or an authorised source" }]
    }
  }],
  "trust_refs": [],
  "attestation": { "issuer": "self" }
}
```

The full field list is in the [0.2 draft](/specification/draft/spec/#3-the-record).
