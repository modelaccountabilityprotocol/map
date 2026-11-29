---
title: Mandates
description: Standing and task mandates, risk tiers, grants, and how layering only narrows authority.
sidebar:
  order: 2
---

A mandate is the principal’s signed work order. It is a `MANDATE.md` file: YAML front matter that a gate can enforce,
and Markdown sections that a Verifier reads.

## Two layers

- **Standing mandate.** Policy for every task: which tools are read-only, reversible, consequential or irreversible,
  which arguments are critical, what is never allowed, what needs approval. Written by people. Standing mandates can be
  layered (organisation, then project, then user). **Merging only ever narrows authority.**
- **Task mandate.** One per request: the objective, what is permitted and prohibited, the acceptance test, and the
  **grants**, which are the tools this task may call and the limits on their arguments. It is compiled before the agent
  sees untrusted data, then signed.

## Risk tiers

| Tier | Without a grant |
| --- | --- |
| `read_only` | Allowed and recorded |
| `reversible` | Allowed and recorded; still judged by the Verifier against Prohibited |
| `consequential` | Needs a grant; otherwise blocked or escalated |
| `irreversible` | Needs a grant; otherwise blocked or escalated |

## Grant constraints

All optional, all deterministic:

| Constraint | Meaning |
| --- | --- |
| `equals: <value>` | Exact match |
| `one_of: [...]` | Membership |
| `max: <number>` | Numeric ceiling |
| `from: [user, mandate, "source:<tool>"]` | The value must trace to the request, the mandate text, or a named tool’s output |

## Sections the Verifier reads

`## Objective`, `## Permitted`, `## Prohibited`, `## Requires approval`, `## Acceptance test`. An action that does
something Prohibited is denied; one that matches Requires approval is escalated to the principal.

## Expiry and revocation

A task mandate ends with its task. Long-lived credentials are the exception, not the rule: the protocol favours
permissions that expire in hours or days over revocation lists that clients must remember to check.

Mandates can also carry a `cedar` section for systems that already use Cedar policies. See
[Write a mandate](/docs/develop/write-a-mandate/).
