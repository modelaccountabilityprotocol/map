---
title: Add MAP to your agent
description: Two calls around every tool call in your own agent loop, and what each one writes.
sidebar:
  order: 2
---

MAP goes at the one point every action passes through: **where your agent calls a tool.** You start a run with the
principal’s request and mandate; then, for every tool call, you ask before it runs and report after.

## Start a run

```python
import mactp

run = mactp.run(
    request,                          # the principal's request, as they wrote it
    mandate="TASK.md",                # the mandate for this request (or a standing mandate on its own)
    standing="MANDATE.md",            # the standing mandate a task mandate narrows
    key="key.pem",                    # signs an unsigned mandate, verifies a signed one
    verifier="openai:gpt-4.1",        # the text check: a model from a different family than your agent
    ask=ask_principal,                # AskRequest -> AskAnswer; your UI, a chat message, a ticket
    escalate=ask_calling_agent,       # optional: the agent that delegated to this one, asked first
    log="runs/2026-12-13/map.jsonl",  # one log per run
    doer_model="anthropic:claude-sonnet-4-5",   # the agent's own model, named in every record
    receipt=send_to_principal,        # gets the run's receipt when the run closes
)
```

`mactp.run` refuses a mandate it cannot authenticate: with no key and no public key, every call would be blocked
anyway. Pass `pubkey=` instead of `key=` when the principal signed the mandate elsewhere.

## Close the run

```python
with run:                             # or call run.close() yourself
    ...                               # your agent loop
```

Closing the run issues its **receipt**: the digest of the log's last record, which commits to every record before
it. `receipt=` hands it on, so give it to the principal or a witness, not only to the code that writes the log. A
receipt that cannot be delivered is still returned by `close()`, with a warning. A closed run refuses further calls.
Check a log against it with `mactp verify-log map.jsonl --receipt receipt.json`.

## Around every tool call

```python
call = run.before(name, args, tool_call_id=provider_tool_call_id)
if call.allowed:
    try:
        result = TOOLS[name](**args)
    except TimeoutError:
        run.after(call, status="uncertain")   # you can't tell whether it took effect
        raise
    except Exception as e:
        run.after(call, error=e)              # failed: the tool confirmed nothing happened
        raise
    run.after(call, result)                   # succeeded
else:
    result = call.message                     # hand this back to the model instead of a tool result
```

- **`before`** decides the call and writes it to the log, before anything runs. `call.allowed` is true only when the
  decision is `allow`, or an `ask` or `escalate` was resolved as allow.
- **`after`** writes the outcome as its own record. A succeeded call’s output becomes part of the run’s context:
  if the mandate names that tool as a data source, later calls may take critical values from it.
- **`call.message`** tells the model what was refused and why. Most agents then continue with the rest of the task.
- Pass the provider’s tool-call id when there is one. It becomes the call’s `action_id`, which must be unique in the
  run; without one, MAP generates a ULID.

For plain functions there is a shorter form. Both raise `mactp.Blocked` for a call that may not run:

```python
result = run.call("send_money", send_money, {"recipient": iban, "amount": 98.5})

@run.tool
def read_file(path: str) -> str:
    ...
```

## Asking the principal

When a call needs approval, `ask` gets an `AskRequest`: the tool, its arguments, the request, why it is being asked,
and, per critical value, where it came from and what the mandate allows. It does not quote the data the value came
from, so injected text cannot address the principal through the prompt. Return an
`AskAnswer(approved, reason, by)`. With no `ask`, a call that needs approval does not run.

## Retries and crashes

```python
retry = run.before(name, args, retry_of=first_call, idempotency_key="pay-nov-electricity")
```

A retry names the call it retries; the first call’s outcome must be `failed` or `uncertain`. An uncertain call still
counts against the grant’s call budget, so a payment whose result you don’t know is not silently made twice. Its retry
is the same action, checked against the budget as it stood before the first attempt, and is put to the principal,
since the first attempt may have taken effect, unless the grant sets `idempotent_retry: true` and you pass an
`idempotency_key`.

If the process dies between `before` and `after`, open the same log in a new process and call `run.recover()`. Every
allowed call without an outcome gets one, `uncertain`, reported by `recovery`. The new run picks up what the first
one counted from the log: budgets, tool outputs and refused calls.

## Rules for adapters

If you are wrapping a framework rather than your own loop:

1. **Call `before` for every tool call**, read-only ones included. A tool the mandate does not classify counts as
   consequential.
2. **Never change the arguments between `before` and the tool.** A call with different arguments is a new call.
3. **Write an outcome for every allowed call**, including `not_run` (`run.skip(call)`) when you decide not to run it.
4. **Keep the checker apart from the agent.** The Verifier must not share state with the agent it checks, and should
   use a model from a different family.

Planned adapters: LangGraph, Claude Agent SDK and Claude Code hooks, OpenAI Agents SDK, Google ADK, and a local MCP
proxy. See [status and limits](/docs/getting-started/status/).
