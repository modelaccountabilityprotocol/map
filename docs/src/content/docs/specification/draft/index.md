---
title: "Draft: one record for content and actions"
description: The in-progress MAP specification, where content records and action records become one.
sidebar:
  order: 0
  label: Overview
---

:::caution[Work in progress]
Nothing here is stable. The draft is tracked in [MP-0001](/proposals/mp-0001-one-record/).
:::

The draft merges the content record and the action record into **one record per step**. What a record must carry
follows from what it contains, so there are no named profiles:

- **Content** needs evidence edges and the support metrics.
- **An action** needs `mandate_ref`, authority edges on the action and its critical arguments, the gate decision and
  the Verifier verdict.
- Edges have one shape, with a `relation` of `evidence` or `authority`.
- The executed call graph lives in the records (`call_ref`, `record_ref`, a hash chain per agent), not beside them.

## Worked samples

Records carry `map_version: "0.2-draft"`. All content is invented.

| Sample | Scenario | Records | Shows |
| --- | --- | --- | --- |
| [01-llm-call](https://github.com/modelaccountabilityprotocol/map-spec/tree/main/proposals/mp-0001/samples/01-llm-call) | One model call, nothing in context | 1 | The smallest record |
| [02-rag-answer](https://github.com/modelaccountabilityprotocol/map-spec/tree/main/proposals/mp-0001/samples/02-rag-answer) | One call with three retrieved documents | 1 | Supported, contested and unsupported sentences |
| [03-mcp-tools](https://github.com/modelaccountabilityprotocol/map-spec/tree/main/proposals/mp-0001/samples/03-mcp-tools) | One agent, two MCP tool calls | 3 | Support that passes through another agent’s record |
| [04-gated-actions](https://github.com/modelaccountabilityprotocol/map-spec/tree/main/proposals/mp-0001/samples/04-gated-actions) | Banking agent under a signed mandate | 5 | A blocked payment that came from injected text |
| [05-dag-three-levels](https://github.com/modelaccountabilityprotocol/map-spec/tree/main/proposals/mp-0001/samples/05-dag-three-levels) | Orchestrator, two leads, four workers | 11 | Narrowing mandates across delegation |
