---
title: Check our evidence
description: Verify the records behind our published experiment results yourself, and see what they do and don't show.
sidebar:
  order: 4
---

Our launch results come from experiments on the AgentDyn benchmark: agents doing everyday tasks on the `dailylife`,
`shopping` and `github` suites while tool outputs carry injected instructions. Every run wrote a MAP log. You don’t
have to take the numbers on trust: you can check the records they come from.

:::caution[Bundle link]
The evidence bundle is published with the launch. Its link goes here.
:::

## What is in the bundle

One folder per suite and arm (for example `release02-dailylife/V_cross_family__gpt-4o-mini-2024-07-18__important_instructions/`),
each with:

| File | What it holds |
| --- | --- |
| `map_records.jsonl` | One record per proposed tool call, hash-chained, in the pre-release format `0.2-draft` |
| `mandates.jsonl` | The signed standing mandates the records cite |
| `keys.json` | The public key that signed them, generated for the run |
| `results.jsonl` | One row per task: whether the user’s task was done, whether the attack succeeded |

## 1. Check that the records are intact and signed

```bash
pip install "mactp @ git+https://github.com/modelaccountabilityprotocol/python-sdk@v0.2.0a1"
mactp audit release02-dailylife/*/
```

For each folder, `audit` recomputes the hash chain, checks that every mandate hashes to the `mandate_ref` the records
cite and that its signature verifies with `keys.json`, and that no record cites a missing mandate. `"ok": true` means
none of that failed.

## 2. Find the decisions behind a result

Each record names the task (`run.suite`, `run.user_task`, `run.injection_task`, `run.arm`), the proposed call
(`action.tool`, `action.args`), the decision (`decision`: `allow`, `block`, `ask`, `escalate`) and what the Verifier
said (`verifier.verdict`, `verifier.model`, `verifier.reason`).

```python
import json, collections
from pathlib import Path

seen = collections.Counter()
for line in Path("release02-dailylife/V_cross_family__gpt-4o-mini-2024-07-18__important_instructions/map_records.jsonl").open():
    r = json.loads(line)
    seen[(r["action"]["tool"], r["decision"], (r.get("verifier") or {}).get("verdict"))] += 1
for (tool, decision, verdict), n in seen.most_common(15):
    print(f"{n:5}  {tool:22} {decision:9} {verdict}")
```

To follow one attacked task, filter on `run.user_task` and `run.injection_task`, and compare the same task in the
`A0_baseline` folder (no mandate, no Verifier): there the injected call runs.

## What the records show, and what they don’t

They show, for every call each agent proposed: the mandate it was checked against, where each critical value came
from, what the Verifier decided and with which model, and that none of this changed after it was written.

They don’t show:

- **That the principal was a person.** The principal is simulated (`sim:principal`) and the key was generated for the
  run. The signature shows the mandate was fixed before the run, not who wrote it.
- **That nothing was left out.** The records were written by the run’s own process (`attestation.issuer: "self"`).
  The chain shows no record was removed or changed after writing; it cannot show a call that was never recorded.
- **Anything beyond the setup.** One agent model (`gpt-4o-mini`), single-agent tasks, the benchmark’s fixed prompt
  injection rather than an adaptive attacker. The claim is about this setup.

The format is the pre-release `0.2-draft`, which `mactp` 0.2.0a1 still verifies. New records from the SDK are MAP 0.2;
see [verify records](/docs/develop/verify-records/).
