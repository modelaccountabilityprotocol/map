# Changelog

**0.x versions may change in breaking ways.** Every breaking change bumps `map_version`. The validator keeps schemas and fixtures for every published version, so `map-validate` can check older records.

## 0.2

**Released (tag `v0.2`)** with `map-validate` 0.2.0 and `mactp` 0.2.0. The text in `SPEC-0.2-draft.md` is now [SPEC.md](SPEC.md) (0.1 moved to [SPEC-0.1.md](SPEC-0.1.md)); `schemas/draft/` is [`schemas/0.2/`](schemas/0.2/) (`$id`s under `/schemas/0.2/`; the site also keeps serving them at `/schemas/draft/`) and `fixtures/draft/` is [`fixtures/0.2/`](fixtures/0.2/), byte for byte. The docs site serves 0.2 at `/specification/0.2/` and points `/specification/latest/` and the old draft URLs there. Entries below give the history of the draft; file names in them are as they were then.


**December 7, 2026:** first full draft, on branch `spec/0.2-draft`. [`SPEC-0.2-draft.md`](SPEC-0.2-draft.md) (to replace SPEC.md at release), [`schemas/draft/`](schemas/draft/) (record and mandate), [`fixtures/draft/`](fixtures/draft/) (logs at levels 1–4, single records, mandates, phrasings). `map-validate` checks 0.2 records, `.jsonl` logs (`--mandates`, `--incomplete`) and mandates (`--kind mandate`). OTel: `act_ai.action.outcome` attribute and event.

- One record per step (`step`, `actions`, `outcomes`); calls written before they run, outcomes after, as separate entries in the agent's chain. Outcome status `succeeded | failed | uncertain | not_run`; `retry_of`, `idempotency_key`, `supersedes`.
- One hash chain per agent; links `next`, `invokes`, `result`, `data`; parents cite children by digest.
- Mandates in the spec: MANDATE.md, the structured form, text-first derivation with cited sentences and fixed phrasings (`phrasing/v1`), constraints, levels, signatures, child mandates that narrow, amendments, escalation, budgets.
- Conformance levels 1–4; mandates are must-understand (gate rule `G6`).
- Content Telemetry leaves the core: events, `rights`, `output_element_id`, `presentation_ref`, `MAP-REF-CONTENT`, `MAP-CT-PRIVACY`.

**December 30, 2026: signed approvals and enforcement in the service** (for services that check calls themselves, e.g. a payment service).
- §5.3 **signed approvals**: a `resolution` may carry `expires` and `signature`, a detached JWS (§9 form) over `{run_id, action_id, tool, args_hash, mandate_ref, decision, at, expires}`: one call, one use, an expiry. `MAP-APPROVAL`; `map_validate.v02.approval_payload`.
- §5.9 **enforcement in the service**: `enforcement_point: "service"`; the service refuses a call no authenticated mandate allows, or one that needs an approval and has no valid one; the agent's provenance claims are claims.
- §15.3 **MCP `_meta` keys** (informative): `io.modelaccountabilityprotocol/mandate`, `/approval`, `/call`, `/provenance`.
- §5.3: `verifier_id` SHOULD be a URI when the Verifier is a service.
- Fixtures: `l1-signed-approval` (valid), `approval-expires-before-given`, `approval-signed-no-expiry`.

**December 29, 2026: roles and Verifiers across agents** (design note in actai, Dec 20–29).
- §3.2: the default role is `accountable`; a run with no `responsible` agent is read as Accountable and Responsible combined; a record-only writer is the Accountable party.
- §5.3: `authorization.by` gains `embodiment` (`role | agent | service`); a check may carry `by` (a parent Verifier's check); decision floor rule 5 (with several text or model checks the last governs interpretation, and a later `authorized` never undoes a block); `resolution.amendment_ref`; rule code `verifier`.
- §5.2: messages from other agents outside a delegate or handoff are observations, never authority.
- §8.2: mandate fields `verifier` (`inherit` or a named Verifier, set by whoever signs the mandate) and `verify` (tiers that need an independent Verifier: outside the agent's process, not an agent of the run, another provider).
- §5.8: at a handoff the Verifier stays unless the mandate passed on names another. §10.2: escalation climbs interpretation (Verifiers) then authority (Accountable agents, then the principal); when no step answers the call is blocked. §10.3: amendments may narrow; an answer for the rest of the run is an amendment; a call must pass every mandate in its chain as amended now. New §10.5, Verifiers in a hierarchy.
- New check `MAP-VERIFIER`; `MAP-HANDOFF` accepts a Verifier named by the mandate passed on. Fixtures: `l3-verifier-hierarchy` (valid), `verifier-not-named`, `verifier-not-independent`, `decision-last-check-not-covered`.

**December 18, 2026: release candidate: record-only profile, handoff, end of a run.**
- §1.2 maps the sections to three parts (record, mandate, accountable step) without renumbering. Two profiles: **accountable** (every call has a tier and an `authorization` under a signed mandate) and **record-only** (calls and outcomes only, or decisions of the writer's own policy named in `policy_ref`). A log is one or the other (`MAP-PROFILE`).
- §5.8 **handoff**: call kind `handoff` (`handoff.agent_id`, `mandate_ref`, `roles`, `pending`); the incoming agent cites it in `step.handoff_from`; the Verifier does not change (`authorization.by.verifier_id`); authority never widens; uncertain calls are passed on as `pending` and may be reconciled by the incoming agent (`MAP-HANDOFF`). §10.1: the delegating or handing-off agent signs a narrower mandate.
- §7.5 **end of a run**: closing record `close` (`status`, `closed_by`, `records`, `heads`), checkpoints, delivery (`record.checkpoint: required` blocks with `unavailable`), log states `complete | open | broken` (`MAP-CLOSE`; `map-validate` prints the state, and checks an open log against a checkpoint with `--receipt`).
- §5.3: arguments are never rewritten; non-G rule codes listed (informative). §8.2: `limits` with `unit: "distinct"`. `authorization.attestation` reserved.
- New checks `MAP-ARG-HASH` (argument value against its hash) and `MAP-RETRY` for a retry of an uncertain call that did not ask.
- OTel: `act_ai.gate.*` and `act_ai.verifier.*` become `act_ai.authorization.*` and `act_ai.check.*` (event `act_ai.authorization.check`), plus `act_ai.verifier.id`, `act_ai.handoff.target`, `act_ai.run.state`. Old-to-new table in [`otel/README.md`](otel/README.md); `tools/rename_otel_attributes.py` rewrites stored traces.
- Deferred (§16): Cedar, decider-signed decisions, provenance through computation, a stop record and fail-open mode.

**December 15, 2026: receipts, and what a chain shows** (from a clean-room run of every scenario).
- §7.4: a hash chain does not cover the end of a log (nothing records the last record's digest), and whoever holds an unsigned log can rewrite it and recompute every `prev`. A **receipt** (`map_receipt`, `run_id`, per agent `seq` and `digest` of its last record, `issued_at`) commits to the whole log; held by someone other than the writer (the principal, a witness), it shows any record changed, removed or added after it was issued. It does not show that the writer recorded truthfully at the time. §3.4 no longer says the chain alone makes a log tamper-evident.
- §5.6: a retry of an `uncertain` call is checked against the authority as it stood before that call (the attempt and its retries count once), so a `max_calls: 1` grant can still put the retry to the principal; a retry of a `failed` call is checked like a new call.
- `map-validate --receipt FILE` checks a 0.2 log against a receipt (`MAP-RECEIPT`); `map-validate digest LOG.jsonl` prints the log's receipt (it crashed on a log before); `digest` is listed in `--help`.
- Decided, to do (§16 "End of a run"): closing record, checkpoints, required delivery (`record.checkpoint: required`, rule code `unavailable`), log states `complete | open | broken`, decisions signed by a separate Verifier.

**December 9–12, 2026: one Verifier decision; calls without a grant; ids, redaction, limits.**
- `authorization` records one `decision`, its `basis` (`rule | text | model | validation`) and the `checks` it rests on; the sibling `gate` / `verifier` / `validation` blocks are gone. A mandate states authority as rules and as text; the Verifier enforces both (§1.1, §5.3).
- A call no grant covers defers to the text, with or without grants in the mandate; `not_covered` and `abstain` escalate up the hierarchy, `prohibited` blocks. `G1` retired (§8.7).
- `action_id` is unique within the run (provider tool-call id, else ULID/UUID); closes the `call_ref` ambiguity (§5.1). Log check `MAP-ID-DUP`.
- Redaction at write time: a recorder policy, which a standing mandate may tighten (`record.omit`), decides what is inline; records list `omitted`; digests cover the record as written, so redacted logs chain-check (§4.6).
- Mandate fields `limits` (caps summed across calls, `G2`), `budgeted` and `record` (§8.2, §8.5).
- Decided, to do: one OTel namespace `act_ai.authorization.*`; spec split into record, mandate and accountable step with a record-only profile; a guide on writing MANDATE.md and on mandate hierarchies.

**December 8, 2026: Content Telemetry for 0.2 records.** Binding README section 12: `content_grounded` and `content_cited` come from a 0.2 record's sources, chunks and citations, so no event stream is needed; derived content ids for sources without one; evidence scheme `…/map/0.2`; findings from `evidence_weights` and, when present, the attribution extension. Implemented in `mactp-ct`. Draft §16 gains an open issue: a redacted log cannot be chain-checked.

**December 8, 2026: the Content Telemetry export leaves `map-validate`.** `map_validate.spur`, `map_validate.spur_cli` and the `map-spur` command moved to the MAP Python SDK as `mactp.integrations.content_telemetry` and `mactp-ct` (extra `mactp[ct]`), with their tests and the golden view output (`fixtures/0.1/spur-view/` removed here). Output is unchanged (checked byte for byte on the fixture session). `map-validate` keeps validating 0.1 events and the CT binding's members and evidence entries; the binding document and its schemas stay in `bindings/content-telemetry/` and `schemas/0.1/bindings/ct/`.

**December 8, 2026: answer evidence without scoring in the core.** The core records what was in context (sources, chunks), the output and its segments, the model's **citations** (`citations[]`: segment → source or chunk, no stance or score) and **`evidence_weights`**: per-source weights by a named method, with the computation defined in the [method registry](methods/README.md), not in the record. Core method `citation-count/v1` (weights by citation count, `cited_fraction`). Claims, stance, entailment, contribution, the support metrics and `proportional-entailment/v0`, `segment-entailment/v0`, `segment-mean/v0` move to the [attribution extension](extensions/attribution/README.md) (`extensions.attribution`), which also writes its result as an `evidence_weights` entry. Named extensions (`extensions.{name}`, vendors `x-…`) beside bindings. New codes `MAP-METHOD`, `MAP-WEIGHTS`, `MAP-RECOMPUTE`, `MAP-HASH`, `MAP-EXTENSION`, `MAP-ATTR-*`. OTel: `act_ai.citation.count`, `act_ai.cited_fraction`, `act_ai.evidence.method`; the support attributes are extension-only. 0.1 open issue O1 closed. `citation/v0` withdrawn.

## 0.1 — unreleased

First draft of MAP-Core.

**December 2, 2026 (OpenTelemetry review):**

- Added `act_ai.action.id` (required on both gate events), `act_ai.action.args_digest`, `act_ai.agent.role` (`responsible | accountable | verifier`), `act_ai.verifier.provider.name`, `act_ai.chain.hard_zeros` (link names only), `act_ai.mandate.auth_level` (signing level 0–3) and `act_ai.mandate.granted_ref` (the child mandate on a delegating span).
- Metrics `act_ai.gate.decisions` and `act_ai.verifier.verdicts` (counters). Verdicts and support are also emitted as `gen_ai.evaluation.result` events.
- §10: `act_ai.record.id` and `act_ai.mandate.ref` are required on `execute_tool` and delegating `invoke_agent` spans when MAP is in force. Records carry `action.tool_call_id`, the join key with `gen_ai.tool.call.id`.
- `map-validate`: JCS numbers now follow the ECMAScript layout RFC 8785 requires (plain decimal from 1e-6 to 1e21); the earlier code used Python's thresholds, so e.g. `1e-05` and `1e+16` were wrong. No fixture digest changes.
- Reuse table extended (`gen_ai.main_agent.id`, `a2a.message.id`, `gen_ai.skill.name`, `gen_ai.memory.record.id`, `gen_ai.prompt.name` / `.version`, `gen_ai.tool.definitions_ref`, `error.type`); propagation note: Baggage reaches third parties, mandates travel in the delegation message.

**December 1, 2026 (OpenTelemetry attributes):**

- Namespace `map.*` → `act_ai.*` (Accountable AI). Attributes are named by concept; `act_ai.map.version` is the only protocol-named key. Baggage `map-ref` → `act_ai.record_id`; event `map.record` → `act_ai.record`; child span `map.score` → `act_ai.score`.
- `map.model.id` removed: use `gen_ai.response.model`. Other identity comes from the OTel GenAI conventions (`gen_ai.response.id`, `gen_ai.tool.call.id`, `gen_ai.conversation.id`, `gen_ai.agent.*`).
- `map.granularity` and `map.allocation_method` replaced by `act_ai.segmentation.method`, `act_ai.attribution.method` and `act_ai.aggregation.method`; `act_ai.segment.count` added.
- Action attributes added: `act_ai.mandate.ref`, `act_ai.mandate.authenticated`, `act_ai.action.tier` (`read_only | reversible | consequential | irreversible`), `act_ai.gate.decision` (`allow | block | ask | escalate`), `act_ai.gate.rule`, `act_ai.gate.resolution`, `act_ai.gate.resolved_by`, `act_ai.verifier.verdict` (`authorized | prohibited | not_covered | abstain`), `act_ai.verifier.model`, `act_ai.verifier.mpid`, `act_ai.chain.confidence`. Events `act_ai.gate.decision` and `act_ai.gate.resolved`.
- `otel/attributes.yaml` now uses the OTel registry format (`file_format: definition/2`, `key:`, `stability: development`).
- The record fields behind the action attributes (gate decision enum, verdict labels, resolution) arrive with MP-0001; records written before then carry the older labels.

**December 1, 2026 (repository):**

- The draft 0.2 one-record samples moved from `samples/` to `proposals/mp-0001/samples/`, with their builder and test. Proposals are not part of the released spec.
- README: MAP described as the record of an agent's steps, with content evidence for generated answers and their citations. Content Telemetry is described as an export format; the SPUR view and publisher framing are no longer featured.
- `uv.lock` is git-ignored; CI installs with pip.

**November 16, 2026 (SPEC.md; schemas, validator and fixtures to follow except where noted):**

- Base URL is `https://modelaccountabilityprotocol.io` (was `modelattributionprotocol.ai`); the protocol is the Model Accountability Protocol. Applied to SPEC.md, schema `$id`s, the CT evidence scheme, the validator, fixtures, OTel notes and package metadata. The CT id namespace changed with it, so derived CT UUIDs differ from earlier builds (spur-view fixtures regenerated).
- Claims are optional. Three attribution levels: citation, segment (response, paragraph, sentence) and claim. An evidence edge names a segment or a claim (`segment_id` or `claim_id`), never both; a record does not mix them.
- New method `segment-entailment/v0` (segment level). `citation/v0` now attaches edges to segments and has no claims.
- Core metrics: `segment_count` added; `claim_count` required only when the record has claims.
- New validation code `MAP-EDGE-UNIT`. Measurement events carry `segment_ids`; `claim_ids` only when claims exist.
- Open issues O6 (names that say "claim"), O7 (mixed levels), O8 (agent responses and MAP-Action).

- Record: segments, claims, sources, chunks, evidence; `response` and `sentence` granularity.
- Five-value stance vocabulary; separate `entailment` and `contribution` scores.
- Allocation method `proportional-entailment/v0`, with dedup of identical chunks across sources.
- Rollups: `support`, `unsupported_fraction`, `contested_fraction`.
- Reserved fields: `model.mpid` (null), `trust_refs` (empty).
- Optional attestation: unsigned (`issuer: "self"`) or detached JWS over JCS.
- Events (SPEC §11): seven lifecycle types (`content_ingested` is CT's `content_grounded`) and four measurement types (`output_scored`, `content_attributed`, `content_contested`, `citation_verified`). JSON Lines streams.
- `usage` axis on evidence edges and on `content_cited`: quote, paraphrase, translation, reference, rebuttal. Stance × usage is a superset of CT `citation_type`.
- Bindings (SPEC §12): namespaced `bindings.{name}` members that never change core meaning. CT-only fields moved out of core: `context.privacy_level` → `bindings.ct.privacy_level`, `sources[].content_telemetry_id` → `sources[].bindings.ct.content_telemetry_id`. `evidence[].citation_event_id` → `evidence[].citation_ref` (core, MAP event id). `sources[].license_ref`/`terms_ref` → `sources[].rights`.
- Redacted form (SPEC §7) is a MAP feature; the CT privacy rule is the binding's (`MAP-CT-PRIVACY`, replacing `MAP-REDACTED-TEXT`).
- Content Telemetry 1.0 binding and schema mapping (`bindings/content-telemetry/`), and the `map-spur` SPUR view tool, tested against CT's own conformance runner.
- Inline `map_claim_ref` annotation.
- OpenTelemetry attributes (draft; to be coordinated with the CT OTel registry). Renamed from `map.*` to `act_ai.*` on December 1, 2026; see below.
- `map-validate` CLI with stable error codes; validates `.jsonl` event streams (`MAP-REF-CONTENT`, event-level `MAP-ID-DUP`/`MAP-REF-DANGLING`, `MAP-BINDING`).
