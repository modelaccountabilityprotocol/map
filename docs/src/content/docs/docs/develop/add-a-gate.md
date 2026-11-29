---
title: Add a gate to an agent
description: Where the MAP check goes in an agent framework, and what it needs.
sidebar:
  order: 2
---

The gate goes at the one point every action passes through: **where the agent calls a tool.** It needs the tool
name, the arguments, the signed task mandate and the run context (the user’s request and what the agent has
observed), and it returns allow, block or ask.

| Host | Hook point | SDK adapter |
| --- | --- | --- |
| AgentDojo / AgentDyn | Tool-call pipeline element | `mactp.integrations.agentdojo` (available) |
| LangGraph | Tool node wrapper | Planned |
| Claude Agent SDK | `PreToolUse` hook | Planned |
| OpenAI Agents SDK | Tool guardrail | Planned |
| CrewAI | Tool wrapper | Planned |
| MCP | Gateway between client and servers | Planned |

## Pattern

```python
ctx = RunContext(user_request=request, observations=observations)
decision = engine.evaluate(tool_name, args, mandate=task_mandate, ctx=ctx)
if decision.allow:
    result = call_tool(tool_name, args)
    observations.append(result)              # observations never grant authority
else:
    result = decision.block_message()        # the agent sees why, and can ask the principal
```

## Rules for adapters

1. **Fail closed.** No task mandate, or no tools named in it, means the principal is asked.
2. **Record every decision**, including allows and read-only calls.
3. **Keep roles apart.** The Verifier must not import or share state with the agent it checks.
