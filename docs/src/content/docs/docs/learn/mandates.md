---
title: Mandates
description: What a mandate is, its rules and its text, standing and task mandates, and why layering only narrows.
sidebar:
  order: 3
---

A mandate is the principal’s signed statement of what an agent may do. It is a `MANDATE.md` file, and it states
authority in two forms:

- **Rules**, in YAML front matter: each tool’s tier, the tools a task may call (grants), limits on their arguments,
  where critical values may come from. Checked by code.
- **Text**, in Markdown sections: objective, permitted, prohibited, requires approval, acceptance test. Read by a
  model.

The Verifier enforces both. Rules give a hard, predictable floor; text covers what rules can’t anticipate.

## Standing and task mandates

- **Standing mandate.** Policy for every task: tool tiers, critical arguments, forbidden tools, what always needs
  approval, and what is never allowed. Written by people. Standing mandates can be layered (organization, then
  project, then user); **merging only ever narrows authority.**
- **Task mandate.** One per request: the objective, the acceptance test, and the **grants** for this task. It is
  written or compiled before the agent sees untrusted data, so nothing the agent reads later can widen it, and then
  signed.

## Tiers

A tier says what it takes to undo an action. It decides what a call needs when no grant covers it.

| Tier | Undo | With no grant |
| --- | --- | --- |
| `read_only` | Nothing to undo | Runs (the rules defer; no text check needed) |
| `reversible` | The principal alone, in their own space | Decided by the text check |
| `consequential` | Needs another party (payee, recipient, website) | Decided by the text check; not covered → escalate |
| `irreversible` | Cannot be undone | Decided by the text check; not covered → escalate |

A tool the mandate does not classify is treated as `consequential`.

## Grants

A grant names a tool the task may call, how many times, and constraints on its arguments: `equals`, `one_of`, `max`,
and `from` (the origins a value may come from: the request, the mandate, or named tools’ output). See
[Write and sign a mandate](/docs/develop/write-a-mandate/#grants-and-constraints).

## What can vouch for a value

Only the request, the mandate’s objective, acceptance test and explicit `equals` / `one_of` values, and the output of
tools the mandate designates. Lines under Prohibited never count: “do not pay X” must not authorize paying X.

## Signatures

A mandate is signed over its canonical bytes (JCS), and every record cites it by hash (`mandate_ref`). A reader can
fetch the mandate, check its hash and verify the signature with the principal’s key. Levels: 0 unsigned, 1 a key the
principal already holds, 2 an identity certificate, 3 an organization key. A signature proves who signed, not that the
mandate is good: that is the Verifier’s job, and the principal’s.

## Delegation

When an agent hands work to another agent, the child gets its own mandate, which may only narrow the parent’s. The 0.2
draft defines child mandates and how escalations climb the chain ([§10](/specification/draft/spec/#10-authority-chain));
the SDK supports them in a later release.
