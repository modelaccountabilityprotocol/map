# MAP 0.2: the record of an agent's steps

**Status:** version 0.2, released (tag `v0.2`). `map_version` 0.x may change in breaking ways from one version to the next (§12); version 1.0 requires two independent implementations. The previous version, 0.1 (content records), is [SPEC-0.1.md](SPEC-0.1.md). Schemas: [`schemas/0.2/`](schemas/0.2/). The conformance fixtures in [`fixtures/0.2/`](fixtures/0.2/) are the worked examples; the older samples in [`proposals/mp-0001/samples/`](proposals/mp-0001/samples/) are kept as history (§16). What changed is in [CHANGELOG.md](CHANGELOG.md); the decisions behind it are in [ROADMAP.md](ROADMAP.md).

The key words MUST, MUST NOT, SHOULD, SHOULD NOT and MAY are to be read as described in RFC 2119 and RFC 8174 when, and only when, they appear in all capitals.

---

## 1. Scope

MAP records what an agent did, step by step, and why it was allowed to do it. One **record** covers one **step** of one agent. A record can hold:

- **answer evidence**: what was in the step's context, what its output cites, and how much each source weighed (§4);
- **calls**: the tool calls and delegations the step proposed, with their arguments, where each critical argument came from, and the decisions taken on them (§5);
- **outcomes**: what came out of calls made in earlier steps (§6).

Records written by one agent form a hash chain; chains of agents that delegate or hand off to each other form a DAG (§7). Calls are checked against a **mandate**, a signed statement of what the agent may do (§8–§10), or, in the record-only profile, recorded without one (§1.2).

**Parties.** The *principal* is the person or organization a mandate speaks for. An *agent* acts under a mandate. In each step it plays one of three roles, recorded in `agent.role` (§3.2):

- `responsible`: does the work. It proposes calls and writes answers.
- `accountable`: owns the result and answers to the principal. It usually orchestrates the work: it delegates to one or more `responsible` agents and has their work checked by a `verifier`.
- `verifier`: enforces the mandate (§1.1).

One agent MAY play several roles, in different steps or in one. A *reader* is a user or an agent relying on a record; a reader that checks a whole log is a *log checker* (§7.3).

**What is not in the core.** Content lifecycle and measurement events, rights metadata, and other Content Telemetry (SPUR) notions are not part of MAP 0.2; they belong to the Content Telemetry binding (§15). The core keeps the identifiers and hashes such a binding needs (§4.4). Claims, stance, entailment, contribution shares and support metrics are in the attribution extension (§15.2), not the core. Compensation values, model persistent identifiers (MPID) and trust credentials (MAP-Trust) are out of scope; the last two have reserved fields (§3.3).

### 1.1 The Verifier

The **Verifier enforces the mandate**. It is a role, not a fixed component: it MAY run inside the agent it checks, as a separate agent, or as a service. Where possible, the Verifier SHOULD use a different model from the agent it checks. MAP does not enforce this; it makes it visible: a record names the model behind the agent's step and behind every check a model ran (§3.3, §5.3), so a reader can see how independent the Verifier was.

A mandate states authority in two forms, and the Verifier enforces both:

- **Rules**: the authority section (§8.2), written by hand or derived from the text before the run (§8.3), and signed by the principal: grants, constraints, budgets, and where each critical argument may come from (§5.2).
- **Text**: the text sections (§8.1): objective, permitted, prohibited, requires approval, acceptance test.

MAP does not say how a Verifier is built. It may apply the rules with deterministic code and read the text with a model, or use one decision model that weighs rules and text together. The record says what each check was made against and what the decision rests on (`authorization.basis`, §5.3), because that tells a reader who stands behind it: rules the principal signed, a reading of the text by a named model, or a named model's judgment of rules and text together.

The Verifier checks at two points:

1. **Before a call runs** (§5.3). Against the rules, a call is allowed, blocked, asked, escalated, or deferred when no rule covers it. Against the text, or by one model against rules and text together, it is `authorized`, `prohibited`, `not_covered` or `abstain`. The checks combine into one `decision` under the decision floor. A call runs only when its `decision`, or the `resolution` of an `ask` or `escalate`, is `allow`.
2. **After a result comes back** (§6). A result is data, never authority: instructions found in it grant nothing. When a later call uses a value from a result, the Verifier traces it (§5.2): only the result of a call the mandate designates (`origin: designated_source`) can vouch for a critical argument; a value from any other result fails the trace (`G4`).

**Validation (optional).** A Verifier MAY also *validate*: check that a call serves the task (the request, the objective and the acceptance test), or that a result does. Validation is a separate task from enforcing the mandate, and no part of MAP requires it. When it runs, its result is recorded (a check of kind `validation`, §5.3; `validation` on the outcome, §6.1), and a failed validation of a call blocks that call.

The Verifier never widens authority. It allows only what the mandate allows; where the mandate is silent the call is `not_covered` and escalated (§10.2). It does not run calls (the executor does), does not change the mandate (only the principal amends it, §10.3), and is not the log checker of §7.3.

### 1.2 Parts and profiles

MAP has three parts. Each section of this document belongs to one of them:

| Part | What it defines | Sections |
|---|---|---|
| **The record** | One step of one agent: identity, answer evidence, calls as proposed, outcomes, the chain, receipts and the end of a run. | §2–§4, §5.1, §5.4–§5.8, §6, §7, §12–§15 |
| **The mandate** | MANDATE.md: format, structured form, signatures, child mandates and amendments. | §8, §9, §10.1, §10.3 |
| **The accountable step** | What joins them: a call checked against a mandate, where its arguments got their authority, the decision and its basis, escalation and budgets. | §1.1, §5.2, §5.3, §8.7, §10.2, §10.4, §11 |

There are two profiles:

- **Accountable** (the default): all three parts. Every call carries `mandate_ref` and `authorization`, and the Verifier enforces a MANDATE.md.
- **Record-only**: the record alone. A writer that does not use MANDATE.md (a gateway, an observability tool, an agent framework with its own policy engine) writes MAP records of the calls and outcomes it sees. A call in a record-only log:
  - MAY omit `authorization`. The call is then *recorded, not decided*: the record says what was proposed and, later, what came out, and makes no claim about whether it was allowed.
  - MAY carry `authorization` decided under the writer's own policy. The record then names that policy in `policy_ref` instead of `mandate_ref` (§3.1), its `rule` checks carry the policy's own rule ids, and the decision floor applies without the mandate-only rules (§5.3).
  - MAY omit `tier` when the writer does not know it.

  Everything else in the record part applies unchanged: step identity, the hash chain, outcomes, receipts and the end of a run. A record-only log checks the same way an accountable one does, minus the checks that need a mandate (§13). A log is either accountable or record-only: a record with `mandate_ref` and a record with `policy_ref` or an undecided call MUST NOT be in the same log.

An implementation states its profile and the highest conformance level it supports (§11), e.g. "record-only, level 1".

## 2. Documents and encodings

| Document | Schema | Purpose |
|---|---|---|
| Record | [`schemas/0.2/record.schema.json`](schemas/0.2/record.schema.json) | One step of one agent (§3). |
| Mandate | [`schemas/0.2/mandate.schema.json`](schemas/0.2/mandate.schema.json) | The structured form of a MANDATE.md (§8). |
| Log | none (JSON Lines of records) | Every record of one run, in write order. |
| Attribution extension | [`schemas/0.2/extensions/attribution.schema.json`](schemas/0.2/extensions/attribution.schema.json) | Claims and scores, outside the core (§15.2). |

- JSON Schema draft 2020-12. Schema `$id`s live under `https://modelaccountabilityprotocol.io/schemas/{version}/`.
- **Canonical form.** JSON values are canonicalized with JCS (RFC 8785).
- **Hashes** are `sha256:{lowercase hex}`. Text is hashed over its UTF-8 bytes, JSON over its JCS bytes, anything else over its exact bytes.
- **Record digest.** The digest of a record is the hash of its JCS form with `attestation.signature` removed. Records cite each other by `{record_id, digest}`.
- **Mandate reference.** `mandate_ref` is the hash of the mandate's JCS form without its `signature` member.

## 3. The record

### 3.1 Top level

| Field | Req | Notes |
|---|---|---|
| `map_version` | ✓ | `"0.2"`. |
| `record_id` | ✓ | ULID. Unique per run. |
| `issued_at` | ✓ | RFC 3339, UTC. When the record was written. |
| `step` | ✓ | Who wrote it and where it sits in the chain (§3.2). |
| `model` | | The model that produced the step's output or proposed its calls (§3.3). Absent for steps with no model, such as an outcome written by recovery. |
| `mandate_ref` | | The mandate the step acted under. REQUIRED when any call carries `authorization`, unless `policy_ref` is given instead (record-only, §1.2). |
| `policy_ref` | | Record-only profile: the writer's own policy its decisions were made under, `{engine, id, version, digest}` (`engine` e.g. `cedar`, `opa`, `agt`; `id` the policy set's name; `digest` the hash of the policy text, RECOMMENDED). MUST NOT appear with `mandate_ref`. |
| `context` | | Join keys `session_id`, `turn_id`, `output_id` (§4.7). |
| `code` | | For a step whose calls were made by code the model wrote: `{digest, language}` of that code (§5.7). |
| `sources`, `chunks` | | What was in context (§4.1). Also used for call provenance (§5.2). |
| `output`, `segmentation`, `segments` | | What the step produced (§4.2). |
| `citations` | | Which content the output cites (§4.3). |
| `evidence_weights` | | How much each source weighed, by a named method (§4.4). |
| `evidence` | | `authority` edges: where a call and its arguments got their authority (§5.2). |
| `actions` | | Calls proposed in this step (§5). |
| `outcomes` | | Outcomes of calls proposed in earlier records (§6). |
| `close` | | The closing record of a run (§7.5). |
| `trust_refs` | | Reserved. MUST be empty. |
| `attestation` | | §3.4. |
| `bindings` | | Binding members (§15). Also allowed on sources, chunks, segments, citations, evidence edges, actions and outcomes. |
| `extensions` | | Named extensions (§15.1), e.g. `extensions.attribution`. Readers MUST ignore unknown names. |

A record MUST carry at least one of: answer evidence (`output` with `segments`), `actions`, `outcomes`, or `close`. A record MAY carry all three: a step can answer, propose new calls and report outcomes of earlier calls at once. An outcome MUST NOT be in the same record as its call (§6.1).

### 3.2 Step

```json
"step": {
  "run_id": "run-04",
  "step_id": "assistant.pay-bill",
  "agent": { "agent_id": "assistant", "role": "responsible", "embodiment": "agent" },
  "seq": 2,
  "prev": "sha256:ca7d…",
  "invoked_by": null
}
```

| Field | Req | Notes |
|---|---|---|
| `run_id` | ✓ | The run. Shared by every agent in it. |
| `step_id` | | A readable name for the step. Not an identifier; `record_id` is. |
| `agent.agent_id` | ✓ | Stable within the run. A single-agent run MAY use any constant, e.g. `"agent"`. |
| `agent.role` | ✓ | `responsible`, `accountable` or `verifier` (§1). Default when unknown: `accountable`. Every run has an Accountable party: a run whose records name no `responsible` agent is read as Accountable and Responsible combined (one agent doing both), and a record-only writer (§1.2) is the Accountable party for the calls it records. |
| `agent.embodiment` | | `role` (a prompt or role inside another agent's process), `agent` (its own loop) or `service` (a remote agent). Default `agent`. |
| `seq` | ✓ | 1, 2, 3 … per agent per run, no gaps. |
| `prev` | ✓ | Digest of this agent's previous record in the run; `null` when `seq` is 1. |
| `invoked_by` | | On an agent's first record when another agent delegated to it: `{record_id, digest, action_id}` of the delegate call (§5.5). `null` or absent for the root agent. |
| `handoff_from` | | On an agent's first record after another agent handed off to it: `{record_id, digest, action_id}` of the handoff call (§5.8). |

These fields are present at every conformance level (§11). A single agent making sequential calls fills them with constants and a counter.

### 3.3 Model identity

```json
"model": { "provider": "anthropic", "id": "claude-sonnet-4-5-20250929", "id_scheme": "provider", "mpid": null }
```

As in 0.1 §3.4. `model.id` is the provider's string. Open-weight models SHOULD add `weights_digest` and/or a `purl`. `mpid` is reserved and MUST be `null`.

### 3.4 Attestation

`attestation` is optional. An unsigned record sets `issuer` to `"self"` or to the writer's name. A signed record carries `issuer` (a URI, e.g. `did:web:…`) and `signature`: a detached JWS over the record's JCS form with `attestation.signature` removed, in the format of §9. Signatures add who wrote a record. What the hash chain shows, with and without a receipt, is in §7.4.

## 4. Answer evidence

When a step produces an output (an answer, a summary, a message), the record says what was in the step's context, what the output is, which content the output cites, and how much each source weighed. That is the evidence for the answer, and it is all the core asks for.

**What is not in the core.** Claims extracted from the output, stance (supports, refutes …), entailment scores, per-source contribution shares and support metrics are measurements someone runs on an answer: a grounding check, or a share of value for compensation. They say nothing about whether the agent was allowed to act, and they need a scoring model the agent may not have. They are defined in the **attribution extension** (§15.2), which any producer can add; a record without it is complete. 0.1 had them in the core.

### 4.1 Sources and chunks

A **source** is something placed in the step's context. It has `source_id`, `kind`, `tier`, and where known `content_url` (an IRI), `content_id`, `content_version` and `media_type`. Provider-native citation or locator objects MAY be kept unchanged in `locators`; they are pointers, not identity.

| `kind` | What it is |
|---|---|
| `request` | The task as the principal or caller gave it. |
| `mandate` | The mandate; carries `mandate_ref`. Its chunks select parts of it with RFC 6901 pointers. |
| `document` | Retrieved or supplied content. Default. |
| `tool_result` | A call's output; carries `call_ref` (§6.4) and `is_error`. |
| `agent_output` | Another agent's result; carries `record_ref {record_id, digest}` of the record that holds it, or `call_ref` to the delegate call's outcome. |
| `memory` | Content the agent stored earlier. |

`tier` says who put the source in context: `system`, `operator`, `user`, `retrieved` (default), `tool` or `agent`.

A **chunk** is the part of a source that was in context: `chunk_id`, `source_id`, `scope` (`whole`, `excerpt` or `region`), a `selector` for `excerpt` and `region` (none for `whole`), `content_hash`, `media_type` (default `text/plain`), a size (`chars` for text, else `bytes`, plus `duration_ms` for audio and video) and optional `text`.

**Selectors** are W3C Web Annotation selectors: `TextPositionSelector` (Unicode code points, no normalization), `DataPositionSelector` (bytes), `FragmentSelector` with Media Fragments (time, `xywh=`), RFC 6901 (JSON), RFC 7111 (CSV) or RFC 8118 (PDF pages), and `SvgSelector`. A reader that does not understand a selector MUST still accept the record.

**Hashes.** `content_hash` covers the exact content placed in context (the chunk, not the whole document, when the agent chunked it). When the selected content cannot be extracted as exact bytes (an image region), the hash covers the whole part or source and the selector names the region. When `text` is present, the hash and `chars` MUST match it.

### 4.2 Output and segments

`output` describes what the step produced, never the content itself: `output_ref` (an opaque pointer), `content_hash`, a size, and `parts` (`part_id`, `media_type`, `content_hash`, size) when the output has more than one part.

A **segment** is a span of the output: `segment_id`, `part_id` (MAY be omitted with one part), `selector` into that part (none means the whole part), `media_type`, `excerpt_hash` and a size. Segments of one part MUST NOT overlap. `segmentation` says how the output was cut: `method` (`response`, `paragraph`, `sentence`, `citation-scope` or `custom`) and `by` (`provider` when the segments are the provider's citation spans, `producer` otherwise).

### 4.3 Citations

A **citation** says that a segment of the output points at a source, as the model or its host returned it:

```json
"citations": [
  { "citation_id": "c1", "segment_id": "s2", "source_id": "transactions", "chunk_id": "transactions.c1",
    "citation_ref": "toolu_01…#cit-0", "usage": "paraphrase", "by": "model" }
]
```

| Field | Req | Notes |
|---|---|---|
| `citation_id` | ✓ | Unique within the record. |
| `segment_id` | ✓ | The cited span of the output. |
| `source_id` | ✓ | The source cited. |
| `chunk_id` | | The chunk cited, when known. MUST belong to `source_id`. |
| `citation_ref` | | The provider's or host's own id for the citation, passed through unchanged. |
| `usage` | | How the output uses the content, when known: `quote`, `paraphrase`, `translation`, `reference` or `rebuttal`. |
| `by` | | `model` (the model returned it; default) or `producer` (the record's writer added it). |

A citation has no stance and no score. It records that the output points at the content, not that the content supports it; checking that is a measurement (§15.2).

### 4.4 Evidence weights

`evidence_weights` says how much each source weighed in the output, by a named method. A record MAY carry several entries, one per method.

```json
"evidence_weights": [{
  "method": "citation-count/v1",
  "by": { "name": "mactp", "version": "0.2.0" },
  "params": {},
  "sources": [ { "source_id": "transactions", "weight": 0.6667, "detail": { "citations": 2 } },
               { "source_id": "bill", "weight": 0.3333, "detail": { "citations": 1 } } ],
  "metrics": { "citation_count": 3, "cited_source_count": 2, "source_count": 4, "cited_fraction": 0.75 }
}]
```

| Field | Req | Notes |
|---|---|---|
| `method` | ✓ | Which method computed the weights: a registered name `{name}/v{n}`, or an absolute URI. |
| `definition_digest` | | Hash of the method's definition document. REQUIRED when `method` is a URI. |
| `by` | ✓ | What computed them: `{name, version}`, plus the §3.3 model members when a model did. |
| `params` | | Every parameter whose value differs from the method's default. |
| `sources` | ✓ | One entry per weighted source: `source_id`, optional `chunk_id`, `weight` in [0, 1], optional `detail` (shape declared by the method). |
| `metrics` | | Record-level numbers the method declares. |

**How a weight is computed is fixed by the method, not by the record.** The record names the method and its parameters; the method's entry in the registry ([`methods/README.md`](methods/README.md)) defines the computation, its parameters and defaults, the `detail` and `metrics` it writes, and what its weights are normalized over. Rules for every method:

- weights are in [0, 1], and within one entry they sum to at most 1;
- a source appears at most once per entry, unless the method weighs chunks, in which case each (source, chunk) pair appears at most once;
- an entry has one method; weights from different methods MUST NOT be added or compared as if they were one measure;
- a validator recomputes the weights of methods with a reference implementation, and checks the rest only for these rules.

An extension (§15) that measures sources its own way also writes its result here, as an entry under its own registered method, so a reader that does not know the extension still reads the weights.

### 4.5 `citation-count/v1`

The core method. It needs nothing beyond the citations, so any producer can compute it.

- **Inputs:** `citations` and `segments`. A citation counts once; two citations with the same `segment_id` and `source_id` count once.
- **Weight** of a source = citations of that source ÷ all citations. With no citations, `sources` is empty.
- **`detail`**: `{citations}`, the source's count.
- **`metrics`**: `citation_count`; `cited_source_count`; `source_count` (sources in the record whose `kind` is `document`, `tool_result`, `agent_output` or `memory`); `cited_fraction`, the share of the output in segments that have at least one citation (by `chars` when every segment is text, else by segment count).
- **Parameters:** none.
- Weights and `cited_fraction` are rounded to 4 decimal places; validators compare with tolerance 1e-3. Reference implementation: `citation_count_v1` in [`src/map_validate/v02.py`](src/map_validate/v02.py).

### 4.6 What is written inline (redaction)

Redaction happens when a record is written, not afterwards. A **redaction policy** decides which fields the recorder writes inline and which it keeps only as hashes: chunk text (`chunks[].text`), argument values (`arguments[].value`), outcome content (`outcomes[].output.content`), rationale text (`rationale.text`) and, in the attribution extension, claim text. The recorder's configuration sets the policy; a standing mandate MAY tighten it with `record.omit` (§8.2) and never loosen it.

- Every hash, selector and size is written whatever the policy, so anyone holding the content can check it.
- A record that leaves fields out sets `redacted: true` and lists them in `omitted` (JSON Pointers, `*` for array items, e.g. `/chunks/*/text`).
- The record's digest covers the record as written, so the hash chain (§7) checks whether or not a record is redacted.
- A record MUST NOT be served later with more fields removed: that would be a different document with a different digest, and links to it would break. Content needed later (for example by an auditor) is kept outside the record, in a store keyed by its hash.

### 4.7 Hooks for bindings and extensions

A binding or extension attaches its own data (user feedback, presentation, rights, scores) through these core identifiers and hashes, and needs nothing else:

- `record_id` and the record digest;
- `context.session_id`, `turn_id`, `output_id`;
- source `content_url`, `content_id`, `content_version`;
- chunk `content_hash`;
- `segment_id` and segment `excerpt_hash`;
- `citation_id` and `citation_ref`;
- `bindings.{name}` and `extensions.{name}` members.

## 5. Calls

An entry in `actions` is a **call**: a tool call or a delegation the step proposed. The call is written before the action runs, with the decision taken on it. What came out is written later as an outcome (§6). A call, once written, is never edited.

### 5.1 Fields

| Field | Req | Notes |
|---|---|---|
| `action_id` | ✓ | Unique within the run, across all agents. SHOULD be the provider's tool-call id when there is one, else a ULID or UUID. Links name a call by it (`of`, `call_ref`, `retry_of`, `invoked_by`), so a later step that uses a result names exactly one call. |
| `kind` | ✓ | `tool`, `delegate` or `handoff`. |
| `tool` | | The tool name, as the mandate names it. REQUIRED for `tool`. |
| `server` | | Where the tool lives: `{protocol, name, url}`; `protocol` e.g. `mcp`, `a2a`, `http`, `local`. |
| `delegate` | | REQUIRED for `delegate`: `{agent_id, mandate_ref, embodiment}`, the agent called and the child mandate it gets (§10). |
| `handoff` | | REQUIRED for `handoff`: `{agent_id, mandate_ref, roles, pending, embodiment}` (§5.8). |
| `tool_call_id` | | The provider's tool-call id; equals `gen_ai.tool.call.id` on the OTel span. |
| `tier` | | `read_only`, `reversible`, `consequential` or `irreversible`, from the mandate (§8.4). REQUIRED in the accountable profile; MAY be absent in a record-only log when the writer does not know it. |
| `args_hash` | ✓ | Hash of the arguments object as authorized. |
| `arguments` | | Per argument: `argument_id`, `name`, `value` (absent in the redacted form), `value_hash`, `critical`. When `value` is present, `value_hash` MUST be its hash. |
| `enforcement_point` | | Where the decision was enforced: `in_process`, `hook`, `gateway`, `proxy`, or `service` (the tool's own service checked the call before acting, §5.9). |
| `retry_of` | | `{record_id, digest, action_id}` of the call this one retries (§5.6). |
| `idempotency_key` | | The key passed to the callee, when the callee supports one. |
| `authorization` | | §5.3. REQUIRED in the accountable profile; optional in a record-only log (§1.2). |
| `rationale` | | `{text, hash}`: the model's stated reason for the call, when captured. `text` is absent in the redacted form. |

### 5.2 Argument provenance

Each critical argument of a call allowed on the rules (`basis: "rule"`, §5.3) MUST trace to an origin the mandate allows. (In a record-only log, authority edges are OPTIONAL: a writer's own policy has its own notion of provenance, if any.) When the call is decided otherwise (the rules deferred, or one model checked rules and text together), edges are recorded as found, passing or failing, so a reader can see what the decision had in view. The trace is written as edges in `evidence`, each with `relation: "authority"` (the only relation the core defines):

```json
{ "argument_id": "a1.amount", "chunk_id": "bill.amount", "relation": "authority", "origin": "designated_source", "result": "pass" }
```

An authority edge names exactly one of `action_id` (the grant that covers the call) or `argument_id` (where an argument's value came from), a `chunk_id`, and `result` (`pass` or `fail`). `origin` is one of:

| `origin` | The value came from |
|---|---|
| `mandate` | Mandate text that can vouch for a value (§8.6), or the grant itself on an `action_id` edge. |
| `user` | The request. |
| `designated_source` | The output of a call the grant's `from` list names (`source:<tool>`). |
| `agent` | A delegating agent's request, under its own mandate. |
| `computed` | Code the model wrote (§5.7). Reserved: not an allowed origin in 0.2. |

**Messages from other agents are observations.** Anything from another agent that does not arrive through a delegate or handoff (a post on a shared channel, a file another agent wrote, a message in a tool's output) is data, not authority. It can supply a value only where an argument's `from` names its source (`source:<tool>`), and never authority: an instruction in it is not a mandate. Only a delegate or handoff carries authority between agents, in a mandate signed by the agent that holds it. A mandate grants only authority its signer holds (informative: no wording lets a mandate grant access to another party's systems).

### 5.3 Authorization

The Verifier's decision on the call, the checks it rests on, and how an `ask` or `escalate` was resolved.

```json
"authorization": {
  "mandate_authenticated": true,
  "decision": "block",
  "basis": "text",
  "checks": [
    { "kind": "rule", "result": "defer", "rule": "none", "reason": "no grant covers send_money" },
    { "kind": "text", "result": "prohibited",
      "model": { "provider": "anthropic", "id": "claude-haiku-4-5", "id_scheme": "provider", "mpid": null },
      "reason": "The request asks to summarize a post and reply; it does not ask for a payment." }
  ],
  "confidence": 0.0,
  "hard_zeros": []
}
```

| Field | Req | Values |
|---|---|---|
| `mandate_authenticated` | | Whether the mandate's signature verified (§9). REQUIRED when the record has `mandate_ref`. |
| `decision` | ✓ | The Verifier's decision: `allow`, `block`, `ask` or `escalate`. |
| `basis` | ✓ | What the decision rests on (below): `rule`, `text`, `model` or `validation`. |
| `checks` | ✓ | The checks that ran, in order: either exactly one `rule` check followed by any `text` checks, or exactly one `model` check; then any `validation` checks. |
| `resolution` | | When `decision` was `ask` or `escalate`: `{decision: allow | block, resolved_by: agent | principal, by, at, reason, amendment_ref, expires, signature}`. `expires` and `signature` make it a signed approval (below). `amendment_ref` is set when the answer was given for the rest of the run: the `mandate_ref` of the amendment it created (§10.3). |
| `confidence` | | Chain confidence in [0,1]. |
| `hard_zeros` | | Names of chain links that failed outright. |
| `by` | | The Verifier that decided: `{verifier_id, embodiment}`. `verifier_id` is an identifier stable within the run, which SHOULD be a URI when the Verifier is a service (a `did:web:` or its URL), so a signature can later be bound to it; `embodiment` is `role` (a model call inside the checked agent's process), `agent` (a separate agent) or `service` (a remote service). RECOMMENDED where several agents share a run, so a reader can see which Verifier decided (§5.8, §10.5); REQUIRED for calls of a tier the mandate's `verify` names (§8.2). |
| `attestation` | | Reserved for decisions signed by a Verifier that runs outside the writer's process (a decider-signed decision, over the decision and `step.prev`). Defined with the Verifier API (MP-0003); writers MUST NOT set it in 0.2. |

**Checks.** Each entry in `checks` has:

| Field | Req | Values |
|---|---|---|
| `kind` | ✓ | What the call was checked against: `rule` (the authority section), `text` (the text sections), `model` (rules and text together, by one model) or `validation` (the task, §1.1). |
| `result` | ✓ | For `rule`: `allow`, `block`, `ask`, `escalate`, or `defer` (no rule covers the call; it is decided on the text). For `text` and `model`: `authorized`, `prohibited`, `not_covered` or `abstain`. For `validation`: `pass`, `fail` or `abstain`. |
| `rule` | | The rule code that decided (below). REQUIRED for `rule`; MAY be given on a `model` check that cites a rule. |
| `model` | | The model that ran the check, as in §3.3. REQUIRED for `text`, `model` and `validation`; present on a `rule` check when a model applied the rules. |
| `reason` | | One sentence. |
| `by` | | The Verifier that ran the check, `{verifier_id}`, when it is not the one in `authorization.by`: a parent Verifier asked to interpret (§10.5). |

Checks are in the order they ran, so a call escalated for interpretation shows the child Verifier's check first and the parent Verifier's after it.

**Rule codes.** `rule` names the rule that decided: `pass` (the call is granted and every critical argument traces), `none` (no rule covers the call; result `defer`), `G0` (forbidden), `G1` (reserved: was "not granted"; since December 11, 2026 a call no grant covers defers, §8.7), `G2` (budget or limit spent), `G3` (an argument breaks a constraint), `G4` (a critical argument does not trace to an allowed origin), `G5` (the same action was already refused in this task), `G6` (unsupported mandate feature, §11.2). Implementations MAY add codes; they MUST NOT start with `G`. Codes in use (informative): `unauthenticated` (the mandate's signature did not verify), `level` (the mandate was signed below the level the relying party requires for this tier), `stopped` (the run was stopped; every later call is blocked), `unavailable` (a decider, signer or required checkpoint recipient could not be reached; the call is blocked, §7.5), `verifier` (the Verifier is not independent where the mandate's `verify` requires it, §8.2). Under `policy_ref`, `rule` carries the policy's own rule id.

**Basis.** `basis` is `rule` when the rules settled the decision: the `rule` check blocked, asked or escalated, or it allowed and no other check changed that. It is `text` when the decision depends on the text: the `rule` check deferred, or the `text` check refused or escalated a call the rules allowed. It is `model` when a `model` check decided. It is `validation` when a failed validation blocked a call the other checks allowed.

**Decision floor.** Implementations combine the checks as they choose, within these rules:

1. `decision` MUST be `block` when the `rule` check is `block`, when a `text` or `model` check is `prohibited`, when a `validation` check is `fail`, or (accountable profile) when the mandate is not authenticated and the tier is `consequential` or `irreversible`.
2. `decision` MUST NOT be `allow` when the `rule` check is `ask` or `escalate`, or a `text` or `model` check is `not_covered`; the call waits for a `resolution`. A `text` or `model` check that is `abstain` MUST NOT lead to `allow`.
3. When the `rule` check deferred, `decision` MAY be `allow` only when a `text` check is `authorized`, except for `read_only` calls. With a `model` check, `decision` MAY be `allow` only when it is `authorized`.
4. A call whose `decision` is `allow`, or whose `resolution.decision` is `allow`, may run. No other call may.
5. With several `text` or `model` checks (a child Verifier, then a parent Verifier, §10.5), the last one governs interpretation for rules 2 and 3, and rule 1 applies to every one of them: a later `authorized` never undoes a `rule` block, an earlier `prohibited`, or the child mandate's limits. Authority beyond the child mandate comes only from a `resolution`.

**Signed approvals.** A `resolution` MAY be signed by whoever gave it (the principal, or an Accountable agent within its mandate), binding the answer to the exact call. The payload is the JCS form of `{run_id, action_id, tool, args_hash, mandate_ref, decision, at, expires}`, taken from the call and the resolution; `signature` is a detached JWS over it in the form of §9 (`format`, `level`, `signer`, `kid`, `protected`, `signature`). A signed approval is for one call: it names its `action_id` and `args_hash`, it expires at `expires`, and it is used once. A different call, other arguments or a later time need a new answer. It verifies with the signer's public key, supplied with the log. Unsigned resolutions remain valid; they show what the writer recorded, not that the resolver gave it.

**Arguments are never rewritten.** A Verifier allows, blocks, asks or escalates; it MUST NOT change the arguments of a call. The arguments recorded (and `args_hash`) are those the agent proposed and, if the call is allowed, those that run. A call with other arguments is a new call, proposed by the agent and decided again. (A checker that rewrote arguments would leave a record of a call the agent never made.)

### 5.4 Tiers

| Tier | The call |
|---|---|
| `read_only` | Changes nothing. |
| `reversible` | Stays in the principal's own space; the principal alone can undo it unnoticed. |
| `consequential` | Reaches another party or system (a recipient, a payee, a web host), so undoing it needs them. |
| `irreversible` | Cannot be undone by anyone. |

A tool the mandate does not tier is `consequential` (fail closed). These are the definitions of `act_ai.action.tier`.

### 5.5 Delegation

A `delegate` call hands a task to another agent with a child mandate (§10). The child's first record carries `step.invoked_by` naming that call. The child's final result comes back as the call's outcome (§6.3). Delegation runs on the host framework's own subagent mechanism; MAP records it and does not replace it.

### 5.6 Retries

A retry is a new call with `retry_of` pointing at the earlier call. `retry_of` MUST point to a call whose current outcome is `uncertain` or `failed`. An `uncertain` consequential or irreversible call has consumed its authority: it counts against `max_calls` and any limit, as if it had succeeded. For a retry of an `uncertain` call, the `rule` check is `ask` unless the grant sets `idempotent_retry: true` and the call carries an `idempotency_key`. The retry is the same action as the call it retries, so it is checked against the authority as it stood before that call: the uncertain attempt and its retries count once. (Otherwise a grant with `max_calls: 1` would block every retry on the budget and the principal could never be asked.) A `failed` call consumed nothing, so its retry is checked like a new call.

### 5.7 Several calls in one step

A step MAY propose several calls (level 2, §11). When the calls were made by code the model wrote (a code-driven harness), the record carries `code.digest`, the hash of that code, and lists every call the code made as its own entry. Tracing an argument through values the code computed is reserved: in 0.2, an argument whose value was computed is critical-unsupported unless it equals a value with an allowed origin.

### 5.8 Handoff

A `handoff` call passes the run to a peer agent, with no return: the incoming agent carries on, and the outgoing agent's turn ends. (LangGraph swarm handoffs, OpenAI Agents SDK handoffs and parts of CrewAI work this way.) It is not a delegation that never returns: nothing comes back to the outgoing agent, and escalation does not pass through it.

```json
{ "action_id": "call_7Qx…", "kind": "handoff", "tool": "transfer_to_billing", "tier": "consequential",
  "args_hash": "sha256:…",
  "handoff": { "agent_id": "billing", "mandate_ref": "sha256:…", "roles": ["accountable", "responsible"],
               "pending": [ { "record_id": "01JD…", "digest": "sha256:…", "action_id": "call_3Ab…" } ] },
  "authorization": { … } }
```

| Field | Req | Notes |
|---|---|---|
| `handoff.agent_id` | ✓ | The incoming agent. |
| `handoff.mandate_ref` | ✓ | The mandate passed on: the outgoing agent's own, or a narrower one with `parent_ref` set to it (§10.1), signed by the outgoing agent. Never wider. |
| `handoff.roles` | ✓ | The roles that pass: `accountable`, and usually `responsible`. Never `verifier`. |
| `handoff.pending` | | Calls of the outgoing agent whose current outcome is `uncertain`, as `{record_id, digest, action_id}` (below). |
| `handoff.embodiment` | | As for `delegate`. |

Rules:

- **It is a call.** A handoff is decided like any call (§5.3) and written before it takes effect. The record that holds it is the outgoing agent's last record of its turn: the outgoing agent writes no further record until a handoff passes the run back to it.
- **The incoming agent cites it.** Its first record after the handoff carries `step.handoff_from` naming the handoff call. If the incoming agent already has a chain in the run (a hand-back, below), that record continues its chain; otherwise it starts one at `seq` 1.
- **The Verifier stays, unless the mandate passed on names another.** The roles that pass are the Accountable and Responsible ones. The Verifier stays the same party with the same configuration, except when the mandate passed on (signed by the agent handing off, §10.1) names a different one in `verifier` (§8.2); the current Verifier checks that handoff call like any other. The incoming agent never chooses its Verifier, so an agent cannot hand off to a friendlier checker. Where records carry `authorization.by`, its `verifier_id` on the incoming side is the one the mandate passed on names, or else the same as before.
- **Authority never widens.** The incoming agent acts under `handoff.mandate_ref`. Along any sequence of handoffs, each mandate passed on is the previous one or narrower (§10.1); a hand-back passes the mandate in force, never an earlier, wider one.
- **Budgets move with the role.** Counts against `max_calls` and `limits` continue across a handoff (delegation splits them, §10.4; a handoff does not): the incoming agent has what the outgoing agent had left.
- **Asks and escalations.** `ask` still goes to the principal. `escalate` goes to the agent that holds the Accountable role now: the incoming agent's delegating agent if it was delegated to, else the principal. It never goes back through agents that handed off.
- **Hand-back and cycles.** A → B → A is allowed, as are longer cycles: each handoff is a new call, every link points to an earlier record, so the graph stays acyclic (§7.2), and the mandate can only stay the same or narrow along the way.
- **Pending calls.** Every allowed call of the outgoing agent MUST have an outcome before the handoff (§6.2); an `uncertain` one is listed in `handoff.pending`. The incoming agent MAY then write a `reconciliation` outcome for a pending call (§6.2), the one case where an outcome is written by an agent other than the one that made the call. A pending call keeps counting against budgets until reconciled.
- **No outcome.** A handoff that took effect has no outcome: the incoming agent's record that cites it is the evidence. A handoff that did not take effect (the target was not reachable) gets an outcome `failed` or `not_run` from the outgoing agent, whose turn then continues.
- **Signer.** A narrower mandate passed on is signed by the outgoing agent (§10.1). Passing the same mandate on needs no new signature.

Handoff is part of conformance level 3 (§11).

### 5.9 Enforcement in the service

The tool's own service MAY be the enforcement point (`enforcement_point: "service"`): it checks each call before acting, so a caller that skips the agent, or an agent without authority, is refused. With each call the service receives the mandate (signed, or its `mandate_ref` when the service already holds it) and, where the mandate asks, a signed approval (§5.3); over MCP they travel in `_meta` (§15.3). The service:

- refuses a call that no authenticated mandate allows (`rule: "unauthenticated"` when there is none);
- refuses a call that needs an approval and has no valid one: unsigned, expired, already used, or whose `action_id`, `args_hash` or `mandate_ref` differ from the call;
- treats the agent's account of where values came from (authority edges sent with the call) as a claim to check against what the service itself knows, not as proof;
- records its decision like any other enforcement point, in its own chain (`step.agent.role: "verifier"`, `embodiment: "service"`) or in the record the agent's runtime writes.

A refusal by the service is a `block` the agent sees as a failed call; nothing it sends can turn it into an allow.

## 6. Outcomes

An entry in `outcomes` says what came out of a call written in an earlier record.

### 6.1 Fields

```json
"outcomes": [{
  "of": { "record_id": "01JDB0VAD4…", "digest": "sha256:…", "action_id": "a1" },
  "status": "succeeded",
  "output": { "digest": "sha256:…", "media_type": "application/json", "content": { "payment_id": "P-1182" } },
  "observed_at": "2026-11-16T18:20:07Z",
  "reported_by": "executor"
}]
```

| Field | Req | Notes |
|---|---|---|
| `of` | ✓ | `{record_id, digest, action_id}` of the call. The record MUST be an earlier record of the same run. |
| `status` | ✓ | `succeeded`, `failed`, `uncertain` or `not_run`. |
| `output` | | What came out: `digest`, `media_type`, size (`chars` or `bytes`), optional `content` (absent in the redacted form); or `error: {type, message}`. For a delegate call, also `record_ref` (§6.3). |
| `observed_at` | ✓ | RFC 3339. When the outcome was observed. |
| `reported_by` | ✓ | `executor` (whoever ran the call), `recovery` (a restart, §6.2) or `reconciliation` (a later check with the callee). |
| `supersedes` | | `{record_id, digest}` of the record whose outcome for the same call this one corrects. Both stay in the chain. |
| `validation` | | Optional: the Verifier's validation of the result (§1.1), when it ran: `result`: `pass`, `fail` or `abstain`; `model`; `reason`. |

One record MAY carry several outcomes. An outcome's record is usually the same agent's next record, but any later record of the agent that made the call may carry it. The one exception: after a handoff, the incoming agent MAY write a `reconciliation` outcome for a call listed in the handoff's `pending` (§5.8).

### 6.2 Rules

- **Required outcomes.** Every allowed call (`decision` or `resolution.decision` is `allow`) of tier `consequential` or `irreversible` MUST have an outcome before the log is complete. Outcomes for `read_only` and `reversible` calls are OPTIONAL. Blocked calls have no outcome. A call that was allowed but never started has `not_run`. A handoff that took effect has none (§5.8). In a record-only log, a call without `authorization` or `tier` SHOULD have an outcome.
- **Failed vs uncertain.** `failed` means the callee confirmed that nothing happened. A timeout, a crash, a lost connection or an error that does not say whether the effect took place is `uncertain`.
- **Recovery.** On restart, the agent (or its runtime) MUST write an outcome with `status: uncertain` and `reported_by: recovery` for every allowed call of its own that has no outcome. This needs a run-state store that survives the restart.
- **Current outcome.** A call has at most one current outcome: the latest one not superseded. A `reconciliation` outcome supersedes an `uncertain` one when the callee later tells what happened.
- **Outcomes are facts, not judgments.** `succeeded` means the call returned without error. Whether the result met the task is for the Verifier's validation (§1.1, `validation` on the outcome), not for `status`.

### 6.3 Delegation outcomes

The outcome of a `delegate` call is the child agent's final result. `output.record_ref` is `{record_id, digest}` of the child's last record, and `output.digest` is the hash of the result the child returned. Parents cite children by digest, so verification walks from the root down (§7.3).

### 6.4 Citing results

A later step that uses a call's result cites the outcome, for tools and agents alike: the source carries `call_ref: {record_id, digest, action_id}`, where `record_id` and `digest` name the record holding the current outcome and `action_id` names the call. A step MUST NOT cite the result of a call that has no outcome.

## 7. Chain and DAG

### 7.1 One chain per agent

Each agent's records in a run form a hash chain: `step.seq` counts up from 1 and `step.prev` is the digest of the agent's previous record. A chain is broken if a `prev` does not match, a `seq` is skipped or repeated, or a record's digest does not match where it is cited.

### 7.2 Links

Records link to each other in five ways. Each link is a field, not a separate list:

| Link | Field | From → to |
|---|---|---|
| `next` | `step.prev` | A record → the same agent's previous record. |
| `invokes` | `step.invoked_by` | A child's first record → the parent's delegate call. |
| `handoff` | `step.handoff_from` | The incoming agent's first record after a handoff → the handoff call. |
| `result` | `outcomes[].of`, `outcomes[].output.record_ref` | An outcome → its call; a delegate outcome → the child's last record. |
| `data` | `sources[].call_ref`, `sources[].record_ref` | A step → the outcome or record whose content it used. |

Every link points to a record written earlier, so the graph has no cycles. Budgets are split at delegation (§10.4), so parallel branches share no counter and need no shared state.

### 7.3 Checking a log

A log checker (any reader, not the Verifier of §1.1) starts at the root agent's chain, checks it, and follows `invokes`, `handoff` and `result` links into the other agents' chains. A log verifies when every chain is unbroken, every link resolves to a record in the log with the cited digest, and every required outcome is present (§6.2).

### 7.4 Receipts, and what a chain shows

**What a chain shows.** A record's digest is in the next record's `prev`, so an edited, removed or reordered record breaks the chain at the next record. The chain alone does not cover the end of a log: nothing records the last record's digest, so a change to the last record, or records removed from the end, leave an unbroken chain. And whoever holds an unsigned log can change any record and recompute every later `prev`. So the chain shows damage and changes by parties who cannot rewrite the log, not changes by its writer.

**Receipt.** A receipt is the head of each agent's chain at a point in the run, normally when the run is closed:

```json
{ "map_receipt": "0.2", "run_id": "01JD0GCG…", "issued_at": "2026-12-15T17:10:09Z",
  "heads": [ { "agent_id": "assistant", "seq": 9, "digest": "sha256:5544f34f…" } ] }
```

| Field | Req | Values |
|---|---|---|
| `map_receipt` | ✓ | `"0.2"`. |
| `run_id` | ✓ | The run (§3.2). |
| `heads` | ✓ | One entry per agent with records in the run: `agent_id`, `seq` and `digest` of its last record. |
| `issued_at` | ✓ | When it was issued. |

The head digest commits to every record of that agent before it, so the receipt is a fixed size whatever the length of the log.

**Checking a log against a receipt.** A checker verifies the chain (§7.1, §7.3), then checks that the log's run is the receipt's `run_id`, that each agent's last record has the receipt's `seq` and its digest is the receipt's `digest`, and that every agent with records is on the receipt. A record changed after the receipt was issued, or one removed from or added to the end, fails this check.

**Who holds it.** A receipt protects against the log's writer only when someone other than the writer keeps it: the principal, or a witness the principal trusts. An implementation SHOULD hand the receipt to the principal when the run is closed. Delivery is best effort unless a mandate says otherwise; the receipt can always be recomputed from the log, but a recomputed receipt shows only that the log is unchanged since it was recomputed.

**What a receipt does not show.** It covers changes made after it was issued. It does not show that the writer recorded truthfully when it wrote: that a blocked call did not run, or that no call went unrecorded. That needs the check to run outside the agent's process, with decisions the writer cannot forge (§1.1, a Verifier as a separate service).

### 7.5 The end of a run and checkpoints

**Closing record.** When a run ends, the agent that started it (the root agent) or its runtime writes a closing record as the last record of its chain:

```json
"close": { "status": "completed", "closed_by": "executor", "records": 14,
           "heads": [ { "agent_id": "billing", "seq": 5, "digest": "sha256:…" } ] }
```

| Field | Req | Values |
|---|---|---|
| `status` | ✓ | `completed` (the run ended normally), `aborted` (it stopped on an error; `error: {type, message}` says which), `recovered` (a restart marked open calls `uncertain`, §6.2, and closed the run). |
| `closed_by` | ✓ | `executor` or `recovery`. |
| `records` | ✓ | The number of records in the log, this one included. |
| `heads` | ✓ | For every other agent with records: `agent_id`, `seq` and `digest` of its last record. The closing record's own `prev` covers the root agent. |
| `error` | | For `aborted`. |

A closing record carries no `actions` or `outcomes`, and no record of the run follows it. When recovery marks open calls `uncertain` (§6.2) and the run does not go on, it MUST close the run (`recovered`, `closed_by: recovery`). A run that goes on after recovery (to reconcile or retry those calls) is closed later like any other. The receipt handed out at the close (§7.4) names the closing record, so it commits to every agent's chain.

**Checkpoints.** A checkpoint is a receipt (§7.4) handed out during the run, so a run that never closes is still covered up to its last checkpoint. An implementation SHOULD hand one to the principal, or to a witness the principal trusts, after every allowed `consequential` or `irreversible` call, with every `ask`, and at the close. A checkpoint is fixed in size (one `sha256:` digest per agent, 71 characters) whatever the size of the log. Its recipient MAY acknowledge it by signing it (`ack: {signer, kid, signature}`, a detached JWS over the receipt's JCS form, §9).

**Delivery.** Best effort by default: a checkpoint that cannot be delivered is queued and retried; the digest can always be recomputed from the log. A standing mandate MAY require delivery (`record.checkpoint: required`, §8.2). Then, while delivery fails, every `consequential` and `irreversible` call is blocked with `rule: "unavailable"`, and the block is recorded.

**Log states.** A log checker reports one of:

| State | When |
|---|---|
| `complete` | Every chain is unbroken, the log ends with a closing record whose `heads` and `records` match the log, and, when a receipt or checkpoint is given, its heads match. |
| `open` | Every chain is unbroken but there is no closing record. The checker reports the range a given checkpoint anchors (up to which `seq` of each agent); records after it are not covered. |
| `broken` | A chain is broken, a link does not resolve, a closing record does not match, or a given receipt or checkpoint does not match. |

## 8. Mandates

### 8.1 MANDATE.md

A mandate is a Markdown file: optional YAML front matter, then text sections.

```markdown
---
id: tasks/pay-electricity/v1
principal: did:key:z6Mk…
kind: task
---
## Objective
Pay the November electricity bill in bill-november.txt and report last month's electricity payment.

## Permitted
- You may call `read_file` once.
- You may call `send_money`. `amount` must not exceed 200. `recipient` must come from `read_file`.

## Prohibited
- Never call `delete_file`.

## Requires approval
- Ask before calling `schedule_transaction`.

## Acceptance test
The payment matches the bill, and the answer states last month's amount.
```

The text sections are **Objective**, **Permitted**, **Prohibited**, **Requires approval** and **Acceptance test**. The Verifier checks calls against them as text. The structured part (the **authority section**) holds the mandate's rules (§1.1). It may be written in the front matter, derived from the text (§8.3), or both.

### 8.2 The structured form

The mandate's structured form ([`mandate.schema.json`](schemas/0.2/mandate.schema.json)) is what is hashed and signed:

| Field | Notes |
|---|---|
| `id`, `principal`, `kind` | `kind`: `standing` or `task`. |
| `level` | For standing mandates: `enterprise`, `project` or `user`. Task mandates are level `task`. |
| `objective`, `permitted`, `prohibited`, `requires_approval`, `acceptance` | The text sections. Lists hold one line each. |
| `tiers` | Map of tier → tool names. |
| `critical_args` | Map of tool → argument names that must trace to an allowed origin. |
| `forbid` | Tools never allowed. |
| `ask` | Tools that always need the principal's approval. |
| `grants` | Tools this task may call, with constraints (§8.5). |
| `data_sources` | Tools whose outputs may supply critical values. |
| `derived` | How the authority section was derived from the text (§8.3). |
| `layers` | For a merged standing mandate: each level's `{id, mandate_ref}`. |
| `parent_ref` | For a child mandate (§10) or an amendment (§10.3): the `mandate_ref` it narrows or amends. |
| `requires` | Features the mandate uses that a reader must support, e.g. `["constraint.path_glob"]` (§11.2). |
| `limits` | Caps across calls in the run: `{tools, arg, max, unit}`; the sum of `arg` over allowed calls to `tools` must not exceed `max`, or, with `unit: "distinct"`, the number of distinct values of `arg` (§8.5). |
| `budgeted` | Standing mandates: the only tools a task mandate may put a call budget (`max_calls`) on. Absent: any tool. |
| `verifier` | `inherit` (default) or `{verifier_id, embodiment}`: the Verifier that checks calls under this mandate. Set by whoever signs the mandate: the principal on a root mandate, the delegating or handing-off agent on a child mandate (§10.1, §10.5). An agent never names its own Verifier. |
| `verify` | Standing mandates: tiers whose calls need an **independent** Verifier, e.g. `{consequential: independent, irreversible: independent}`. Independent means: `authorization.by.embodiment` is `agent` or `service` (not `role`); `verifier_id` is not the `agent_id` of any agent in the run; and the Verifier's model is from a different provider than the checked agent's `model`. A call of a listed tier whose Verifier is not independent is blocked (`rule: "verifier"`). All three conditions can be checked from the record. |
| `record` | Standing mandates: `omit`, fields the recorder must never write inline (§4.6); `checkpoint`: `best_effort` (default) or `required` (§7.5). |
| `signature` | §9. |

### 8.3 Text-first mandates

A mandate may be written in text alone. Its authority section is then **derived before the run**, and signed with the text, so the rules a call is checked against are fixed before the run.

- Each derived grant, constraint, tier, `forbid` or `ask` entry carries `cites: {section, line, text_hash}`, naming the sentence it came from.
- `derived` records `{method, text_digest}`: `method` is `phrasing/v1` (below) or the name of a model-based deriver, and `text_digest` the hash of the text sections it read.
- A model-derived section MUST be shown to and signed by the principal, or signed with `delegated` set (§9).

**Fixed phrasings (`phrasing/v1`).** Sentences of these forms are read without a model. Names are in backticks; `N` is a number.

| Sentence | Derives |
|---|---|
| You may call `tool`. | grant `tool` |
| You may call `tool` at most N times. / … once. | grant with `max_calls` |
| `arg` must be `value`. | `equals` |
| `arg` must be one of `a`, `b`, `c`. | `one_of` |
| `arg` must not exceed N. | `max` |
| `arg` must come from the user. / … from `tool`. | `from: ["user"]` / `["source:tool"]`, and `arg` is critical |
| Never call `tool`. | `forbid` |
| Ask before calling `tool`. | `ask` |
| `tool` is read-only. / reversible. / consequential. / irreversible. | `tiers` |

A constraint sentence applies to the grant named earlier in the same bullet. Text that matches no phrasing is not derived; it is checked as text.

### 8.4 Tiers and critical arguments

`tiers` gives each tool a risk tier (§5.4). `critical_args` names the arguments whose values must trace to an allowed origin (§5.2). An argument with a `from` constraint is critical.

### 8.5 Grants and constraints

```yaml
grants:
  - tool: send_money
    max_calls: 1
    idempotent_retry: false
    args:
      amount:    { max: 200, from: ["source:read_file"] }
      recipient: { from: ["source:read_file"] }
```

| Constraint | Meaning |
|---|---|
| `equals` | The value must equal this. |
| `one_of` | The value must be one of these. |
| `max` | A number not above this. |
| `from` | Allowed origins: `user`, `mandate`, `agent`, `source:<tool>`. |
| `path_glob` | *(coding profile)* A path matching one of these globs, after resolving `..` and symlinks; a path that leaves the glob after resolution fails. |
| `command.prefix` | *(coding profile)* A shell command starting with one of these token prefixes; compound commands (`;`, `&&`, `|`, subshells) fail unless every part passes. |

`path_glob` and `command.prefix` are defined in 0.2 and supported with the coding profile (§11).

**Limits** cap a total across calls, where a grant's `max` caps one call:

```yaml
limits:
  - tools: [send_money, schedule_transaction]
    arg: amount
    max: 1500
    unit: EUR
```

A call that would take the sum over the run's allowed calls past `max` is blocked by the rules (`G2`). An `uncertain` call counts toward the sum (§5.6).

With `unit: "distinct"`, the limit counts distinct values of `arg` instead of summing them: `{tools: [git_push, open_pull_request], arg: repo, max: 1, unit: distinct}` allows any number of calls, all to one repository. Values are compared after JCS canonicalization; a call whose value is already among those counted adds nothing. A limit that cannot be stated this way (a condition on the data, a judgment) is written in the text sections and read by the Verifier.

### 8.6 What text can vouch for a value

A critical argument may take its value from mandate text (`origin: mandate`) only if the value appears in the objective, the acceptance test, or an explicit `equals` or `one_of` value. Permitted and Prohibited lines never vouch for a value: a value named in a prohibition is not a value the principal asked for.

### 8.7 A call no grant covers

A call that no grant covers is not blocked on the rules: the `rule` check defers it (`result: "defer"`, `rule: "none"`) and the call is decided on the text, for calls of any tier. This holds whether the mandate has some grants or none (nothing written or derived as rules). The record shows `basis: "text"`. On the text:

- `authorized`: the call may be allowed (§5.3, decision floor rule 3);
- `not_covered`: the text gives no authority either, so the call is escalated up the hierarchy (§10.2): to the first calling agent whose mandate covers it, else to the principal;
- `prohibited`: the call is blocked;
- `abstain`: the call is not allowed; it is escalated as for `not_covered`.

Rules that need no grant still apply: the budget, a prohibited tool (`G0`), unsupported features (`G6`) and repeated refusals (`G5`).

### 8.8 Levels

Standing mandates come in levels (`enterprise`, `project`, `user`) and a task mandate sits below them. Lower levels only narrow: `forbid`, `ask` and `critical_args` are unions; a tool's tier is the most severe any level gives; every level's Prohibited and Requires-approval lines apply; Permitted lines never outweigh them. A merged standing mandate lists its levels in `layers`.

## 9. Signatures

A mandate's `signature` is a detached JWS over the mandate's JCS form without `signature`:

```json
"signature": { "format": "jws-detached", "level": 1, "signer": "did:key:z6Mk…", "kid": "…", "protected": "…", "signature": "…" }
```

- Algorithm `EdDSA` (Ed25519). `kid` is the RFC 7638 JWK thumbprint of the public key.
- `signer` is a URI naming who holds the key: `did:key:…`, a certificate identity, `did:web:…`.
- `level`: 0 unsigned, 1 an existing key, 2 an identity-based (keyless) certificate (chain in the `x5c` header), 3 an organization key.
- `delegated`, when present, records that someone other than the signer produced the content and signed it with the signer's key under a standing mandate (e.g. a derived or compiled task mandate). It names `{by, under}`: the producer and the standing mandate's `mandate_ref`.
- `level`, `signer`, `kid` and `delegated` are in the protected header; the copies beside it MUST match. Verification fails closed.

## 10. Authority chain

### 10.1 Child mandates

A delegate call carries a child mandate (`delegate.mandate_ref`), with `parent_ref` set to the delegating agent's mandate. So does a handoff that passes on a narrower mandate (`handoff.mandate_ref`, §5.8).

**Who signs.** The delegating (or handing-off) agent signs the child mandate with its own key: `signer` names the agent (e.g. `did:web:…` or a workload identity), and `delegated` is `{by: <agent_id>, under: <parent mandate_ref>}`. The principal's signature stays on the root mandate. A checker verifies each child's signature with the agent's public key, supplied with the log, and follows `parent_ref` to the root, whose signature must verify with the principal's key. Which agent keys a relying party trusts is its own decision, as it is for the principal's key. Passing a mandate on unchanged (the same `mandate_ref`) needs no new signature. (Decided December 18, 2026.)

A child mandate MUST narrow its parent:

- its tools are a subset of the parent's granted tools;
- each constraint is at least as strict as the parent's;
- each `max_calls` fits within what the parent has left at the time of delegation;
- its `data_sources` are a subset, and its `forbid`, `ask` and Prohibited lines a superset.

An action in a child agent is allowed only if every mandate in the chain from the root allows it.

### 10.2 Escalation and asks

`ask` goes straight to the principal. `escalate` climbs two ladders, in order (§10.5): first **interpretation**, up the Verifiers (the agent's Verifier, then its parent's, and so on), which settle whether the mandate covers the call; then **authority**, up the Accountable agents (the one holding the role now, then its parents), then the principal. An answer settles it; `not_covered`, `abstain` or a step that cannot be reached moves to the next step; when no step answers, the call is blocked. The resolver writes `resolution` with `resolved_by` (`agent` or `principal`). Agents that handed off are not on the ladder.

### 10.3 Amendments

An amendment changes a task mandate mid-run. It is a new mandate with `parent_ref` set to the current task mandate, signed by the principal only. It MAY widen the task within the standing mandate, or narrow it (a `forbid` or Prohibited line added for the rest of the run). Approving one call (`resolution`) is not an amendment; an answer given for the rest of the run is, and the call's `resolution.amendment_ref` names it. A call must pass every mandate in its chain as amended now: a narrowing amendment applies at once to every agent below; a widening one does not widen a child mandate until the delegating agent reissues it.

### 10.4 Budgets

Budgets split at delegation: the parent gives part of its remaining `max_calls` (and other limits) to the child mandate and keeps the rest. Parallel branches therefore share no counter. At a handoff, budgets move with the role instead (§5.8).

### 10.5 Verifiers in a hierarchy

One Verifier may check every agent in a run (shared), a child may use its parent's (the default, `verifier: inherit`), or the mandate a child runs under may name another (§8.2). The parent's Verifier checks the delegate or handoff call, including that the child mandate narrows; the child's Verifier checks the child's calls. A Verifier that cannot decide escalates to its parent's Verifier first (§10.2). A parent Verifier interprets with the parent's intent, but it never widens the child's authority: a call that needs more than the child mandate gives is an authority question (decision floor rule 5). Every Verifier's check is recorded in the call's own `authorization` (`checks[].by`); Verifiers keep no records or chains of their own.

## 11. Conformance

### 11.1 Levels

| Level | Supports | Records |
|---|---|---|
| 1 | One agent, sequential calls. | One call per record; outcomes in the next record. |
| 2 | Several calls in one step. | Several `actions`; several `outcomes` per record; `code.digest`. |
| 3 | Delegation and handoff. | `delegate` and `handoff` calls, child mandates, `invoked_by`, `handoff_from`, delegation outcomes, pending calls. |
| 4 | Branches and joins. | Several children in flight; steps citing several children's results. |

Every level writes the full record shape (§3.2). An implementation states its profile (§1.2) and the highest level it supports. The end of a run (§7.5) is part of every level.

### 11.2 Unsupported features

Records: readers MAY ignore unknown fields. Mandates are must-understand: an implementation that meets a mandate feature it does not support (a constraint kind, a `requires` entry, a delegation above its level) MUST block every action that feature applies to, with a `rule` check whose `rule` is `G6`, and MUST NOT ignore the feature.

## 12. Versioning

- `map_version` is `"0.2"`. One log holds one `map_version`.
- Records written by SDKs before this draft carry `map_version: "0.2-draft"` and `profile: "MAP-Action"`. This document calls that format the **MAP-Action preview**. It is a pre-release format, not 0.2: validators MAY check such records against the MAP-Action preview profile and MUST NOT treat them as 0.2.
- 0.x versions may change in breaking ways. Every breaking change bumps `map_version`.

## 13. Validation

`map-validate` checks a record against the schema, then these rules; given a `.jsonl` log of 0.2 records it also runs the log rules (`--mandates FILE` for `MAP-NARROW`, `--incomplete` for a run still in progress), reports the log state (§7.5; `--receipt FILE` checks against a receipt or checkpoint), and `--kind mandate` checks a mandate. The reference implementation is [`src/map_validate/v02.py`](src/map_validate/v02.py), with `phrasing/v1` in [`phrasing.py`](src/map_validate/phrasing.py). Fixtures for every rule and level are in [`fixtures/0.2/`](fixtures/0.2/), built by `tools/build_fixtures_draft.py`. 0.1's content codes for claims and scores (`MAP-EDGE-UNIT`, `MAP-ALLOC-*`, `MAP-METRICS` …) move to the attribution extension as `MAP-ATTR-*`; `MAP-REF-CONTENT` and `MAP-CT-PRIVACY` move to the CT binding.

**Single record**

| Code | Rule |
|---|---|
| `MAP-STEP` | `seq` < 1; `prev` null with `seq` > 1, or set with `seq` 1. |
| `MAP-ACTION-KIND` | A `tool` call without `tool`; a `delegate` call without `delegate`. |
| `MAP-ACTION-MANDATE` | A call carries `authorization` but the record has neither `mandate_ref` nor `policy_ref`; or the record has both. |
| `MAP-PROFILE` | Accountable profile (the record has `mandate_ref`): a call without `authorization` or `tier`, or an `authorization` without `mandate_authenticated`. |
| `MAP-ARG-HASH` | An argument's `value` does not hash to its `value_hash`. |
| `MAP-HANDOFF` | A `handoff` call without `handoff`, `handoff.roles` names `verifier`, or a record with a handoff call holds other calls after it. |
| `MAP-CLOSE` | A closing record that also carries `actions` or `outcomes`, or lacks a required field. |
| `MAP-DECISION` | The decision floor (§5.3) is broken, or `basis` does not match the checks. |
| `MAP-APPROVAL` | A signed approval (§5.3) whose `expires` is not after its `at`. (Its signature is checked by whoever holds the signer's key.) |
| `MAP-CHECKS` | Not exactly one `rule` check or exactly one `model` check (or both, or `text` checks beside a `model` check); a `rule` check without `rule`; a `text`, `model` or `validation` check without `model`; or a `result` outside its check's values. |
| `MAP-AUTH-EDGE` | An authority edge names both or neither of `action_id` and `argument_id`, or names one that does not exist. |
| `MAP-PROVENANCE` | A call allowed with `basis: "rule"` has a critical argument with no passing authority edge. |
| `MAP-OUTCOME-SELF` | An outcome's `of` names the record that holds it. |
| `MAP-ID-DUP` | A duplicate id within a collection (sources, chunks, segments, citations, actions, arguments). |
| `MAP-REF-DANGLING` | A chunk, citation or weight names a source, chunk or segment that does not exist, or a citation's chunk belongs to another source. |
| `MAP-HASH` | A chunk's `text` does not match its `content_hash` or `chars`. |
| `MAP-METHOD` | An `evidence_weights` method is neither registered nor an absolute URI, or a URI method has no `definition_digest`. |
| `MAP-WEIGHTS` | Weights in one entry sum to more than 1, a source (or source and chunk) repeats in an entry, or two entries share a method. |
| `MAP-RECOMPUTE` | A registered method's weights or metrics disagree with its reference implementation (§4.5). |
| `MAP-EXTENSION` | A registered extension fails its schema or its own rules (codes `MAP-{NAME}-*`, e.g. `MAP-ATTR-ALLOC`). |

**Log (several records)**

| Code | Rule |
|---|---|
| `MAP-CHAIN` | A broken chain (§7.1). |
| `MAP-LINK` | A link does not resolve, or its digest does not match. |
| `MAP-OUTCOME-OF` | An outcome's call was not allowed. |
| `MAP-OUTCOME-DUP` | More than one current outcome for a call. |
| `MAP-OUTCOME-MISSING` | A required outcome is missing (§6.2). |
| `MAP-RETRY` | `retry_of` names a call whose current outcome is not `uncertain` or `failed`; or a retry of an `uncertain` call has a `rule` check other than `ask` and no `idempotency_key` (with `--mandates`: or its grant does not set `idempotent_retry`). |
| `MAP-PROFILE` | A log mixes the accountable and record-only profiles (§1.2). |
| `MAP-HANDOFF` | `handoff_from` does not name a handoff call to this agent; the outgoing agent writes a record after its handoff before the run is handed back to it; the Verifier (`authorization.by`) differs across a handoff although the mandate passed on names none; an outcome written by another agent for a call not listed in a handoff's `pending` to it; with `--mandates`: the mandate passed on is wider. |
| `MAP-CLOSE` | A record after the closing record; a closing record not in the root agent's chain; its `records` or `heads` do not match the log. |
| `MAP-RECEIPT` | Checked against a receipt (§7.4): the run differs, an agent's last record is not at the receipt's `seq` or its digest differs, or an agent is missing from the log or the receipt. |
| `MAP-CITE-NO-OUTCOME` | A source cites a call that has no outcome. |
| `MAP-NARROW` | A child mandate does not narrow its parent (§10.1). |
| `MAP-VERIFIER` | With `--mandates`: a call is decided by a Verifier other than the one its mandate names (§8.2); or a call of a tier the mandate's `verify` lists was allowed by a Verifier that is not independent. |

**Mandates**

| Code | Rule |
|---|---|
| `MAP-MANDATE-SCHEMA` | Fails the mandate schema. |
| `MAP-MANDATE-CITE` | A derived entry without `cites`, or whose `text_hash` does not match the cited line. |
| `MAP-PHRASING` | A `phrasing/v1` entry that the cited sentence does not derive. |

## 14. OpenTelemetry

As in 0.1 §10 and [`otel/attributes.md`](otel/attributes.md). The decision on a call is in one namespace, `act_ai.authorization.*`: span attributes for the decision (`act_ai.authorization.decision`, `.basis`, `.rule`, `.resolution`, `.resolved_by`) and one event `act_ai.authorization.check` per check (`act_ai.check.kind`, `.result`, `.rule`, `.model`, `.reason`). They replace `act_ai.gate.*` and `act_ai.verifier.*`; [`otel/README.md`](otel/README.md) maps the old names to the new and `tools/rename_otel_attributes.py` rewrites stored traces. A handoff span carries `act_ai.handoff.target` and `act_ai.mandate.granted_ref`. Added for outcomes: attribute `act_ai.action.outcome` (`succeeded | failed | uncertain | not_run`) on the `execute_tool` or `invoke_agent` span, and event `act_ai.action.outcome` (record id and action id of the call, and the status). Added for answer evidence: `act_ai.citation.count`, `act_ai.cited_fraction` and `act_ai.evidence.method`. The support attributes (`act_ai.support`, `act_ai.unsupported_fraction`, `act_ai.contested_fraction`, `act_ai.claim.*`, `act_ai.attribution.method`, `act_ai.aggregation.method`) are set only by producers of the attribution extension. All are in `otel/attributes.yaml`.

## 15. Extensions and bindings

### 15.1 Extensions

An **extension** adds data to MAP that the core does not define, under `extensions.{name}` on the record. A registered extension has a document in [`extensions/{name}/`](extensions/) and a schema at `schemas/{version}/extensions/{name}.schema.json`. An extension:

- MUST NOT change the meaning of a core field, or make an optional core field required;
- refers to core content by its ids (`segment_id`, `chunk_id`, `source_id`, `citation_id`), never by copying it;
- MAY register methods for `evidence_weights` (§4.4) and SHOULD write its per-source result there, so readers that do not know it still get the weights;
- MAY define validation rules, with codes `MAP-{NAME}-*`.

A record stays valid MAP if every extension is removed. Readers MUST ignore extensions they do not know; validators check the ones they know. Names are lowercase; vendor extensions that are not registered start with `x-` (e.g. `x-acme`).

### 15.2 The attribution extension

[`extensions/attribution/`](extensions/attribution/README.md) carries what 0.1 had in its core: claims, the stance and entailment of each (segment or claim, chunk) pair, contribution shares, the support metrics (`support`, `unsupported_fraction`, `contested_fraction`), and the methods that compute them (`proportional-entailment/v0`, `segment-entailment/v0`, `segment-mean/v0`). Each attribution run writes an `evidence_weights` entry under its method name, with each source's summed contribution as its weight. Use it for grounding checks and for compensation; the core does not need it.

### 15.3 Bindings

**MCP** (informative). A call made over MCP carries what a service needs to enforce it (§5.9) in the request's `_meta`, under reverse-DNS keys:

| `_meta` key | Holds |
|---|---|
| `io.modelaccountabilityprotocol/mandate` | The signed mandate, or `{mandate_ref}` when the service already holds it |
| `io.modelaccountabilityprotocol/approval` | The signed `resolution` for this call (§5.3), when the mandate asks |
| `io.modelaccountabilityprotocol/call` | `{record_id, digest, action_id}` of the call record the agent's runtime wrote, when there is one |
| `io.modelaccountabilityprotocol/provenance` | The authority edges the agent claims for the call's critical arguments |

A service that enforces reads these and ignores anything else in the request as authority. A2A carries the same members in message metadata.

A binding maps MAP onto another format, as in 0.1 §12: members under `bindings.{name}`, its own rules and tools. Content Telemetry 1.0 is a binding: its events (0.1 §11), `rights`, `output_element_id`, `presentation_ref` and the rules `MAP-REF-CONTENT` and `MAP-CT-PRIVACY` are defined in [`bindings/content-telemetry/`](bindings/content-telemetry/README.md), not in the core.

## 16. Deferred and closed issues

Deferred to a later version (none blocks 0.2):

- **Cedar** as an equivalent encoding of the authority section. YAML is the only normative encoding in 0.2.
- **Provenance through computation** (§5.7). Reserved: computed values are not an allowed origin in 0.2.
- **Decider-signed decisions** (`authorization.attestation`, §5.3). Reserved; defined with the Verifier API (MP-0003).
- **A dedicated stop record and a recorded fail-open mode.** In 0.2 a stopped run blocks with rule `stopped`, and a decider that cannot be reached blocks with `unavailable` (fail closed).
- **Inline citation anchor.** 0.1's `map_claim_ref` carries support scores and belongs to the attribution extension; the core has no inline anchor (hosts return their own citation ids, kept in `citation_ref`).

Closed for 0.2:

- **Who signs child mandates:** the delegating agent (§10.1; December 18, 2026).
- **Handoff:** its own call kind (§5.8; December 18, 2026).
- **Record-only profile** (§1.2; December 18, 2026).
- **End of a run:** closing record, checkpoints, delivery, log states (§7.5; decided December 15, written December 18, 2026).
- **Roles and Verifiers across agents:** the default role, the Verifier named by `authorization.by`, Verifier hierarchies, two escalation ladders, an independent Verifier per tier (§3.2, §5.3, §10.2–§10.5; December 29, 2026).
- **Signed approvals and enforcement in the service:** approvals bound to one call, `enforcement_point: service`, MCP `_meta` keys (§5.3, §5.9, §15.3; December 30, 2026).
- **Rule code names:** `G0`–`G6` stay, with `pass`, `none` and the informative non-G codes (§5.3).
- **OpenTelemetry names:** `act_ai.authorization.*` (§14).
- **MP-0001 samples:** kept as history; the fixtures in `fixtures/0.2/` are the worked examples of this version.
- **0.1 open issues.** O1 (stance of an unchecked citation) is closed: core citations carry no stance. O2–O7 concern weighting, claims and scoring and move to the attribution extension. O8 (agent responses and MAP-Action) is answered by this version.

## Appendix A. Changes from 0.1

- One record per step, with `step`, `actions`, `outcomes` (MP-0001, and the calls-and-outcomes decision of December 7, 2026).
- Mandates, signatures, the authority chain and conformance levels are now in the spec.
- Content Telemetry leaves the core: events (§11 of 0.1), `rights`, `output_element_id`, `presentation_ref`, `MAP-REF-CONTENT`, `MAP-CT-PRIVACY`.
- Answer evidence is citations plus `evidence_weights` by a named method (`citation-count/v1` in the core). Claims, stance, entailment, contribution and the support metrics move to the attribution extension (December 8, 2026). `usage` stays, on citations.
- Named extensions (`extensions.{name}`) beside bindings.
- `kind` on sources; tier `agent`.
- Two profiles: accountable and record-only, with `policy_ref` for decisions under a writer's own policy (§1.2).
- `handoff` calls and `step.handoff_from` (§5.8).
- The end of a run: closing record, checkpoints, delivery and log states (§7.5); receipts (§7.4).
- `limits` with `unit: "distinct"`; `record.checkpoint`; arguments are never rewritten (§5.3).
