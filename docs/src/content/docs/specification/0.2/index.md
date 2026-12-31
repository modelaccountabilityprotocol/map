---
editUrl: false
title: "Specification 0.2"
slug: specification/0.2
description: "MAP 0.2, the latest release: one record per step for answers, calls and outcomes, checked against signed mandates."
sidebar:
  order: 0
  label: Overview
---

MAP 0.2 defines one **record per step of an agent**, for everything a step does:

- **Answer evidence** (§4): what was in context, what the output cites, and how much each source weighed, by a named
  method. Claims, stance and contribution shares are in an extension, not the core.
- **Calls** (§5): each proposed tool call, delegation or handoff, its arguments, where each critical value came from,
  and the Verifier’s decision with the checks behind it.
- **Outcomes** (§6): what came out of earlier calls, written as separate records.

Records of one agent form a hash chain; agents that call each other form a graph (§7), and a run ends with a closing
record and a receipt. Calls are checked against a **mandate** (§8–§10): rules and text, signed by the principal. A
log can also be **record-only** (§1.2): calls and outcomes, with or without an external policy’s decisions.
Conformance comes in four levels (§11): one agent; parallel calls; delegation; parallel branches and joins.

| Document | |
| --- | --- |
| [The specification](/specification/0.2/spec/) | The normative text, generated from `SPEC.md` |
| [Changelog](/specification/0.2/changelog/) | What changed, newest first |
| [`record.schema.json`](/schemas/0.2/record.schema.json) | JSON Schema for a record |
| [`mandate.schema.json`](/schemas/0.2/mandate.schema.json) | JSON Schema for a parsed mandate |
| [`attribution.schema.json`](/schemas/0.2/extensions/attribution.schema.json) | The attribution extension |

- Valid and invalid example files for every feature:
  [`fixtures/0.2/`](https://github.com/modelaccountabilityprotocol/map/tree/main/fixtures/0.2).
- [How a call is decided](/docs/learn/how-a-call-is-decided/): §5.3 and §8.7 in plain words.
- Decisions behind this version: [MAP ROADMAP](https://github.com/modelaccountabilityprotocol/map/blob/main/ROADMAP.md).

## Changes from 0.1

0.1 described content records only. 0.2 adds calls, outcomes, mandates and the authority chain; takes content
lifecycle events and rights metadata out of the core; and moves claims and attribution scores to an extension. See
Appendix A of the specification. 0.1 is kept at the [`validator-v0.1.0` tag](https://github.com/modelaccountabilityprotocol/map/tree/validator-v0.1.0).

The key words MUST, MUST NOT, SHOULD, SHOULD NOT and MAY are to be read as described in RFC 2119 and RFC 8174 when,
and only when, they appear in all capitals.
