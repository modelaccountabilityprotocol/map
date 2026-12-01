# MAP samples: one record for content and actions (draft 0.2)

**Status: proposal, November 16, 2026.** These samples test a record shape that is not in SPEC.md yet. They do not validate against the v0.1 schemas, and `map_version` is `"0.2-draft"` so nobody mistakes them for v0.1 fixtures. All content is invented (Acme, Norland, the banks, the people).

The proposal: MAP-Core and MAP-Action become one record. A record describes **one step** (one model output). What it must carry follows from what it contains, so there are no named profiles.

## The samples

| Folder | Scenario | Records | Shows |
|---|---|---|---|
| `01-llm-call` | One model call, nothing in context | 1 | The smallest record. No sources, so the answer is unsupported. |
| `02-rag-answer` | One call with three retrieved documents | 1 | The v0.1 case in the new shape: supported, contested and unsupported sentences; a document that was retrieved but not used. |
| `03-mcp-tools` | One agent, two MCP tool calls | 3 | A deterministic tool and an agent behind a tool. Support that passes through another agent's record. |
| `04-gated-actions` | Banking agent under a signed mandate | 5 | Authority edges on critical arguments, gate, Verifier, and a blocked action that came from injected text. |
| `05-dag-three-levels` | Orchestrator, two leads, four workers | 11 | Delegation with narrowing mandates, a cross-branch dependency, per-agent hash chains, the rebuilt call graph. |

Each folder holds:

| File | What it is |
|---|---|
| `README.md` | The scenario, a table of the steps and the call graph as a diagram. Generated. |
| `inputs/NN-step.json` | 01 and 02 only. What the verifier was given for the step: the model call in Open Responses form (request and response), the context sources with their metadata, and the methods to run. |
| `records/NN-step.json` | The MAP records, one per step, in the order they were issued. Each is what the verifier produced from its input. |
| `content.json` | 03–05 only. The requests, outputs, documents and tool results in the clear, keyed by step. In 01 and 02 the input files carry this text. Not part of MAP: a record carries hashes of its output, never the output. |
| `mandates.json`, `keys.json` | The signed mandates the records refer to, and the test public keys that verify them. |
| `manifest.json` | File name, `record_id` and digest of each record. |
| `graph.json` | The call graph, **derived** from the records. It holds nothing the records do not. |

## Verifier input and output

A record is not written by the model that answered. A verifier (the MAP producer) takes the model call and the context, and writes the record. Samples 01 and 02 keep both sides:

| | Verifier input (`inputs/`) | Verifier output (`records/`) |
|---|---|---|
| Model output | The Open Responses `response` object, text in the clear | `output`: `output_ref` into the response, hash and size; `segments` cut by the verifier |
| Context | The Open Responses `request`, with each document whole; `context` gives each source's metadata and a JSON Pointer (`input_ref`) to its text in the request | `sources` (the same metadata) and `chunks`, cut by the verifier |
| Method | `producer`: segmentation, attribution and aggregation methods | `attribution`, `aggregation`, the edges and the scores |

The record links back with `verification_input` (`ref` and digest). The checker resolves every `input_ref`, confirms each chunk is a slice of its source as the model received it, and confirms the output hash matches the response text. So anyone holding both files can check that the record describes this model call and no other.

Open questions on the input: whether its shape becomes part of the spec or stays a sample convention; how to carry provider-native citations (`annotations` are empty here, since the documents were placed in the prompt by the app, not found by a provider tool); and whether 03–05 should get input files too.

## The record

| Block | Present | Holds |
|---|---|---|
| `verification_input` | when the verifier's input is kept | `ref` and digest of the input file. |
| `step` | always | `run_id`, `step_id`, the agent and its role, and the agent's hash chain (`seq`, `prev`). |
| `model` | always | The model that produced this step's output (as in v0.1). |
| `sources`, `chunks` | always | Everything placed in the step's context. Each source has a `kind`: `request`, `mandate`, `document`, `tool_result` or `agent_output`. |
| `output`, `segments`, `attribution`, `aggregation` | when the step produced content | As in v0.1 at the segment level, plus `transitive_support`. |
| `actions` | when the step produced tool calls or delegations | One entry per call: the tool or the delegate, the arguments (each marked critical or not), and `authorization` (gate decision, Verifier verdict, chain confidence, hard zeros). |
| `mandate_ref` | required when there is an action | The signed mandate the step runs under. |
| `evidence` | always | The edges. One shape, two relations (below). |

**Edges.** An edge links one unit of the output to one chunk of a source. The unit is a segment, an action or an argument.

| `relation` | Unit | Asks | Carries |
|---|---|---|---|
| `evidence` | segment | Is it true? | `stance`, `entailment`, `contribution`, `usage` (as in v0.1) |
| `authority` | action or argument | Was it allowed? | `origin` (`request`, `mandate`, `designated_source` or `observation`) and `result` (`pass` or `fail`) |

An `authority` edge whose origin is `observation` always fails. That is "observation is not authority" written into the record: see `04-gated-actions/records/04-assistant-pay-unknown.json`.

## How the call graph is stored

Nothing outside the records is needed. Four references carry the graph:

| Reference | Where | Edge it gives |
|---|---|---|
| `call_ref` on a `request` source | The first record of a called agent | **invokes**: which action (delegation or agent-backed tool call) started this agent. |
| `call_ref` on a `tool_result` source | The step that reads a tool result | **result**: which action fetched it. |
| `record_ref` on a `tool_result` or `agent_output` source | Any step that uses another step's output | **data**: which record describes that output. |
| `step.prev` | Every record after an agent's first | **next**: the agent's previous record, by digest. |

Every reference carries the digest of the record it names, so the graph is tamper-evident as well as complete. Each agent keeps its own chain; the cross-references tie the chains together, which is what lets parallel branches work. Mandates carry the authority tree separately (`parent_ref` in `mandates.json`).

An action record is issued when the gate decides, before the action runs. The result is not in that record. It appears as a `tool_result` source in the step that reads it.

## Support across steps

`support` is local: how well this step's sources back its output, one hop. `transitive_support` follows `record_ref`: an edge's entailment is capped by the support of the upstream text it quotes (`upstream_support` on the chunk). A document or a deterministic tool result has no upstream record and is taken as given.

Sample 05 shows why both numbers matter. One worker adds a sentence about helmets that its document does not contain. Each step above it quotes the step below faithfully, so local support at the top is 0.95, while transitive support is 0.86.

## What the checker verifies

`proposals/mp-0001/build_samples.py` builds the samples and then checks the files on disk (768 checks, all passing as of November 17, 2026). `--check` runs the checks alone. It verifies that:

- every verification input resolves: its digest, each `input_ref`, each chunk as a slice of its source, and the output text;
- every record digest, `step.prev`, `call_ref` and `record_ref` resolves to an earlier record with that digest;
- every mandate's ref matches its content, its ed25519 signature verifies, root mandates are signed by the principal, and child mandates are signed by the delegating agent and grant no more than their parent;
- a delegated step runs under the mandate, by the agent and on the request that the delegation named;
- every action has a mandate and an authority edge, every critical argument has an edge, and the gate decision agrees with the edges;
- no step uses the result of a blocked action;
- every hash matches its content and every score recomputes;
- `graph.json` equals the graph derived from the records, and it has no cycles.

`tests/test_samples.py` runs the same checks under pytest.

## Hash fields

Some hashes are load-bearing and cannot be optional:

- record digests (inside `call_ref`, `record_ref` and `step.prev`): they are the call graph;
- `mandate_ref`: it is the mandate's identity;
- `content_hash` on a tool result or agent output: it ties the content a step read to the call that produced it.

Candidates to make optional: `excerpt_hash` on segments, and `content_hash` on document chunks. Two v0.1 features rely on them, though: merging syndicated copies of the same text, and checking a redacted record. The samples keep every hash.

## Open questions

1. **When an action record is issued.** The samples issue it before execution. An allowed action whose result no later step reads then leaves no receipt. A closing record per run would fix that.
2. **`transitive_support`.** Is capping by the upstream support (weakest link) the right rule, and is it a core metric or an added one?
3. **Vocabulary.** The `origin` values, and the gate rule names. `G0`–`G4` come from EXP-01; delegation has no rule name yet.
4. **Who signs a child mandate.** Here the delegating agent signs, and the chain ends at a mandate the principal signed.
5. **Repeated context.** Each record lists everything in context, so an agent's later steps repeat its earlier sources. A record could instead refer to an earlier record's sources.
6. **Claims about the agent's own actions.** "I did not make the second payment" has no source to point at. The action record itself may need to be a source kind.
7. **Agents in another organization.** In sample 03 the research agent shares the `run_id` and runs with no mandate.
8. **`source_count`** counts documents, tool results and agent outputs, and leaves out the request and the mandate.
9. **Not covered:** claim-level attribution, non-text content, redacted records, events and the Content Telemetry binding.

## Rebuild

```
python proposals/mp-0001/build_samples.py
```

Needs the `cryptography` package. Hashes, digests, signatures, scores and graphs are computed, so edit the scenarios in the script, not the JSON.
