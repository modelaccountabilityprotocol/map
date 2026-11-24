# map-spec

The **Model Accountability Protocol (MAP)** record and event formats, schemas, test fixtures, reference validator, and the SPUR (Content Telemetry) view.

A MAP record scores a model's answer against the content it was grounded on. It works at the level you have: per citation, per segment (response, paragraph or sentence) or per extracted claim. Claims are optional. At any level it records which retrieved chunks **support**, **qualify**, **refute** or only **mention** that part of the answer, how strongly, and what share of the grounding each source is owed. One run gives you a grounding/hallucination check, and the same record can drive publisher attribution and settlement.

- **Spec:** [SPEC.md](SPEC.md). Normative and short.
- **Schemas:** [`schemas/0.1/`](schemas/0.1): record, event, inline `map_claim_ref` annotation, and binding schemas.
- **Fixtures:** [`fixtures/0.1/`](fixtures/0.1): golden records and an event stream, invalid cases each tagged with the error they must raise, and the golden SPUR view.
- **Validator:** `map-validate` (Python, in this repo).
- **Bindings:** [Content Telemetry 1.0 schema mapping](bindings/content-telemetry/README.md), with the `map-spur` tool; [OpenTelemetry attributes](otel/attributes.md).

> **Status: v0.1 draft.** 0.x versions may break. Version 1.0 waits for two independent implementations.

## What a record looks like

```jsonc
{
  "map_version": "0.1",
  "granularity": "sentence",
  "allocation_method": "proportional-entailment/v0",
  "model": { "provider": "anthropic", "id": "claude-sonnet-4-5-20250929", "id_scheme": "provider", "mpid": null },
  "segments": [{ "segment_id": "s2", "start": 30, "end": 83, "claim_ids": ["c1"], "support": 0.93, ... }],
  "claims":   [{ "claim_id": "c1", "text": "Acme's third-quarter revenue grew 14% year over year.", "support": 0.93, "contested": false, ... }],
  "sources":  [{ "source_id": "src1", "content_url": "https://news.example.com/acme-q3", ... }],
  "chunks":   [{ "chunk_id": "ch1", "source_id": "src1", "content_hash": "sha256:…", ... }],
  "evidence": [{ "claim_id": "c1", "chunk_id": "ch1", "stance": "qualifies", "entailment": 0.88, "contribution": 0.4522, "usage": "paraphrase" }],
  "rollup":   { "support": 0.3005, "unsupported_fraction": 0.3598, "contested_fraction": 0.3171, ... }
}
```

The full example is [`fixtures/0.1/valid/sentence-level.json`](fixtures/0.1/valid/sentence-level.json), and the session it scores is [`fixtures/0.1/events/valid/session.jsonl`](fixtures/0.1/events/valid/session.jsonl).

## Events

MAP events cover the content lifecycle (`content_retrieved`, `content_ingested`, `content_cited`, `content_presented`, `content_engaged`, turns), and what a scorer measured (`output_scored`, `content_attributed`, `content_contested`, `citation_verified`). MAP keeps three things apart that usually share the word "grounding": content *entering the context* (ingested), the answer being *supported by* content (attributed), and the answer *citing* content (cited). See SPEC §11.

## v0.1 simplifying assumptions

| Area | v0.1 | Later |
|---|---|---|
| Model identity | Raw provider string (`id_scheme: "provider"`), optional weights digest or purl. `mpid` reserved as `null`. | Filled by MPID tooling; the record shape does not change. |
| Trust | `trust_refs: []` reserved. | MAP-Trust credentials. |
| Signing | Optional; unsigned records use `issuer: "self"`. | Required at a higher conformance level. |
| Granularity | `response`, `sentence` (one claim per sentence). | Claim decomposition. |
| Stances | All five in the schema; the baseline emits supports/refutes/insufficient. | `qualifies`/`mentions` from better scorers. |
| Allocation | `proportional-entailment/v0` only. | `shapley-proportional/v1`, neutral method registry. |
| Usage | Optional `usage` on edges (quote, paraphrase, translation, reference, rebuttal). | Measured by better scorers. |
| Content Telemetry | Binding plus `map-spur`: lifecycle events project 1:1, records travel in `data.evidence`. | SDK hooks emit MAP events; the view runs inline. |

## Validate

```bash
pip install -e .                         # until it is published to PyPI
map-validate path/to/record.json         # exit 0 = valid, 1 = invalid
map-validate --json fixtures/0.1/invalid/rollup-wrong.json
map-validate session.jsonl               # an event stream
map-validate digest record.json          # digest for a record reference
```

## SPUR view

```bash
map-spur view --events session.jsonl --records record.json \
  --agent-id agent.example.com --record-base-url https://records.example.com/r/ --out spur/
```

Writes a Content Telemetry 1.0 session document, the records as served (redacted where CT privacy requires it), and a findings report: citations MAP does not support, support that was never cited, contested sources. Measurements are never turned into CT claims. See the [mapping](bindings/content-telemetry/README.md).

## Develop

```bash
pip install -e '.[dev]'
python tools/build_fixtures.py           # regenerate fixtures from the scenarios
CT_REPO=../telemetry pytest              # CT_REPO: a SPUR-Coalition/telemetry checkout, for CT conformance tests
```

Fixtures are generated from real text, so every hash, offset and rollup is computed. To add a case, add a scenario or a mutation to `tools/build_fixtures.py`. Don't hand-edit the JSON.

## Repository family

| Repo | Role |
|---|---|
| `map-spec` (this) | Format, schemas, fixtures, validator |
| `map-python` | SDK: builder, pluggable scorers, rollups, OTel emitter |
| `map-integrations` | LangChain/LangGraph, LlamaIndex, MCP server |

## License

Spec prose: [CC-BY-4.0](LICENSE-SPEC.md). Schemas, fixtures, validator, tools and tests: [Apache-2.0](LICENSE). Patent terms will be set in `map-governance`.
