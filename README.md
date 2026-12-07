# map-spec

The **Model Accountability Protocol (MAP)** record and event formats, schemas, test fixtures and reference validator.

MAP is the receipt for what an AI agent does. A MAP record describes one step: a model's output, and for an action, the mandate it ran under and how it was authorized (action records are in proposal MP-0001; v0.1 covers content). For a generated answer to a prompt, the record carries the content evidence: which of the sources in the model's context **support**, **qualify**, **refute** or only **mention** each part of the answer and its citations, at the level you have (per citation, per segment, or per extracted claim; claims are optional).

- **Spec:** [SPEC.md](SPEC.md). Normative and short.
- **Schemas:** [`schemas/0.1/`](schemas/0.1): record, event, inline `map_claim_ref` annotation, and binding schemas.
- **Fixtures:** [`fixtures/0.1/`](fixtures/0.1): golden records and an event stream, invalid cases each tagged with the error they must raise, and the expected Content Telemetry export.
- **Validator:** `map-validate` (Python, in this repo).
- **OpenTelemetry:** [`act_ai.*` attributes](otel/attributes.md) for putting a record summary on spans.
- **Export:** MAP records and events can be exported in a form compatible with Content Telemetry 1.0 ([mapping](bindings/content-telemetry/README.md)).
- **Proposals:** [`proposals/`](proposals/): drafts not yet in the spec (MP-0001, one record for content and actions).
- **Roadmap:** [ROADMAP.md](ROADMAP.md): what MAP 0.2 adds, the conformance levels and the validator work. Each SDK keeps its own roadmap against these levels.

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

## Validate

```bash
pip install -e .                         # until it is published to PyPI
map-validate path/to/record.json         # exit 0 = valid, 1 = invalid
map-validate --json fixtures/0.1/invalid/rollup-wrong.json
map-validate session.jsonl               # an event stream
map-validate digest record.json          # digest for a record reference
```

## Develop

```bash
pip install -e '.[dev]'
python tools/build_fixtures.py           # regenerate fixtures from the scenarios
pytest                                   # set CT_REPO to a Content Telemetry checkout to run the export conformance tests
```

Fixtures are generated from real text, so every hash, offset and rollup is computed. To add a case, add a scenario or a mutation to `tools/build_fixtures.py`. Don't hand-edit the JSON.

## Checking the OpenTelemetry attributes

`otel/attributes.yaml` is written in the OpenTelemetry semantic-conventions registry format (`file_format: definition/2`, the same as `open-telemetry/semantic-conventions-genai`), with `otel/manifest.yaml` beside it. Check it with [weaver](https://github.com/open-telemetry/weaver) v0.28.0 or later, from this folder:

```sh
weaver registry check -r ./otel --v2
```

Without a local weaver, use the container image:

```sh
docker run --rm -u "$(id -u):$(id -g)" -v "$PWD:/workspace" -w /workspace -e HOME=/tmp \
  otel/weaver:v0.28.0 registry check -r ./otel --v2
```

The OTel project's shared naming policies (`--policy` with `opentelemetry-weaver-packages`) are written for OTel's own namespaces and may flag `act_ai.*`; run them separately if you want that report.

## Repository family

| Repo | Role |
|---|---|
| `map-spec` (this) | Format, schemas, fixtures, validator |
| `python-sdk` (package `mactp`) | SDK: mandate, gate, Verifier, records, framework adapters; OTel emitter planned |
| `map-integrations` | LangChain/LangGraph, LlamaIndex, MCP server |

## License

Spec prose: [CC-BY-4.0](LICENSE-SPEC.md). Schemas, fixtures, validator, tools and tests: [Apache-2.0](LICENSE). Patent terms will be set in `map-governance`.
