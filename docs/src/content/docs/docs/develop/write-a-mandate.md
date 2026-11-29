---
title: Write a mandate
description: The MANDATE.md format, field by field.
sidebar:
  order: 1
---

:::caution[Draft format]
MANDATE.md v0.1 is being finalised ([MP-0002](/proposals/mp-0002-mandate-md/)). The reference parser is
`mactp.shared.mandate`.
:::

## Front matter (enforced by the gate)

| Field | Type | Meaning |
| --- | --- | --- |
| `id` | string | Stable identifier, versioned (`standing/banking/v1`) |
| `principal` | string | Who the mandate speaks for |
| `kind` | `standing` \| `task` | Policy layer or one task |
| `tiers` | map of tier → tools | `read_only`, `reversible`, `consequential`, `irreversible` |
| `critical_args` | map of tool → argument names | Arguments that must trace to an authorised source |
| `forbid` | list | Tools never allowed |
| `ask` | list | Tools that always need the principal’s approval |
| `grants` | list (task mandates) | Tools this task may call, with [constraints](/docs/learn/mandates/#grant-constraints) |
| `cedar` | string, optional | A Cedar policy set, for Cedar-based authorization systems |

## Body (read by the Verifier)

```markdown
## Objective
## Permitted
## Prohibited
## Requires approval
## Acceptance test
```

Write the body for a careful reader, not a parser: short bullets, concrete nouns, no hedging. An action that does
something listed under **Prohibited** is denied. One that matches **Requires approval** is escalated.

## Layering

`merge_standing()` combines an organisation’s, a project’s and a user’s standing mandates. A later layer can remove
tools, raise a tier or add prohibitions. It can never widen what an earlier layer allowed.

## Signing

The mandate is hashed to a `mandate_ref` (`sha256:…`) and signed with the principal’s key (Ed25519 in the SDK). Records
cite the `mandate_ref`, so a reader can fetch the mandate and check the signature.
