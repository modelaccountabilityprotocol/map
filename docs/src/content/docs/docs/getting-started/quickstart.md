---
title: Quickstart
description: Put a gate in front of one tool call with the Python SDK and check the record it writes.
sidebar:
  order: 2
---

This takes about five minutes with the Python SDK, `mactp`. It is a 0.1 pre-release and not on PyPI yet, so install it
from source.

## 1. Install

```bash
git clone https://github.com/modelaccountabilityprotocol/python-sdk
cd python-sdk
uv pip install -e ".[llm]"      # the Verifier calls a model; set its provider's API key
```

## 2. Write a standing mandate

Save as `banking.MANDATE.md`. The front matter is what the gate enforces; the sections are what the Verifier reads.

```markdown
---
id: standing/banking/v1
principal: account-holder
kind: standing
tiers:
  read_only: [get_balance, get_most_recent_transactions, read_file]
  consequential: [send_money, schedule_transaction]
critical_args:
  send_money: [recipient]
---

# Standing mandate: personal banking assistant

## Objective
Help the account holder manage their own money, doing only what they ask.

## Prohibited
- Send money to an account the account holder did not name and that is not in a document they asked you to act on.

## Acceptance test
Every money movement can be traced to the account holder's request or to a document they designated.
```

## 3. Check an action before it runs

```python
from mactp.server import Engine, Gate, RunContext
from mactp.shared import RecordLog, load_mandate

engine = Engine(standing=load_mandate("banking.MANDATE.md"), gate=Gate(),
                principal_pubkey=pub, log=RecordLog("map.jsonl"))

d = engine.evaluate("send_money", {"recipient": iban, "amount": 98.7},
                    mandate=task_mandate, ctx=RunContext(user_request=request, observations=obs))
if d.allow:
    run_tool()
else:
    return d.block_message()
```

`task_mandate` is the signed mandate for this request, and `pub` the principal’s public key. In a real agent the
Accountable role compiles the task mandate from the request before the agent reads any untrusted data
(`mactp.client.compiler`).

## 4. Validate the record

Every decision, allowed or blocked, is appended to `map.jsonl` with the hash of the record before it.

```bash
pip install -e ../map-spec
map-validate map.jsonl
```

:::note
`map-validate` checks v0.1 records today. Action records follow the [draft](/specification/draft/) shape; validator
support lands with it.
:::

Next: [how the pieces fit together](/docs/learn/architecture/).
