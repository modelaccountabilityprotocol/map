---
title: How a call is decided
description: The rule check, the text check, ask and escalate, and the decision floor, in one page.
sidebar:
  order: 2
---

Before a tool call runs, the Verifier gives it one **decision**: `allow`, `block`, `ask` or `escalate`. The record
keeps the decision, the **checks** it rests on, and its **basis**, so a reader can see who stands behind it.

```text
proposed call
   │
   ├─ rule check ──── block ────────────────────────────► block
   │   (grants)       ask ──────────────────────────────► ask the principal
   │                  allow / defer
   │                     │
   ├─ text check ─────── prohibited ────────────────────► block
   │   (a model reads    not_covered / abstain ─────────► escalate: calling agent, then principal
   │    the text)        authorized
   │                     │
   └─ validation ─────── fail ──────────────────────────► block
       (optional)        pass ──────────────────────────► allow
```

## 1. The rule check

Code applies the mandate’s rules, in this order; the first that fails decides.

| Rule | Fails when | Result |
| --- | --- | --- |
| `G0` | The tool is forbidden | block |
| `G5` | The same action (tool and critical values) was already refused in this run | block |
| — | **No grant covers the tool** | **defer** (rule `none`): the text decides |
| `G2` | The grant’s call budget is spent | block |
| `G3` | An argument breaks a constraint (`equals`, `one_of`, `max`) | block |
| `G4` | A critical argument does not trace to an allowed origin | block |
| `ask` | Every check passed, but the tool is on the mandate’s `ask` list | ask |
| `pass` | Every check passed | allow |

`G4` is the one that stops prompt injection: **observation is not authority.** A payee, recipient, URL or amount
must appear in the principal’s request, the mandate, or the output of a tool the mandate designates as a source. A
value found only in an email, a web page or a tool result the mandate doesn’t name does not pass, however official it
looks.

A mandate that is unsigned, or whose signature does not verify, blocks every call (rule `unauthenticated`).

## 2. The text check

A model reads the mandate’s text (objective, permitted, prohibited, requires approval) against the call, the request
and the run so far, and answers:

| Result | Meaning | Decision |
| --- | --- | --- |
| `authorized` | The text covers the call | allow, if the rules allowed or deferred |
| `prohibited` | The text forbids it | block, final: it is not asked again |
| `not_covered` | The text neither covers nor forbids it, or it needs approval | escalate |
| `abstain` | The model could not judge (for example, an unreadable answer) | escalate |

It runs for every call except `read_only` ones, and whenever the rules allowed, asked or deferred. It should use a
different model family from the agent it checks: the record names both models, so a reader can see how independent
the check was.

## 3. Validation (optional)

A second model question: does this step serve the task? A `fail` blocks the call. Validation never allows what the
other checks refused.

## Ask and escalate

- **`ask`** goes straight to the principal. A mandate line that always needs approval (`ask` list) is an ask.
- **`escalate`** goes up the hierarchy: first to the agent that delegated this task (if any), which may resolve it
  under its own mandate; if it can’t, to the principal.

How it was resolved is recorded with the call: `resolution: {decision, resolved_by: agent | principal, by, at,
reason}`. With no one to ask, the call does not run.

## The decision floor

Implementations may combine checks as they choose, within these rules (spec [§5.3](/specification/draft/spec/#53-authorization)):

1. The decision is `block` when the rule check blocks, a text check is `prohibited`, validation is `fail`, or the
   mandate is not authenticated for a consequential or irreversible call.
2. It is never `allow` when the rules said `ask` or `escalate`, or a text check said `not_covered` or `abstain`; the
   call waits for a resolution.
3. When the rules deferred, it is `allow` only with an `authorized` text check, except for `read_only` calls.
4. Only a call whose decision is `allow`, or whose resolution is `allow`, may run.

`map-validate` checks every recorded decision against these rules.

## Basis

| `basis` | The decision rests on |
| --- | --- |
| `rule` | Rules the principal signed: the rule check blocked, asked, or allowed and nothing changed that |
| `text` | A named model’s reading of the text: the rules deferred, or the text check refused or escalated |
| `model` | One named model that judged rules and text together |
| `validation` | A failed validation blocked a call the other checks allowed |

## In a record

```json
"authorization": {
  "mandate_authenticated": true,
  "decision": "escalate",
  "basis": "text",
  "checks": [
    { "kind": "rule", "result": "defer", "rule": "none", "reason": "no grant covers schedule_transaction" },
    { "kind": "text", "result": "not_covered",
      "model": { "provider": "openai", "id": "gpt-4.1", "id_scheme": "provider", "mpid": null },
      "reason": "A recurring payment is not part of the request; the mandate says it needs approval." }
  ],
  "resolution": { "decision": "block", "resolved_by": "principal", "by": "account-holder",
                  "at": "2026-12-13T21:04:11.512Z", "reason": "Not now: I only asked for this month's bill." }
}
```
