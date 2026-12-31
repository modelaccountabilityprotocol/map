# Changelog

**0.x versions may change in breaking ways.** Every breaking change bumps `map_version`. Each version's validator is tagged, so older records can be checked with the validator of their version (0.1: [`validator-v0.1.0`](https://github.com/modelaccountabilityprotocol/map/tree/validator-v0.1.0)).

## 0.2

**Released (tag `v0.2`)** with `map-validate` 0.2.0 and `mactp` 0.2.0. The text in `SPEC-0.2-draft.md` is now [SPEC.md](SPEC.md) (0.1 is kept at the [`validator-v0.1.0` tag](https://github.com/modelaccountabilityprotocol/map/tree/validator-v0.1.0) and is no longer on `main`; `map-validate` 0.2.0 checks 0.2 only); `schemas/draft/` is [`schemas/0.2/`](schemas/0.2/) (`$id`s under `/schemas/0.2/`; the site also keeps serving them at `/schemas/draft/`) and `fixtures/draft/` is [`fixtures/0.2/`](fixtures/0.2/), byte for byte. The docs site serves 0.2 at `/specification/0.2/` and points `/specification/latest/` and the old draft URLs there. Entries below give the history of the draft; file names in them are as they were then.


**December 7, 2026:** first full draft, on branch `spec/0.2-draft`. [`SPEC-0.2-draft.md`](SPEC-0.2-draft.md) (to replace SPEC.md at release), [`schemas/draft/`](schemas/draft/) (record and mandate), [`fixtures/draft/`](fixtures/draft/) (logs at levels 1–4, single records, mandates, phrasings). `map-validate` checks 0.2 records, `.jsonl` logs (`--mandates`, `--incomplete`) and mandates (`--kind mandate`). OTel: `act_ai.action.outcome` attribute and event.

- One record per step (`step`, `actions`, `outcomes`); calls written before they run, outcomes after, as separate entries in the agent's chain. Outcome status `succeeded | failed | uncertain | not_run`; `retry_of`, `idempotency_key`, `supersedes`.
- One hash chain per agent; links `next`, `invokes`, `result`, `data`; parents cite children by digest.
- Mandates in the spec: MANDATE.md, the structured form, text-first derivation with cited sentences and fixed phrasings (`phrasing/v1`), constraints, levels, signatures, child mandates that narrow, amendments, escalation, budgets.
- Conformance levels 1–4; mandates are must-understand (gate rule `G6`).
- Content lifecycle and measurement events, `rights`, `output_element_id`, `presentation_ref`, `MAP-REF-CONTENT` and the binding privacy check leave the core.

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

**December 8, 2026: the content export leaves `map-validate`.** The exporter for an external content-reporting format, its binding document and its tests moved to an integration in the MAP Python SDK, which also reads 0.2 records.

**December 8, 2026: answer evidence without scoring in the core.** The core records what was in context (sources, chunks), the output and its segments, the model's **citations** (`citations[]`: segment → source or chunk, no stance or score) and **`evidence_weights`**: per-source weights by a named method, with the computation defined in the [method registry](methods/README.md), not in the record. Core method `citation-count/v1` (weights by citation count, `cited_fraction`). Claims, stance, entailment, contribution, the support metrics and `proportional-entailment/v0`, `segment-entailment/v0`, `segment-mean/v0` move to the [attribution extension](extensions/attribution/README.md) (`extensions.attribution`), which also writes its result as an `evidence_weights` entry. Named extensions (`extensions.{name}`, vendors `x-…`) beside bindings. New codes `MAP-METHOD`, `MAP-WEIGHTS`, `MAP-RECOMPUTE`, `MAP-HASH`, `MAP-EXTENSION`, `MAP-ATTR-*`. OTel: `act_ai.citation.count`, `act_ai.cited_fraction`, `act_ai.evidence.method`; the support attributes are extension-only. 0.1 open issue O1 closed. `citation/v0` withdrawn.

## 0.1

The history of 0.1 is in the [CHANGELOG at the `validator-v0.1.0` tag](https://github.com/modelaccountabilityprotocol/map/tree/validator-v0.1.0/CHANGELOG.md); the 0.1 text is at [`SPEC.md` there](https://github.com/modelaccountabilityprotocol/map/blob/validator-v0.1.0/SPEC.md).
