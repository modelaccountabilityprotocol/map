---
title: Architecture
description: The roles in MAP, where the Verifier sits, and one call from request to record.
sidebar:
  order: 1
---

MAP separates **who wants something done**, **who does it** and **who checks it**. Each role can be a person, a
program or a model; the record says which.

| Role | Does | Typical implementation |
| --- | --- | --- |
| **Principal** | Wants the work done; signs the mandate; answers asks | A user, a team, an organization’s policy |
| **Accountable** | Owns the result for the principal; turns a request into a task mandate before any untrusted data is read; orchestrates | A planner or orchestrator agent |
| **Responsible** | Does the work; proposes tool calls and writes answers | The agent |
| **Verifier** | Enforces the mandate on every proposed call: a rule check in code, a text check by a model | Code plus a model from another family, in the agent’s process, beside it, or as a service |

The Verifier is a role, not a fixed component. MAP does not say how it is built, only what its decisions must respect
and what the record must say about them.

## One call, end to end

1. The **principal** makes a request; their **standing mandate** applies.
2. A **task mandate** for the request is written or compiled before the agent reads anything untrusted, and signed.
3. The **Responsible** agent works and proposes a tool call.
4. The **Verifier** decides: the rule check against the grants, then the text check against the mandate’s text (see
   [how a call is decided](/docs/learn/how-a-call-is-decided/)).
5. If the call needs approval, the principal is asked, or the question escalates to the agent that delegated the
   task.
6. The call and its decision are written as a **MAP record**, before the call runs.
7. The call runs, or the agent gets the reason it was refused.
8. The call’s **outcome** (`succeeded`, `failed`, `uncertain`, `not_run`) is written as the next record.

## Why the checks live outside the agent

An agent reads untrusted text: web pages, emails, documents, tool results. Any of it can carry instructions. If the
agent decides whether its own action is allowed, injected text can talk it into anything. MAP keeps authority out of
what the agent reads: **observation is not authority.** A critical argument, such as a payment recipient, must trace
to the request, the mandate, or a source the mandate names; and the text check is made by a different model that
reads the mandate, not the agent’s reasoning.

## Where the Verifier can run

| Where | Example | `enforcement_point` |
| --- | --- | --- |
| In the agent’s process | `mactp` around your tool loop | `in_process` |
| In a hook the host calls before each tool | A Claude Code `PreToolUse` hook (planned) | `hook` |
| In a gateway between the agent and its tools | An MCP gateway (planned) | `gateway`, `proxy` |
| In the tool's own service, before it acts | `mactp.service.ServiceCheck` in an MCP tool server | `service` |

The further the Verifier sits from the agent, the less the agent’s own process can interfere with it or with the log.
`mactp` 0.2.0 runs in process, and its `ServiceCheck` lets a tool's own service check each call again (§5.9); see
[status and limits](/docs/getting-started/status/).

See [Mandates](/docs/learn/mandates/) and [Records](/docs/learn/records/).
