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
| 0.1: content records | SPEC.md 0.1 | 0.1 schemas and checks | — |
| 0.2: protocol complete (week 1) | Record, MANDATE.md, authority chain, DAG, conformance | 0.2 schemas, single-document checks | — |
| Level 1 (weeks 2–3) | — | Per-agent hash chain over a log | `mactp` 0.2.0, 0.2.1 |
| Level 2 (week 4) | — | Parallel calls within one step | 0.2.2 |
| Level 3 (week 5) | — | Child narrows parent; parent-to-child digest links | 0.2.3 |
| Level 4 (week 6) | — | Root-to-leaves DAG walk | 0.2.4 |
| Coding profile | Constraint kinds already in 0.2 | Fixtures | Coding release |

## 0.1: content records (current)

- [x] SPEC.md 0.1: one record per model output, segments, sources, chunks, evidence, three attribution levels
- [x] JSON Schemas, `map-validate`, valid and invalid fixtures, SPUR Content Telemetry view
- [x] OpenTelemetry attributes in `act_ai.*` (Dec 1), OTel review applied (Dec 2)
- [x] MP-0001 samples for the one-record draft (`proposals/mp-0001/samples/`, 01–05)
- [ ] README rewrite (example record, assumptions table, repository family table are stale)
- [ ] Spec site live at modelaccountabilityprotocol.io, or `/protocol` pointed elsewhere, before the Dec 14 launch. Proposed: link 0.1 and mark 0.2 as the draft in progress.

## 0.2: protocol complete (week 1)

Everything below is written into the spec in this milestone, including features whose support comes later.

**Where the draft lives**

- [ ] Work on 0.2 in `schemas/draft/` and a draft spec, as MCP does with `schema/draft/`; `proposals/` keeps the discussion (MP-0001 and later), not the working schema. At release, `draft` becomes `schemas/0.2/`.

**Spec**

- [ ] Promote MP-0001 into SPEC.md 0.2: one record per step, `actions[]` with `authorization`, `sources` with `call_ref {record_id, digest, action_id}`, ULID `record_id`, `issued_at`
- [ ] Step identity, present from level 1 with defaults: `step.run_id`, `step.agent.agent_id`, `step.agent.role`, `step.seq`, `step.prev`
- [ ] Action fields: `kind` (`tool | delegate`), `delegate.agent_id`, `delegate.mandate_ref`, `tool_call_id`, `enforcement_point` (`in_process | hook | gateway | proxy`), `embodiment` (`role | agent | service`)
- [ ] Decision vocabulary (from Dec 1): engine `allow | block | ask | escalate`; Verifier `authorized | prohibited | not_covered | abstain`; validation `pass | fail | abstain`; `resolution`, `resolved_by` (`agent | principal`)
- [ ] When an action record is issued and how its result is recorded: one record, or a decision before execution and a settlement after, joined by `action.action_id`; whether outcomes gain `uncertain` *(open: see decisions)*
- [ ] Chain and DAG: one hash chain per agent (`next`); link types `invokes`, `result`, `data`, `next`; parents cite children by digest; verification starts at the root
- [ ] MANDATE.md format: front matter plus text sections (Objective, Permitted, Prohibited, Requires approval, Acceptance test); levels (enterprise, project, user, task) that only narrow; risk tiers; critical arguments; forbid and ask lists; grants and constraints
- [ ] Text-first mandates: the derived authority section, generated before the run and signed with the text; each derived grant cites its source sentence; a small grammar of fixed phrasings read without a model; text that cannot be derived is the Verifier's rubric
- [ ] Mandate with no grants: the Verifier alone may allow read-only and reversible actions (recorded as Verifier only); consequential and irreversible actions are blocked
- [ ] Which mandate text can vouch for a value (objective, acceptance test, explicit `equals` / `one_of` values) and which never can (Permitted, Prohibited lines)
- [ ] Constraint kinds: `equals`, `one_of`, `max`, `from`; defined now, supported in the coding profile: `path_glob`, `command.prefix` (with the rules for `..`, symlinks and compound commands)
- [ ] Signatures (from Dec 2): detached JWS over JCS, `kid` = JWK thumbprint, `signer` URI, levels 0–3, `delegated` header
- [ ] Authority chain: child mandates signed by the delegating agent; narrowing rules (tools subset, constraints at least as strict, call budget within what the parent has left, data sources subset, prohibitions superset); an action is allowed only if every mandate in the chain allows it
- [ ] Amendments: signed by the principal only, `parent_ref` = the current task mandate, may widen within the standing mandate; an approval is a proposal, not an amendment
- [ ] Escalation: `escalate` passes up the chain to the first caller whose mandate covers the action, then to the principal; `ask` goes straight to the principal
- [ ] Budgets split at delegation, so parallel branches share no counter
- [ ] Conformance levels 1–4 and the unsupported-feature rule
- [ ] Versioning: one log holds one `map_version`; readers may ignore unknown record fields; mandates are must-understand
- [ ] Cedar as an equivalent encoding of the authority section (YAML is normative) *(open: see decisions)*
- [ ] OTel: fields above mapped to `act_ai.*` where needed (`act_ai.mandate.granted_ref` exists)

**Validator and fixtures**

- [ ] JSON Schemas for the 0.2 record and for mandates (both parts)
- [ ] Valid and invalid fixtures for every feature, per conformance level, including multi-agent bundles built from MP-0001 samples 04 and 05. SDKs copy these at a pinned commit and run them as their conformance tests.
- [ ] Fixtures for the fixed phrasings: sentence in, expected grants out
- [ ] Single-document checks for every feature: schema, required fields, vocabularies, hash forms, derived grants cite a sentence

## Level 1 (weeks 2–3)

- [ ] Validator: per-agent hash chain check over a log
- SDK: `mactp` 0.2.0 (core, CLI) and 0.2.1 (LangGraph, examples L2/L3)

## Level 2 (week 4)

- [ ] Validator: parallel calls within one step
- SDK: `mactp` 0.2.2 (amendments; examples L4, L5)

## Level 3 (week 5)

- [ ] Validator: child mandate narrows its parent; digest links from parent to child
- SDK: `mactp` 0.2.3 (delegation; example L6)

## Level 4 (week 6)

- [ ] Validator: DAG walk from the root
- SDK: `mactp` 0.2.4

## Coding profile

- [ ] Fixtures for `path_glob` and `command.prefix`, including escapes
- SDK: the coding release (Claude Code hook, example L1)

## Later

- [ ] Cedar engine guidance for implementers, once an SDK has run it beside the YAML gate
- [ ] Conformance suite in its own repo (as MCP's `conformance`), when a second SDK exists
- [ ] 1.0 (two independent implementations)

## Before going public

- [ ] `CONTRIBUTING.md`, `SECURITY.md`, `CODE_OF_CONDUCT.md`, `GOVERNANCE.md` / `MAINTAINERS.md` (MCP's spec repo has these plus an AI policy and an antitrust policy)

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
- **Dec 6, 2026** *(decided)* Mandates can be written in text alone; the authority section is derived before the run, signed with the text, and each grant cites its sentence. Text that cannot be derived: Verifier alone for read-only and reversible actions, block above that.
- **Dec 6, 2026** *(decided)* Week 1 is spec plus validator; checks that read several documents land with the SDK level that needs them.
- **Dec 7, 2026** *(decided)* Repositories follow MCP's split: the spec repo holds the protocol and its roadmap; each SDK holds its own roadmap, keyed to conformance levels; 0.2 is worked on in `schemas/draft/`.
- **Dec 7, 2026** *(decided)* Examples live in `python-sdk/examples/`, a uv workspace member that is not published, one self-checking scenario per folder run in CI (MCP's `examples/stories/` pattern). A separate repo only for large showcase demos later.
- *(open)* Who signs child mandates: the delegating agent's key (MP-0001 sample 05 does this) or the principal up front. Proposed: the agent.
- *(open)* What the launch links as the spec: 0.1 with 0.2 marked as draft (proposed), or wait for 0.2.
- *(open, before 0.2 freezes)* Two-phase action record (decision before execution, settlement after) and an `uncertain` outcome, so a crash between a decision and its effect is visible; and whether an uncertain consequential action consumes its authority. Raised Dec 7 from the Perdura review.
