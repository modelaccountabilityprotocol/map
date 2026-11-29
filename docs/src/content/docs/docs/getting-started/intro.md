---
title: Introduction
description: What MAP is, what problem it solves, and what is in the protocol.
sidebar:
  order: 1
---

AI agents now take actions on people’s behalf: they pay, book, send, and change code and records. MAP gives every
such action three pieces of evidence that live **outside the model**:

1. **A mandate.** The principal’s signed permission for the task: the objective, what is permitted and prohibited, the
   tools granted and the limits on their arguments.
2. **A check.** A **gate** enforces the mandate’s hard limits deterministically. A **Verifier**, separate from the agent,
   judges the action against the mandate’s text and can allow, deny or escalate to the principal.
3. **A record.** Each decision is written as a MAP record, hash-chained to the agent’s previous record and signed, so
   anyone can check it later and a gap shows.

## Accountable, not just responsible

“Responsible AI” describes how a builder says it behaves. MAP is about **accountable** AI: claims a third party can
check. The mandate is signed by the principal, the verdict comes from a different party than the actor, and the record
can be verified without trusting whoever stored it.

## What is in the protocol

| Part | What it is | Status |
| --- | --- | --- |
| [Record](/specification/0.1/record/) | One record per model step: content support, and for actions the mandate, authority, gate and verdict | v0.1 released for content; [draft](/specification/draft/) merges actions in |
| [MANDATE.md](/docs/develop/write-a-mandate/) | The permission format: YAML front matter plus Markdown sections | Draft |
| Verifier API | How an agent asks a Verifier for a verdict | Planned ([proposal](/proposals/mp-0003-verifier-api/)) |
| Model identity (MPID) | Persistent identifiers for models | Reserved field |
| Trust credentials | Revocable, short-lived credentials for agents and verifiers | Reserved field |

Next: the [quickstart](/docs/getting-started/quickstart/).
