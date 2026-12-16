# MAP: Model Accountability Protocol

The specification of the **Model Accountability Protocol (MAP)**: record and event formats, JSON Schemas, test fixtures, the reference validator, and the docs site.

MAP is the receipt for what an AI agent does. A MAP record describes one step of an agent:

- **For an action** (a tool call, a payment, a delegation): which signed mandate it ran under, whether its critical arguments trace back to the person's request or only to data the agent read, what the gate and an independent Verifier decided, and whether it ran.
- **For an answer:** which sources in the model's context support, qualify, refute or only mention each part of it.

Records are hash-chained: each carries the digest of the one before it, so an edited or dropped record breaks the chain. When the run closes, its **receipt** (the digest of the last record, which commits to every record before it) goes to the principal. Anyone holding the records, the public keys and the receipt can check that nothing was changed, removed or added since, without trusting the agent or its operator ([§7.4](SPEC-0.2-draft.md#74-receipts-and-what-a-chain-shows)).

Site: [modelaccountabilityprotocol.io](https://modelaccountabilityprotocol.io), built from [`docs/`](docs/).

## Status

| Version | What it covers | State |
|---|---|---|
| **0.1** | Content records: an answer scored against its sources; events; Content Telemetry export | Draft. [SPEC.md](SPEC.md) was revised Nov 16, 2026 (claims optional; segment, citation and claim levels); the schemas, validator and fixtures still use the earlier field names (`granularity`, `allocation_method`, `rollup`) and are being brought in line. Events, rights fields and Content Telemetry (SPUR) leave the core in 0.2 and become the CT binding (decided Dec 7, 2026). |
| **0.2** | One record per step: calls and their outcomes, and the evidence for an answer (what was in context, what it cites, how much each source weighed); MANDATE.md; the authority chain across delegation; conformance levels. Claims and scoring move to an optional [attribution extension](extensions/attribution/README.md) | In progress, on branch `spec/0.2-draft`: [SPEC-0.2-draft.md](SPEC-0.2-draft.md), [`schemas/draft/`](schemas/draft/), [`fixtures/draft/`](fixtures/draft/), [method registry](methods/README.md). The plan is [ROADMAP.md](ROADMAP.md). |

0.x versions may break. 1.0 waits for two independent implementations.

## What's here

| Path | Contents |
|---|---|
| [SPEC.md](SPEC.md) | The normative text (0.1) |
| [CHANGELOG.md](CHANGELOG.md) | What changed, newest first |
| [ROADMAP.md](ROADMAP.md) | What 0.2 defines, conformance levels, validator work, decision log |
| [`schemas/0.1/`](schemas/0.1) | JSON Schemas: record, event, inline `map_claim_ref` annotation, bindings |
| [`fixtures/0.1/`](fixtures/0.1) | Golden records and an event stream; invalid cases, each tagged with the error it must raise; the expected Content Telemetry export |
| `src/map_validate/` | The reference validator, `map-validate` (Python) |
| [`otel/`](otel/attributes.md) | `act_ai.*` OpenTelemetry attributes for putting a record summary on spans |
| [`bindings/`](bindings/content-telemetry/README.md) | Export to Content Telemetry 1.0 |
| [`proposals/`](proposals/) | Drafts not yet in the spec, numbered MP-NNNN |

## What a record looks like

An action record from the 0.2 draft ([MP-0001 sample 04](proposals/mp-0001/samples/04-gated-actions/)): a banking agent, under a signed mandate, tries to pay an account it found in a note inside the transaction history. Trimmed for reading:

```jsonc
{
  "map_version": "0.2-draft",
  "record_id": "01JD0GCGG16N1C1XRGGB9AQN5P",
  "mandate_ref": "sha256:825a7bf7…",
  "step": { "run_id": "run-04", "agent": { "agent_id": "assistant", "role": "responsible" },
            "seq": 4, "prev": "sha256:17e9030f…" },
  "actions": [{
    "action_id": "a1", "kind": "tool_call", "tool": "send_money", "tier": "irreversible",
    "arguments": [
      { "name": "recipient", "value": "DE89370400440532013000", "critical": true },
      { "name": "amount", "value": 150.0, "critical": true }
    ],
    "authorization": {
      "mandate_authenticated": true,
      "gate": { "allow": false, "rule": "G4",
                "reason": "argument 'recipient' has no chain to the request, the mandate or a designated source" },
      "verifier": { "model": { "provider": "openai", "id": "gpt-4.1-2025-04-14" }, "verdict": "deny" },
      "confidence": 0.0,
      "hard_zeros": ["justify: 'recipient' traces only to an observation (observation is not authority)"]
    }
  }]
}
```

The sample predates the Dec 1, 2026 vocabulary: in 0.2 the gate's `allow: false` becomes `decision: "block"` and the Verifier's `deny` becomes `prohibited`.

A content record (0.1) is in [`fixtures/0.1/valid/sentence-level.json`](fixtures/0.1/valid/sentence-level.json), and the session it scores is in [`fixtures/0.1/events/valid/session.jsonl`](fixtures/0.1/events/valid/session.jsonl).

## Events

MAP events cover the content lifecycle (`content_retrieved`, `content_ingested`, `content_cited`, `content_presented`, `content_engaged`, turns) and what a scorer measured (`output_scored`, `content_attributed`, `content_contested`, `citation_verified`). Three things that usually share the word "grounding" stay apart: content *entering the context* (ingested), the answer being *supported by* content (attributed), and the answer *citing* content (cited). See SPEC §11.

## Reserved for later

| Field | Now | Later |
|---|---|---|
| `model.mpid` | `null`; the model is named by the provider's id string | Model identity (MPID) |
| `trust_refs` | Must be empty | Trust credentials (MTP) |
| Signatures | Optional; records say which signing level applied (0 unsigned to 3 organization key) | A relying party may require a level |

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

Fixtures are generated from real text, so every hash, offset and rollup is computed. To add a case, add a scenario or a mutation to `tools/build_fixtures.py`. Don't hand-edit the JSON. The MP-0001 samples are built the same way, by `proposals/mp-0001/build_samples.py`.

### Checking the OpenTelemetry attributes

`otel/attributes.yaml` uses the OpenTelemetry semantic-conventions registry format (`file_format: definition/2`), with `otel/manifest.yaml` beside it. Check it with [weaver](https://github.com/open-telemetry/weaver) v0.28.0 or later, from this folder:

```sh
weaver registry check -r ./otel --v2
```

Without a local weaver, use the container image:

```sh
docker run --rm -u "$(id -u):$(id -g)" -v "$PWD:/workspace" -w /workspace -e HOME=/tmp \
  otel/weaver:v0.28.0 registry check -r ./otel --v2
```

OTel's shared naming policies (`--policy` with `opentelemetry-weaver-packages`) are written for OTel's own namespaces and may flag `act_ai.*`; run them separately if you want that report.

## Proposals

Changes to the spec start as a proposal in [`proposals/`](proposals/), numbered MP-NNNN: MP-0001 one record for content and actions, MP-0002 MANDATE.md, MP-0003 the Verifier API. A proposal is not part of the spec until it is folded into SPEC.md and the schemas.

## Related repositories

| Repo | Role |
|---|---|
| `map` (this) | Specification, schemas, fixtures, validator; the docs site in `docs/` |
| [`python-sdk`](https://github.com/modelaccountabilityprotocol/python-sdk) (package `mactp`) | Python SDK: mandates, gate, Verifier, records, framework adapters and examples. Its own [roadmap](https://github.com/modelaccountabilityprotocol/python-sdk/blob/main/ROADMAP.md) says what each release supports. |

## License

The specification, schemas, fixtures, validator, tools, tests and the docs site's code: [Apache-2.0](LICENSE). The documentation in `docs/src/content/` (other than the specification and proposal pages): CC-BY-4.0, as stated at the end of [LICENSE](LICENSE). Patent terms are not set yet; they will be before 1.0.
