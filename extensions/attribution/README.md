# Attribution extension (`extensions.attribution`)

**Status:** registered with MAP 0.2 (written December 8, 2026). Schema: [`schemas/0.2/extensions/attribution.schema.json`](../../schemas/0.2/extensions/attribution.schema.json).

MAP's core records what was in an agent's context, what its output cites, and how much each source weighed by a named method (SPEC.md §4). This extension adds **measurements** of the output: claims extracted from it, whether each piece of content supports or refutes each part of the output (stance, entailment), each source's share of the grounding (contribution), and support metrics. They serve grounding checks ("is this answer supported?") and compensation ("what share is each source owed?"). They are not needed to hold an agent accountable, so they are outside the core. MAP 0.1 had them in the core; this is that material, moved.

A record with this extension removed is still valid and complete MAP.

## Shape

```json
"extensions": {
  "attribution": {
    "runs": [{
      "method": "segment-entailment/v0",
      "model": { "name": "map-baseline", "version": "0.1.0" },
      "params": {},
      "claims": [],
      "edges": [
        { "segment_id": "s1", "chunk_id": "transactions.c1", "citation_id": "c1",
          "stance": "supports", "entailment": 0.9, "contribution": 0.9, "usage": "paraphrase" }
      ],
      "segments": [
        { "segment_id": "s1", "support": 0.9, "unattributed": 0.1, "contested": false,
          "unsupported_fraction": 0.0, "contested_fraction": 0.0 }
      ],
      "aggregation": {
        "method": "segment-mean/v0", "model": { "name": "map-baseline", "version": "0.1.0" },
        "metrics": { "support": 0.9, "unsupported_fraction": 0.0, "contested_fraction": 0.0,
                     "segment_count": 1, "source_count": 1 }
      }
    }]
  }
}
```

A record may carry several runs (e.g. one claim-level and one segment-level), each with its own method. Values from different runs are never added together.

| Member | Notes |
|---|---|
| `method`, `model`, `params` | The attribution method, the model that ran it, and non-default parameters (as 0.1 §5.2). |
| `claims` | Only for claim-level methods. As 0.1 §3.2: `claim_id`, `form` (`span`, `text`, `resource`), `claim_hash`, `anchors` (core `segment_id` plus optional selector), scores `support`, `unattributed`, `contested`, optional `stance_summary` and `category`. |
| `edges` | One per scored (unit, chunk) pair. The unit is a core `segment_id` or a run `claim_id`, never both, and a run does not mix them. `chunk_id` is a core chunk. Optional `citation_id` names the core citation the edge checks. `stance` (`supports`, `qualifies`, `refutes`, `mentions`, `insufficient`), `entailment` in [0, 1], optional `contribution` in [0, 1], optional measured `usage`. |
| `segments` | Per-segment scores, keyed by core `segment_id`: `support`, `unattributed`, `contested`, `unsupported_fraction`, `contested_fraction`, `scored` (false for a segment with nothing to support, such as "Here is what I found."). |
| `aggregation` | The aggregation method, its model, and the record-level metrics (as 0.1 §5.3: `support`, `unsupported_fraction`, `contested_fraction`, `segment_count`, `source_count`, `claim_count` with claims). |

Stance, usage, entailment, contribution, the metrics and the methods `proportional-entailment/v0`, `segment-entailment/v0` and `segment-mean/v0` keep their 0.1 definitions (0.1 §3.3 and §5), with "record" read as "run".

## Weights in the core

Each run SHOULD also write an entry in the core `evidence_weights` with `method` equal to the run's attribution method. A source's `weight` there is the sum of the contributions of edges on that source's chunks, divided by the number of scored units (claims for a claim-level method, scored segments otherwise). Readers that do not know this extension still get each source's share; readers that do can check it against the edges.

## Rules

| Code | Rule |
|---|---|
| `MAP-ATTR-REF` | An edge, claim anchor or segment score names a segment, chunk, claim or citation that does not exist. |
| `MAP-ATTR-EDGE-UNIT` | An edge names both a segment and a claim, or neither; a run mixes segment edges and claim edges. |
| `MAP-ATTR-ALLOC` | A non-supporting edge (stance other than `supports` or `qualifies`) has contribution > 0; contributions for one unit sum to more than 1. |
| `MAP-ATTR-WEIGHTS` | The run's core `evidence_weights` entry does not match the contributions (tolerance 1e-3). |

## Open

- Port the 0.1 recomputation (`map_validate/alloc.py`) to this shape, so validators can recompute registered methods (`MAP-ATTR-RECOMPUTE`).
- 0.1 open issues O2–O7 (source weighting, normalization, URL-only citations, compensation, names that say "claim", mixed levels) belong here now.
- The 0.1 inline annotation `map_claim_ref` carries these scores; if kept, it moves here.
