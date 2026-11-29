---
title: Records
description: What a MAP record holds, and how hash chains make a missing or altered record visible.
sidebar:
  order: 3
---

A MAP record describes **one step**: one model output. Depending on what the step contains, it carries:

| The step… | The record must carry |
| --- | --- |
| Produced content from sources | Evidence edges from each segment or claim to the chunks that support, qualify, refute or only mention it, and the support metrics |
| Proposed an action | `mandate_ref`, authority edges for the action and its critical arguments, the gate decision and the Verifier verdict |
| Called another agent or tool | References to the call and to the other agent’s record |

A record holds **hashes** of the output and sources, never the content itself, so it can be shared without leaking
what it describes.

## The hash chain

Each agent’s records form a chain: every record carries the digest of the one before it. Recompute the digests and an
edit or a deletion breaks the chain at that point. With the principal’s public key, a reader can also check the
mandate’s signature. The [receipt viewer](/docs/tools/receipt-viewer/) does both in the browser.

## Content support

For answers grounded in retrieved content, the record scores how well the output is supported, at the citation,
segment or claim level, and rolls it up into the same core metrics (`support`, `unsupported_fraction`,
`contested_fraction`). See the [v0.1 specification](/specification/0.1/record/).

## Worked samples

The [draft](/specification/draft/) has five end-to-end samples, from a single model call to an orchestrator with
eleven records across three levels of delegation.
