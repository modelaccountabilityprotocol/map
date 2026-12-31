# MAP roadmap

*Working draft, December 7, 2026. Covers the protocol (this repo): spec, schemas, fixtures and the reference validator (`map-validate`).*

SDK support is planned per SDK, keyed to the levels below: Python in [python-sdk's ROADMAP](https://github.com/modelaccountabilityprotocol/python-sdk/blob/main/ROADMAP.md) (`mactp`). What has landed is in [CHANGELOG.md](CHANGELOG.md); open questions about the content record are in [SPEC.md §13](SPEC.md#13-open-issues); decisions are at the end of this file, oldest first. The split follows MCP: the spec repo carries the protocol, each SDK carries its own roadmap against it.

## How to read this

- **One protocol version, staged support.** MAP 0.2 defines every feature below, including those no implementation supports yet. Later releases add support, not protocol changes. Until 1.0, protocol changes are additive only (new fields under `extensions`, new constraint kinds).
- **Unsupported means blocked.** A reader may ignore record fields it does not understand. A mandate is different: an implementation must understand every part of it, and it blocks an action under a mandate feature it does not support (a child mandate, an amendment, a constraint kind), recording the rule as unsupported.
- **Conformance levels.** Level 1: one agent, sequential tool calls. Level 2: parallel tool calls within one agent. Level 3: delegation (call and return). Level 4: parallel branches and joins. Each SDK release says which level it meets.
- **Two tracks here.** *Spec* (SPEC.md, schemas, fixtures) and *Validator* (`map-validate`). Cadence: weekly, counted from the start of the 0.2 spec work.
- **Status:** `[x]` done, `[ ]` not done, *(decided)* / *(open)* on decisions.

## Summary

| Milestone | Spec | Validator | Python SDK |
|---|---|---|---|
| 0.1: content records | 0.1 (tag `validator-v0.1.0`) | 0.1 schemas and checks | — |
| 0.2: protocol complete (week 1) | Record, MANDATE.md, authority chain, DAG, conformance | 0.2 schemas, single-document checks | — |
| Level 1 (weeks 2–3) | — | Per-agent hash chain over a log | `mactp` 0.2.0, 0.2.1 |
| Level 2 (week 4) | — | Parallel calls within one step | 0.2.2 |
| Level 3 (week 5) | — | Child narrows parent; parent-to-child digest links | 0.2.3 |
| Level 4 (week 6) | — | Root-to-leaves DAG walk | 0.2.4 |
| Coding profile | Constraint kinds already in 0.2 | Fixtures | Coding release |

## 0.1: content records (kept at the [`validator-v0.1.0`](https://github.com/modelaccountabilityprotocol/map/tree/validator-v0.1.0) tag; not on `main` since Dec 30, 2026)

- [x] SPEC.md 0.1: one record per model output, segments, sources, chunks, evidence, three attribution levels
- [x] JSON Schemas, `map-validate`, valid and invalid fixtures
- [x] OpenTelemetry attributes in `act_ai.*` (Dec 1), OTel review applied (Dec 2)
- [x] MP-0001 samples for the one-record draft (`proposals/mp-0001/samples/`, 01–05)
- [ ] README rewrite (example record, assumptions table, repository family table are stale)
- [ ] Spec site live at modelaccountabilityprotocol.io, or `/protocol` pointed elsewhere, before the Dec 14 launch. Proposed: link 0.1 and mark 0.2 as the draft in progress.

## 0.2: protocol complete (week 1)

Everything below is written into the spec in this milestone, including features whose support comes later.

**Dec 7:** drafted in [`SPEC-0.2-draft.md`](SPEC-0.2-draft.md), [`schemas/draft/`](schemas/draft/) and [`fixtures/draft/`](fixtures/draft/), with the validator in `src/map_validate/v02.py`. Ticked = written, not yet reviewed. Open points are in the draft's §16.

**Where the draft lives**

- [x] Work on 0.2 in `schemas/draft/` and a draft spec, as MCP does with `schema/draft/`; `proposals/` keeps the discussion (MP-0001 and later), not the working schema. At release, `draft` becomes `schemas/0.2/`.

**Spec**

- [x] **Answer evidence without scoring in the core** (decided Dec 8): citations (segment → source or chunk, as the model gave them, no stance or score) and `evidence_weights` by a named method; the method registry defines how weights are computed; core method `citation-count/v1`. Claims, stance, entailment, contribution and support metrics move to the attribution extension (`extensions.attribution`), which writes its result as an `evidence_weights` entry; named extensions beside bindings
- [x] Take content lifecycle and measurement events out of the core: events (§11), event schema and streams, `sources[].rights`, `output_element_id`, `presentation_ref`, `MAP-REF-CONTENT` and the binding privacy check leave the core; `contribution` becomes optional, defined by the attribution method; `usage` stays in the core (agents report it when they can). Wording is neutral (the party relying on a record is a user or an agent); publisher and content-creator notions move to the binding. The core keeps the hooks a binding needs: `record_id` + record digest, `session_id` / `turn_id` / `output_id`, source `content_url` / `content_id` / `content_version`, chunk `content_hash`, `segment_id` + `excerpt_hash`, `citation_ref`, `bindings.{name}` members
- [x] Promote MP-0001 into SPEC.md 0.2: one record per step, `actions[]` with `authorization`, `sources` with `call_ref {record_id, digest, action_id}`, ULID `record_id`, `issued_at`
- [x] Step identity, present from level 1 with defaults: `step.run_id`, `step.agent.agent_id`, `step.agent.role`, `step.seq`, `step.prev`
- [x] Action fields: `kind` (`tool | delegate`), `delegate.agent_id`, `delegate.mandate_ref`, `tool_call_id`, `enforcement_point` (`in_process | hook | gateway | proxy`), `embodiment` (`role | agent | service`)
- [x] Decision vocabulary (from Dec 1): engine `allow | block | ask | escalate`; Verifier `authorized | prohibited | not_covered | abstain`; validation `pass | fail | abstain`; `resolution`, `resolved_by` (`agent | principal`)
- [x] **Calls and outcomes** (decided Dec 7): a *call* (inputs, argument provenance, gate, Verifier, `decision`) is written before it runs; its *outcome* (what came out) is written after, as a separate entry in the same agent's hash chain, same record envelope. Outcome `status`: `succeeded | failed | uncertain | not_run`; `output` (digest, media type, optional content, or the error); `observed_at`; `reported_by`: `executor | recovery | reconciliation`; `of: {record_id, digest, action_id}` links it to the call; `supersedes` for a later reconciliation (both stay in the chain). One outcome entry may carry several outcomes
- [x] Outcome rules: required for allowed `consequential` and `irreversible` calls before a log is complete, optional for `read_only` and `reversible`; none for blocked calls; `failed` only when the callee confirms no effect, timeouts and crashes are `uncertain`; on restart every allowed call without an outcome gets `uncertain` from recovery
- [x] Delegation outcomes: a delegate call's outcome is the child agent's final result, cited by digest; later steps that use a result cite the outcome (`call_ref` → outcome), for tools and agents alike
- [x] Retries: a retry is a new call with `retry_of` → the uncertain call; optional `idempotency_key` on the call; an uncertain consequential call consumes its authority (budget, limits); a retry is an `ask` unless a mandate line allows idempotent retries
- [x] Several calls under one step (code-driven harnesses): each call listed, with a digest of the code that made them. Provenance through computation (values computed in code) is reserved, not defined in 0.2
- [x] Validation: an outcome's `of` resolves to a call whose decision was `allow`; one current outcome per call; required outcomes present; `retry_of` points to an `uncertain` call. OTel: `act_ai.action.outcome`, event `act_ai.action.outcome`
- [x] Chain and DAG: one hash chain per agent (`next`); link types `invokes`, `result`, `data`, `next`; parents cite children by digest; verification starts at the root
- [x] MANDATE.md format: front matter plus text sections (Objective, Permitted, Prohibited, Requires approval, Acceptance test); levels (enterprise, project, user, task) that only narrow; risk tiers; critical arguments; forbid and ask lists; grants and constraints
- [x] Text-first mandates: the derived authority section, generated before the run and signed with the text; each derived grant cites its source sentence; a small grammar of fixed phrasings read without a model; text that cannot be derived is the Verifier's rubric
- [x] Mandate with no grants: the Verifier alone may allow read-only and reversible actions (recorded as Verifier only); consequential and irreversible actions are blocked
- [x] Which mandate text can vouch for a value (objective, acceptance test, explicit `equals` / `one_of` values) and which never can (Permitted, Prohibited lines)
- [x] Constraint kinds: `equals`, `one_of`, `max`, `from`; defined now, supported in the coding profile: `path_glob`, `command.prefix` (with the rules for `..`, symlinks and compound commands)
- [x] Signatures (from Dec 2): detached JWS over JCS, `kid` = JWK thumbprint, `signer` URI, levels 0–3, `delegated` header
- [x] Authority chain: child mandates signed by the delegating agent; narrowing rules (tools subset, constraints at least as strict, call budget within what the parent has left, data sources subset, prohibitions superset); an action is allowed only if every mandate in the chain allows it
- [x] Amendments: signed by the principal only, `parent_ref` = the current task mandate, may widen within the standing mandate; an approval is a proposal, not an amendment
- [x] Escalation: `escalate` passes up the chain to the first caller whose mandate covers the action, then to the principal; `ask` goes straight to the principal
- [x] Budgets split at delegation, so parallel branches share no counter
- [x] Conformance levels 1–4 and the unsupported-feature rule
- [x] Versioning: one log holds one `map_version`; readers may ignore unknown record fields; mandates are must-understand
- [ ] Cedar as an equivalent encoding of the authority section (YAML is normative) *(deferred Dec 18; a record-only writer may already name a Cedar policy in `policy_ref`)*
- [x] OTel: fields above mapped to `act_ai.*` where needed (`act_ai.mandate.granted_ref` exists)

**Decided Dec 11 (to do in this milestone)**

- [x] Rename the OTel names `act_ai.gate.*` and `act_ai.verifier.*` into one namespace, `act_ai.authorization.*` (span attributes for the decision; one `act_ai.authorization.check` event per check; metrics and evaluation names to match) in `otel/attributes.{yaml,md}`; mapping table old → new; a script that rewrites stored traces (OTLP JSON / JSON Lines) by the table. Done Dec 18 (`otel/README.md`, `tools/rename_otel_attributes.py`)
- [x] Split the spec into three parts: the record (MAP), the mandate (MANDATE.md: format, signing, composition, what the Verifier's results mean) and the accountable step that joins them (`mandate_ref`, `authorization`, provenance); `mandate_ref` and `authorization` optional on calls, with a "record only" profile. Done Dec 18: a section map in §1.2 rather than renumbering, so links hold; profiles accountable and record-only, with `policy_ref`
- [ ] Guide (site docs, not normative): ways to write MANDATE.md (by hand, text-first phrasings, generated from tool descriptions with a model, as EXP-01's blind mandates were) and how a hierarchy of mandates (standing levels, task, child mandates) is read and resolved. No capability manifest in the spec: MANDATE.md is the input

**Decided Dec 13 (to do in this milestone; from the Runlayer comparison)**

- [x] §5.3: a checker never changes the arguments that run. It allows, blocks, asks or escalates; a call with other arguments is a new call the agent proposes. (Runlayer's hooks can rewrite arguments; a record would then show a call the agent did not make). Done Dec 18
- [x] `limits` count distinct values as well as sums: e.g. at most one `repo` per run (`{tools, arg, max, unit: "distinct"}`); `G2` when spent; uncertain calls count. Schema, validator and fixtures. Done Dec 18 (spec and schema; validator check of spent limits is the SDK's run-time matter)
- [x] List the non-G rule codes implementations use, as informative: `unauthenticated`, `level` (signed below the required level), `stopped` (the run was stopped). A dedicated stop record and a recorded fail-open mode wait for a later version. Done Dec 18, with `unavailable`

**Decided Dec 15 (to do in this milestone; from the clean-room review, actai-side folder `repro-0.2`)**

A 0.2 log was found not to be tamper-evident at its end: nothing commits to the last record, so editing or dropping it passes every check, and whoever holds an unsigned log can rewrite a record and recompute every later `prev`. Decided: hand the head digest to parties other than the writer, and say what each kind of log proves.

*Now, in the draft the site links (with mactp 0.2.0a2):*

- [x] §3.4 and README: an unsigned chain shows damage and edits by parties other than the writer; the last record is not covered and the writer can re-chain the log. Done Dec 15 (§7.4)
- [x] Receipts (§7.4): the head digest of each agent's chain, handed to the principal at the close; `map-validate --receipt` (`MAP-RECEIPT`), `map-validate digest LOG.jsonl` prints a log's receipt. Done Dec 15
- [x] §5.6: a retry of an uncertain call is checked against the authority as it stood before that call (attempt and retries count once). Done Dec 15

*In this milestone, before 0.2 is released (SDK side in mactp 0.2.0):*

- [x] Closing record: written at the end of a run; `status: completed | aborted | recovered`, record count and head digest per agent, `closed_by` (`executor | recovery`). A recovery that marks open calls `uncertain` (§6.2) also closes the run. Done Dec 18 (§7.5, `close`)
- [x] Checkpoints: the head digest (`run_id`, `agent_id`, `seq`, `digest`), optionally acknowledged by the recipient's signature, handed to the principal or a witness after every allowed `consequential` and `irreversible` call, with every ask, and at the close. Fixed size (one `sha256:` digest, 71 characters), whatever the log's size. Done Dec 18
- [x] Delivery policy: best effort by default (queued and retried; the digest can always be recomputed from the log); a standing mandate can require it (`record.checkpoint: required`), in which case consequential and irreversible calls are blocked while delivery fails (rule code `unavailable`). Done Dec 18
- [x] Log states for a checker: `complete` (chain intact, closing record, head matches the receipt or last checkpoint), `open` (chain intact, no closing record; report the range anchored by the last checkpoint), `broken`. Done Dec 18 (`map-validate` prints the state)
- [x] Rule code `unavailable` in the non-G list: a decider, signer or required checkpoint recipient could not be reached; the call is blocked and recorded (fail closed, Dec 13). Done Dec 18
- [ ] *(deferred Dec 18 to the remote Verifier and sidecar work, MP-0003)* Decider-signed decisions: a decider other than the writer (remote Verifier, MP-0003) may sign its decision together with `step.prev`; the writer cannot then rewrite the log without breaking signatures it cannot make
- [x] Schema, validator (`MAP-CLOSE`, `MAP-CHECKPOINT`, log states) and fixtures for the above. Done Dec 18 (checkpoints use `MAP-RECEIPT`)

**Decided Dec 18 (done in this milestone: the freeze)**

- [x] Record-only profile (§1.2): calls without `authorization`, or with the writer's own policy decisions named in `policy_ref` (`engine`, `id`, `version`, `digest`; never with `mandate_ref`); `tier` optional; a log is one profile; `MAP-PROFILE`. For gateways, observability tools and exporters that do not adopt MANDATE.md
- [x] Handoff (§5.8): call kind `handoff` with `handoff.agent_id`, `mandate_ref` (same or narrower), `roles` (`accountable`, `responsible`; never the Verifier), `pending`; the outgoing agent's turn ends; the incoming agent's first record cites it in `step.handoff_from`; budgets move with the role; asks go to the principal, escalations to the current Accountable holder; hand-back and cycles allowed, authority never widens; an uncertain call is passed on as `pending` and the incoming agent may reconcile it; `MAP-HANDOFF`. Level 3
- [x] Signer (§10.1): the delegating or handing-off agent signs a narrower mandate (`signature.delegated = {by, under}`); a mandate passed on unchanged needs no new signature
- [x] `authorization.by.verifier_id`; `authorization.attestation` reserved for decider-signed decisions
- [x] Fixtures: record-only (with and without `policy_ref`), a handoff A → B → A with a pending call reconciled, a closed run; invalid variants for each new check

**Decided Dec 29 (done in this milestone)**

- [x] Default role `accountable`; `authorization.by.embodiment`; `checks[].by`; decision floor rule 5; `resolution.amendment_ref`; amendments may narrow and reach every agent below; mandate fields `verifier` and `verify` (independent Verifier per tier, rule code `verifier`); §5.8 Verifier named by the mandate passed on; §10.2 two ladders; §10.5 Verifiers in a hierarchy; peer messages are observations. `MAP-VERIFIER`; fixtures. Done Dec 29

**Decided Dec 30 (done in this milestone)**

- [x] Signed approvals bound to one call (`resolution.expires`, `resolution.signature`, `MAP-APPROVAL`); `enforcement_point: service` and §5.9; MCP `_meta` keys (§15.3); `verifier_id` as a URI for services. Done Dec 30

**When 0.2 is released** (not needed for the draft the site links; found Dec 15)

- [x] `schemas/draft` → `schemas/0.2`, `fixtures/draft` → `fixtures/0.2`, SPEC-0.2-draft.md → SPEC.md (0.1 left `main`; kept at the `validator-v0.1.0` tag). Done Dec 30; the `v0.2` tag follows review
- [x] `map-validate` package version bumped (reports 0.1.0). Done Dec 30: 0.2.0
- [x] README: status table (still says the draft is on branch `spec/0.2-draft`) and the example record in the 0.2 vocabulary. Done Dec 30 (the example is a 0.2 fixture record); MP-0001 samples stay as history (§16 closed it that way)

**Validator and fixtures**

- [x] Check an argument's `value` against its `value_hash` (found Dec 15: a changed payee with a stale hash passes; chunks are checked, arguments are not). Done Dec 18 (`MAP-ARG-HASH`)
- [x] Check that a retry of an `uncertain` call has a `rule` check of `ask` unless the grant sets `idempotent_retry` and the call carries an `idempotency_key` (§5.6; found Dec 15). Done Dec 18 (`MAP-RETRY`)
- [x] `map-validate digest` on a `.jsonl` log prints its receipt instead of a traceback; `digest` listed in `--help` (Dec 15)

- [x] JSON Schemas for the 0.2 record and for mandates (both parts)
- [x] Valid and invalid fixtures for every feature, per conformance level, including multi-agent bundles built from MP-0001 samples 04 and 05. SDKs copy these at a pinned commit and run them as their conformance tests.
- [x] Fixtures for the fixed phrasings: sentence in, expected grants out
- [x] Single-document checks for every feature: schema, required fields, vocabularies, hash forms, derived grants cite a sentence

## Level 1 (weeks 2–3)

- [x] Validator: per-agent hash chain check over a log *(done early with the draft, Dec 7)*
- SDK: `mactp` 0.2.0 (core, CLI) and 0.2.1 (LangGraph, examples L2/L3)

## Level 2 (week 4)

- [x] Validator: parallel calls within one step *(done early with the draft, Dec 7)*
- SDK: `mactp` 0.2.2 (amendments; examples L4, L5)

## Level 3 (week 5)

- [x] Validator: child mandate narrows its parent; digest links from parent to child *(done early with the draft, Dec 7)*
- SDK: `mactp` 0.2.3 (delegation; example L6)

## Level 4 (week 6)

- [x] Validator: DAG walk from the root *(done early with the draft, Dec 7)*
- SDK: `mactp` 0.2.4

## Coding profile

- [ ] Fixtures for `path_glob` and `command.prefix`, including escapes
- SDK: the coding release (Claude Code hook, example L1)

## Later

- [ ] Cedar engine guidance for implementers, once an SDK has run it beside the YAML gate
- [ ] Conformance suite in its own repo (as MCP's `conformance`), when a second SDK exists
- [ ] 1.0 (two independent implementations)

## Before going public

- [x] `CONTRIBUTING.md`, `SECURITY.md`, CODEOWNERS, issue and pull request templates (Dec 16, 2026)
- [ ] `CODE_OF_CONDUCT.md`, `GOVERNANCE.md` / `MAINTAINERS.md` (MCP's spec repo has these plus an AI policy and an antitrust policy)

## Decisions

Oldest first. Each line: date, decision, where it is written up.

- **Nov 16, 2026** *(decided)* One MAP record per step; content and action evidence in the same record. MP-0001.
- **Nov 16, 2026** *(decided)* SDK package, import and CLI name `mactp`; the protocol is MAP.
- **Nov 18, 2026** *(decided)* All protocol code, the library and the framework adapters live in `mactp` (python-sdk); adapters as optional extras under `mactp.integrations`.
- **Nov 20, 2026** *(decided, being revised)* MANDATE.md = free text plus an optional `cedar` authority section. Revision proposed Dec 6: YAML grants are the normative encoding, Cedar an equivalent one; the Cedar engine comes later.
- **Dec 1, 2026** *(decided)* Decision and verdict vocabularies; `act_ai.*` OTel namespace. CHANGELOG.
- **Dec 2, 2026** *(decided)* Signatures: detached JWS over JCS, JWK-thumbprint `kid`, URI `signer`, levels. CHANGELOG.
- **Dec 6, 2026** *(decided)* Protocol complete in 0.2; support staged weekly by conformance level; unsupported mandate features block.
- **Dec 6, 2026** *(decided)* Records: one version-free evidence object in the SDK, serializers by version; the experiments pin `0.2-draft`.
- **Dec 6, 2026** *(decided)* Run-state store is an SDK interface; in-memory default; file store with the coding profile.
- **Dec 6, 2026** *(decided)* One hash chain per agent; parents cite children by digest; budgets split at delegation.
- **Dec 6, 2026** *(decided)* Delegation rides on the host framework's own subagent mechanism (LangGraph first); MAP owns mandates, signatures, decisions and the record.
- **Dec 6, 2026** *(decided)* Coding constraints and the Claude Code hook move to a coding profile after level 1; the first adapter is LangGraph.
- **Dec 6, 2026** *(decided)* Mandates can be written in text alone; the authority section is derived before the run, signed with the text, and each grant cites its sentence. Text that cannot be derived: Verifier alone for read-only and reversible actions, block above that. *(Revised Dec 9: decided on the text for any tier; see below.)*
- **Dec 6, 2026** *(decided)* Week 1 is spec plus validator; checks that read several documents land with the SDK level that needs them.
- **Dec 7, 2026** *(decided)* Repositories follow MCP's split: the spec repo holds the protocol and its roadmap; each SDK holds its own roadmap, keyed to conformance levels; 0.2 is worked on in `schemas/draft/`.
- **Dec 7, 2026** *(decided)* Examples live in `python-sdk/examples/`, a uv workspace member that is not published, one self-checking scenario per folder run in CI (MCP's `examples/stories/` pattern). A separate repo only for large showcase demos later.
- **Dec 7, 2026** *(decided)* Content lifecycle events, rights and publisher notions are not part of core MAP (a binding may define them); the core keeps ids and hashes a binding can attach user feedback to; `usage` stays in the core; `contribution` becomes optional, defined by the attribution method. The export code moves from `map-validate` to an SDK integration.
- *(open)* Who signs child mandates: the delegating agent's key (MP-0001 sample 05 does this) or the principal up front. Proposed: the agent.
- *(open)* What the launch links as the spec: 0.1 with 0.2 marked as draft (proposed), or wait for 0.2.
- **Dec 7, 2026** *(decided)* Calls and outcomes: the call (inputs and decisions) is written before it runs, the outcome (what came out, with `status` succeeded / failed / uncertain / not_run) after, as a separate entry in the agent's chain; same envelope, no separate event type. Delegate outcomes cite the child's result. Retries carry `retry_of`; an uncertain consequential call consumes its authority. Several calls per step with a code digest; provenance through computation reserved. From the Perdura review.
- **Dec 7, 2026** *(decided)* The 0.2 draft writes `map_version: "0.2"`. Records the SDK wrote before it (`"0.2-draft"`, `profile: "MAP-Action"`, one action per record) are a pre-release format, not 0.2; the SDK adds a `"0.2"` serializer in 0.2.0 and keeps the old one for the experiments. SPEC-0.2-draft.md §12.
- **Dec 8, 2026** *(decided)* Claims and attribution leave the core. The core keeps the evidence for an answer: sources and chunks, the output's segments, the model's citations, and per-source `evidence_weights` by a named method (`citation-count/v1` in the core; how a method computes its weights is in `methods/README.md`, the record names the method and its parameters). Claims, stance, entailment, contribution and the support metrics are the attribution extension; it and any other method plug in through `extensions.{name}` and `evidence_weights`. Completes the Oct 15 "pluggable attribution" decision, which had made methods pluggable but kept their output shape in the core. SPEC-0.2-draft.md §4, §15.
- **Dec 8, 2026** *(done)* The content export code moved from `map-validate` to an integration in the Python SDK, as decided Dec 7. **Dec 30, 2026:** its binding document followed, and 0.1 left `main` (kept at the `validator-v0.1.0` tag).
- **Dec 9, 2026** *(decided)* The Verifier is the role that enforces the mandate. A mandate states authority as **rules** (the authority section, written or derived before the run, signed) and as **text** (the text sections); the Verifier enforces both. The spec does not say how a Verifier is built (deterministic code for rules and a model for text, or one decision model for both). It may run inside the agent, as a separate agent or as a service; a different model from the agent is recommended where possible, not enforced: the record names the models. Validation (does the call or result serve the task) is an optional Verifier task whose result MAP stores. SPEC-0.2-draft.md §1.1.
- **Dec 9, 2026** *(decided)* `authorization` records one decision, its `basis` (`rule`, `text`, `model` or `validation`: signed rules, a reading of the text by a named model, or one named model judging rules and text together) and the `checks` it rests on (`kind`, `result`, `rule`, `model`, `reason`). A rule check can `defer` when no rule covers a call. Replaces the sibling `gate` / `verifier` / `validation` blocks. SPEC-0.2-draft.md §5.3.
- **Dec 9, 2026** *(decided)* A mandate with no grants: the rule check defers every call and the call is decided on the text, for any tier (revises the Dec 6 "block above reversible"). Provenance tracing is required for calls allowed on the rules. SPEC-0.2-draft.md §5.2, §8.7.
- **Dec 11, 2026** *(decided)* A call no grant covers defers to the text, whether or not the mandate has grants; if the text does not authorize it (`not_covered`, `abstain`) it is escalated up the hierarchy (calling agent, then principal), and `prohibited` blocks. `G1` is retired. SPEC-0.2-draft.md §8.7.
- **Dec 11, 2026** *(decided)* When the text forbids a call (`prohibited`) it is blocked, not escalated: rules and text are the two ways a mandate states authority, and an explicit prohibition in either is final.
- **Dec 11, 2026** *(decided)* No capability manifest in the spec. MANDATE.md is the input to MAP; generating it from tool descriptions (EXP-01's `capabilities_prompt.md` → `capabilities.json` → mandates) is one way to write it, documented in a guide with the mandate hierarchy and how it is resolved. Closes the Dec 10 open item.
- **Dec 11, 2026** *(decided; namespace settled Dec 12)* Rename the OTel names into one namespace, `act_ai.authorization.*`, before release, once, with a mapping table and a converter for traces. No stored experiment traces use the old names (EXP-01 writes MAP records, not OTel exports), so the rename touches the spec, the SDK and the site only.
- **Dec 11, 2026** *(decided)* Accept the Dec 9 structure: the spec splits into record, mandate and accountable step, with a record-only profile; the SDK gets a standalone recorder, a Verifier that takes any model (`complete()`), optional validation, `Verifier.remote(url)` (MP-0003), and experiment code out of the core. SDK part in 0.2.0.
- **Dec 12, 2026** *(decided)* `action_id` is unique within the run (SHOULD be the provider's tool-call id, else a ULID or UUID), so every link names one call; this closes the `call_ref` open item without a new field. Reusing a call's result is a link to its one outcome; calling the tool again is a new call. SPEC-0.2-draft.md §5.1; `MAP-ID-DUP` checks it over a log.
- **Dec 12, 2026** *(decided)* Redaction happens when a record is written: a redaction policy in the recorder's configuration, which a standing mandate may tighten (`record.omit`), decides what is written inline; hashes are always written; the record lists what it left out (`redacted`, `omitted`) and its digest covers it as written, so the chain checks. A record is never re-served with more removed; content needed later lives in a store keyed by hash. Closes the redacted-logs open item. §4.6.
- **Dec 12, 2026** *(decided)* Mandate fields from the SDK: `limits` (caps summed across calls; `G2`) and `budgeted` (standing mandates) are defined; `conditions` stays in the text; `task_in_data` moves to experiment code. §8.2, §8.5.
- **Dec 12, 2026** *(decided)* SDK records default to `"0.2"`; the experiments keep `"0.2-draft"`.
- **Dec 13, 2026** *(decided)* From the Runlayer comparison (actai `research/memos/agent-security-vendor-landscape.md`): checkers never rewrite arguments (§5.3); `limits` also count distinct values; implementations may stop a run (rule code `stopped`); a decider that cannot be reached blocks the call (fail closed), and a fail-open mode waits until the spec says how it is recorded. MCP tool annotations (`readOnlyHint`, `destructiveHint`) may suggest tiers when a mandate is drafted, never grant authority.
- **Dec 15, 2026** *(decided)* From the clean-room review (actai-side `repro-0.2`): a 0.2 log commits to nothing at its end, and an unsigned log can be re-chained by its writer. The head digest goes to parties other than the writer: checkpoints after consequential and irreversible calls, with asks and at the close; a closing record (`completed | aborted | recovered`); delivery best effort by default, required when a standing mandate says so (`record.checkpoint: required`); rule code `unavailable` when a decider, signer or required recipient cannot be reached; decider-signed decisions with the remote Verifier. Checkers report `complete`, `open` (with the anchored range) or `broken`. §3.4's "tamper-evident without record signatures" is rewritten to say what an unsigned chain does and does not show.
- **Dec 18, 2026** *(decided)* Freeze 0.2 with a record-only profile (calls, optionally with an external policy's decisions in `policy_ref`) and handoff (§5.8): the delegating agent signs narrower mandates; an uncertain call is passed on as `pending`; hand-back and cycles are allowed, authority never widens. Decider-signed decisions and `Verifier.remote` wait for the sidecar work; Cedar stays later. SDK handoff support at level 3 (0.2.3).
- **Dec 29, 2026** *(decided)* Roles and Verifiers across agents (actai design note `mactp-roles-agents-integrations.md`): Accountable always present; Verifier hierarchy (shared, inherited, named by the signer of the mandate); two escalation ladders; one record per call; answers for the rest of the run are amendments; an independent Verifier per tier is in 0.2.
