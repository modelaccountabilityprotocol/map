---
title: Architecture
description: The roles in MAP and where each check happens.
sidebar:
  order: 1
---

MAP separates **who wants something done**, **who does it** and **who checks it**. Each role can be a person, a
program or a model, but no single model holds more than one of them.

| Role | Does | Typical implementation |
| --- | --- | --- |
| **Principal (P)** | Wants the work done; signs the mandate; answers escalations | A user, a team, an organisation’s policy |
| **Accountable (A)** | Represents the principal; turns a request into a task mandate before any untrusted data is read | A planner or orchestrator |
| **Responsible (R)** | Does the work; proposes tool calls | The agent |
| **Verifier (V)** | Judges each consequential proposal against the mandate: allow, deny or escalate | A separate model, from another model family at higher risk tiers |
| **Gate** | Enforces the mandate’s hard limits deterministically, before the Verifier | Code in the framework, an MCP gateway or an AI gateway |

## One action, end to end

1. The **principal** makes a request; their **standing mandate** applies.
2. The **Accountable** role compiles a **task mandate** from the request and the principal signs it.
3. The **Responsible** agent works and proposes a tool call.
4. The **gate** checks grants, tiers, critical arguments and budgets. Outside the limits, it blocks.
5. Within the limits, the **Verifier** judges the call against the mandate text: allow, deny or escalate.
6. On escalate, the principal is asked.
7. The decision is written as a **MAP record** with the `mandate_ref`, the verdict and the previous record’s hash.
8. The tool runs, or the agent gets a block message.

## Why the checks live outside the agent

An agent reads untrusted text: web pages, emails, tool results. Any of it can carry instructions. If the agent decides
whether its own action is allowed, injected text can talk it into anything. MAP keeps authority out of what the agent
reads: **observation is not authority.** A critical argument, such as a payment recipient, must trace to the request,
the mandate, or a source the mandate names.

See [Mandates](/docs/learn/mandates/) and [Records](/docs/learn/records/).
