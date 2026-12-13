---
title: "MAP 0.2 draft"
description: "The in-progress MAP 0.2 specification: one record per step for answers, calls and outcomes, checked against signed mandates."
sidebar:
  order: 0
  label: Overview
---

:::caution[Work in progress]
MAP 0.2 is a working draft, not a release. It may change before it is released; 0.1 remains the
[latest release](/specification/0.1/). The SDK `mactp` 0.2.0a1 writes records in this draft’s format.
:::

MAP 0.2 defines one **record per step of an agent**, for everything a step does:

- **Answer evidence** (§4): what was in context, what the output cites, and how much each source weighed, by a named
  method. Claims, stance and contribution shares are in an extension, not the core.
- **Calls** (§5): each proposed tool call or delegation, its arguments, where each critical value came from, and the
  Verifier’s decision with the checks behind it.
- **Outcomes** (§6): what came out of earlier calls, written as separate records.

Records of one agent form a hash chain; agents that call each other form a graph (§7). Calls are checked against a
**mandate** (§8–§10): rules and text, signed by the principal. Conformance comes in four levels (§11): one agent;
parallel calls; delegation; parallel branches and joins.

## Read

- [The full 0.2 draft](/specification/draft/spec/): generated from `map-spec/SPEC-0.2-draft.md`.
- [How a call is decided](/docs/learn/how-a-call-is-decided/): §5.3 and §8.7 in plain words.
- Schemas: [`record.schema.json`](/schemas/draft/record.schema.json),
  [`mandate.schema.json`](/schemas/draft/mandate.schema.json).
- Valid and invalid example files for every feature:
  [`fixtures/draft/`](https://github.com/modelaccountabilityprotocol/map-spec/tree/main/fixtures/draft).
- Decisions behind the draft: [map-spec ROADMAP](https://github.com/modelaccountabilityprotocol/map-spec/blob/main/ROADMAP.md).

## Changes from 0.1

0.1 described content records only. 0.2 adds calls, outcomes, mandates and the authority chain; moves content
lifecycle events and rights metadata to the Content Telemetry binding; and moves claims and attribution scores to an
extension. See Appendix A of the draft.
