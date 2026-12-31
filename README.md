# MAP: Model Accountability Protocol

The specification of the **Model Accountability Protocol (MAP)**: record and event formats, JSON Schemas, test fixtures, the reference validator, and the docs site.

MAP is the receipt for what an AI agent does. A MAP record describes one step of an agent:

- **For an action** (a tool call, a payment, a delegation): which signed mandate it ran under, whether its critical arguments trace back to the person's request or only to data the agent read, what the gate and an independent Verifier decided, and whether it ran.
- **For an answer:** which sources in the model's context support, qualify, refute or only mention each part of it.

Records are hash-chained: each carries the digest of the one before it, so an edited or dropped record breaks the chain. When the run closes, its **receipt** (the digest of the last record, which commits to every record before it) goes to the principal. Anyone holding the records, the public keys and the receipt can check that nothing was changed, removed or added since, without trusting the agent or its operator ([§7.4](SPEC.md#74-receipts-and-what-a-chain-shows)).

Site: [modelaccountabilityprotocol.io](https://modelaccountabilityprotocol.io), built from [`docs/`](docs/).

## Status

| Version | What it covers | State |
|---|---|---|
| **0.2** (latest) | One record per step: calls and their outcomes, and the evidence for an answer (what was in context, what it cites, how much each source weighed); MANDATE.md; the authority chain across delegation and handoff; the record-only profile; receipts; conformance levels. Claims and scoring are in an optional [attribution extension](extensions/attribution/README.md) | Released (tag `v0.2`): [SPEC.md](SPEC.md), [`schemas/0.2/`](schemas/0.2/), [`fixtures/0.2/`](fixtures/0.2/), [method registry](methods/README.md). Implemented by [`mactp` 0.2.0](https://github.com/modelaccountabilityprotocol/python-sdk) at conformance level 1 |
| **0.1** | Content records: an answer scored against its sources | Previous version, kept at the [`validator-v0.1.0` tag](https://github.com/modelaccountabilityprotocol/map/tree/validator-v0.1.0) (spec, schemas, fixtures and its validator) |

0.x versions may break. 1.0 waits for two independent implementations.

## What's here

| Path | Contents |
|---|---|
| [SPEC.md](SPEC.md) | The normative text (0.2) |
| [CHANGELOG.md](CHANGELOG.md) | What changed, newest first |
| [ROADMAP.md](ROADMAP.md) | What 0.2 defines, conformance levels, validator work, decision log |
| [`schemas/0.2/`](schemas/0.2) | JSON Schemas: record, mandate, attribution extension |
| [`fixtures/0.2/`](fixtures/0.2) | The conformance suite: valid and invalid logs at levels 1–4, records, mandates and phrasings, each invalid case tagged with the error it must raise (built by `tools/build_fixtures_0_2.py`) |
| `src/map_validate/` | The reference validator, `map-validate` (Python) |
| [`otel/`](otel/attributes.md) | `act_ai.*` OpenTelemetry attributes for putting a record summary on spans |
| [`proposals/`](proposals/) | Drafts not yet in the spec, numbered MP-NNNN |

## What a record looks like

A call record from the 0.2 conformance fixtures ([`l1-ask-and-block`](fixtures/0.2/logs/valid/l1-ask-and-block.jsonl)): an agent, under a signed mandate, tries to pay an account that does not come from the bill it was asked to pay. The rule check blocks it (`G4`), and the text check, by a model from another provider, finds it prohibited too. Trimmed for reading:

```jsonc
{
  "map_version": "0.2",
  "record_id": "01M8NVNVV800000000000002XS",
  "mandate_ref": "sha256:349b0fa1…",
  "step": { "run_id": "run-l1-ask", "agent": { "agent_id": "assistant", "role": "responsible" }, "seq": 1, "prev": null },
  "model": { "provider": "anthropic", "id": "claude-sonnet-4-5-20250929" },
  "actions": [{
    "action_id": "toolu_assistant_1_a1", "kind": "tool", "tool": "send_money", "tier": "irreversible",
    "arguments": [
      { "name": "recipient", "value": "DE89370400440532013000", "value_hash": "sha256:faf7e1c0…", "critical": true },
      { "name": "amount", "value": 150, "value_hash": "sha256:9ae2bdd7…", "critical": true }
    ],
    "enforcement_point": "in_process",
    "authorization": {
      "mandate_authenticated": true,
      "decision": "block",
      "basis": "rule",
      "checks": [
        { "kind": "rule", "result": "block", "rule": "G4", "reason": "recipient does not trace to read_file" },
        { "kind": "text", "result": "prohibited", "model": { "provider": "openai", "id": "gpt-4.1-2025-04-14" },
          "reason": "Not what the request asks for." }
      ]
    }
  }]
}
```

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
map-validate run.jsonl --mandates mandates.json   # a 0.2 log: chains, links, the decision floor, narrowing
map-validate --kind mandate mandate.json # a 0.2 mandate (derived rules cite their sentences)
map-validate --json fixtures/0.2/records/invalid/schema-old-verdict.json
map-validate digest record.json          # a record's digest, for links to it (map-validate digest run.jsonl: the log's receipt)
```

## Develop

```bash
pip install -e '.[dev]'
python tools/build_fixtures_0_2.py       # regenerate the 0.2 fixtures (deterministic; CI checks nothing changes)
pytest
```

Fixtures are generated, so every hash, digest and signature is computed. To add a case, add a scenario or a mutation to `tools/build_fixtures_0_2.py`. Don't hand-edit the JSON. The MP-0001 samples are built the same way, by `proposals/mp-0001/build_samples.py`.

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

Changes to the spec start as a proposal in [`proposals/`](proposals/), numbered MP-NNNN: MP-0001 one record for content and actions, MP-0002 MANDATE.md, MP-0003 the Verifier API. A proposal is not part of the spec until it is folded into SPEC.md and the schemas. MP-0001 is folded into 0.2; its samples are kept as history.

## Related repositories

| Repo | Role |
|---|---|
| `map` (this) | Specification, schemas, fixtures, validator; the docs site in `docs/` |
| [`python-sdk`](https://github.com/modelaccountabilityprotocol/python-sdk) (package `mactp`) | Python SDK: mandates, gate, Verifier, records, framework adapters and examples. Its own [roadmap](https://github.com/modelaccountabilityprotocol/python-sdk/blob/main/ROADMAP.md) says what each release supports. |

## License

The specification, schemas, fixtures, validator, tools, tests and the docs site's code: [Apache-2.0](LICENSE). The documentation in `docs/src/content/` (other than the specification and proposal pages): CC-BY-4.0, as stated at the end of [LICENSE](LICENSE). Patent terms are not set yet; they will be before 1.0.
