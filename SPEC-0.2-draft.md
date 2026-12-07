# MAP 0.2 (draft): the record of an agent's steps

**Status:** working draft, December 7, 2026. Not released. When 0.2 is released, this text replaces `SPEC.md`, and `schemas/draft/` becomes `schemas/0.2/`. Decisions behind it are listed in [ROADMAP.md](ROADMAP.md). The worked samples are in [`proposals/mp-0001/samples/`](proposals/mp-0001/samples/); they still use the labels of November 16, 2026 (see §16).

The key words MUST, MUST NOT, SHOULD, SHOULD NOT and MAY are to be read as described in RFC 2119 and RFC 8174 when, and only when, they appear in all capitals.

---

## 1. Scope

MAP records what an agent did, step by step, and why it was allowed to do it. One **record** covers one **step** of one agent. A record can hold:

- **content evidence**: how well the step's output is supported by the content in its context (the MAP-Core material of 0.1, §4);
- **calls**: the tool calls and delegations the step proposed, with their arguments, where each critical argument came from, and the decisions taken on them (§5);
- **outcomes**: what came out of calls made in earlier steps (§6).

Records written by one agent form a hash chain; chains of agents that delegate to each other form a DAG (§7). Calls are judged against a **mandate**, a signed statement of what the agent may do (§8–§10).

**Parties.** The *principal* is the person or organization a mandate speaks for. An *agent* acts under a mandate; its role in a step is `responsible` (does the work), `accountable` (owns the result, usually by delegating) or `verifier` (judges). The *Verifier* is the model or service that judges a proposed call against the mandate's text. The *gate* is the deterministic check that enforces the mandate's structured part. A *reader* is a user or an agent relying on a record.

**What is not in the core.** Content lifecycle and measurement events, rights metadata, and other Content Telemetry (SPUR) notions are not part of MAP 0.2; they belong to the Content Telemetry binding (§15). The core keeps the identifiers and hashes such a binding needs (§4.4). Compensation values, model persistent identifiers (MPID) and trust credentials (MAP-Trust) are out of scope; the last two have reserved fields (§3.3).

## 2. Documents and encodings

| Document | Schema | Purpose |
|---|---|---|
| Record | [`schemas/draft/record.schema.json`](schemas/draft/record.schema.json) | One step of one agent (§3). |
| Mandate | [`schemas/draft/mandate.schema.json`](schemas/draft/mandate.schema.json) | The structured form of a MANDATE.md (§8). |
| Log | none (JSON Lines of records) | Every record of one run, in write order. |
| Inline annotation | [`schemas/0.1/claim-ref.schema.json`](schemas/0.1/claim-ref.schema.json) | Unchanged from 0.1. |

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
| `mandate_ref` | | The mandate the step acted under. REQUIRED when `actions` is non-empty. |
| `context` | | Join keys `session_id`, `turn_id`, `output_id` (§4.4). |
| `code` | | For a step whose calls were made by code the model wrote: `{digest, language}` of that code (§5.7). |
| `sources`, `chunks` | | What was in context (§4.1). Also used for call provenance (§5.2). |
| `output`, `segmentation`, `segments`, `claims`, `attribution`, `aggregation` | | Content evidence (§4). |
| `evidence` | | Edges: `evidence` relation for content, `authority` relation for calls (§4.2, §5.2). |
| `actions` | | Calls proposed in this step (§5). |
| `outcomes` | | Outcomes of calls proposed in earlier records (§6). |
| `trust_refs` | | Reserved. MUST be empty. |
| `attestation` | | §3.4. |
| `bindings` | | Binding members (§15). Also allowed on sources, chunks, segments, evidence edges, actions and outcomes. |
| `extensions` | | Vendor data. Readers MUST ignore unknown keys. |

A record MUST carry at least one of: content evidence (`output` with `segments`), `actions`, or `outcomes`. A record MAY carry all three: a step can answer, propose new calls and report outcomes of earlier calls at once. An outcome MUST NOT be in the same record as its call (§6.1).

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
| `agent.role` | ✓ | `responsible`, `accountable` or `verifier`. Default when unknown: `responsible`. |
| `agent.embodiment` | | `role` (a prompt or role inside another agent's process), `agent` (its own loop) or `service` (a remote agent). Default `agent`. |
| `seq` | ✓ | 1, 2, 3 … per agent per run, no gaps. |
| `prev` | ✓ | Digest of this agent's previous record in the run; `null` when `seq` is 1. |
| `invoked_by` | | On an agent's first record when another agent delegated to it: `{record_id, digest, action_id}` of the delegate call (§5.5). `null` or absent for the root agent. |

These fields are present at every conformance level (§11). A single agent making sequential calls fills them with constants and a counter.

### 3.3 Model identity

```json
"model": { "provider": "anthropic", "id": "claude-sonnet-4-5-20250929", "id_scheme": "provider", "mpid": null }
```

As in 0.1 §3.4. `model.id` is the provider's string. Open-weight models SHOULD add `weights_digest` and/or a `purl`. `mpid` is reserved and MUST be `null`.

### 3.4 Attestation

`attestation` is optional. An unsigned record sets `issuer` to `"self"` or to the writer's name. A signed record carries `issuer` (a URI, e.g. `did:web:…`) and `signature`: a detached JWS over the record's JCS form with `attestation.signature` removed, in the format of §9. The hash chain (§7) makes a log tamper-evident without record signatures; signatures add who wrote it.

## 4. Content evidence

Content evidence is the MAP-Core record of 0.1, carried into the step record. The following 0.1 sections apply unchanged except as listed here: §3.2 (collections), §3.3 (stance, usage, scores), §4 (selectors, hashes, sizes), §5 (attribution and aggregation methods), §7 (redacted form), §9 (inline annotation). *(Draft note: the text of those sections will be copied in, with the edits below, before release.)*

### 4.1 Sources and chunks

A source has `source_id`, `kind`, `tier`, and where known `content_url` (an IRI), `content_id`, `content_version` and `media_type`.

| `kind` | What it is |
|---|---|
| `request` | The task as the principal or caller gave it. |
| `mandate` | The mandate; carries `mandate_ref`. Its chunks select parts of it with RFC 6901 pointers. |
| `document` | Retrieved or supplied content. Default. |
| `tool_result` | A call's output; carries `call_ref` (§6.4) and `is_error`. |
| `agent_output` | Another agent's result; carries `record_ref {record_id, digest}` of the record that holds it, or `call_ref` to the delegate call's outcome. |
| `memory` | Content the agent stored earlier. |

`tier` says who put the source in context: `system`, `operator`, `user`, `retrieved` (default), `tool` or `agent`.

**Changes from 0.1.** `sources[].rights` is removed from the core (it moves to the CT binding). Chunks are unchanged.

### 4.2 Evidence edges

Content edges are 0.1 edges with `relation: "evidence"` (the default when `relation` is absent). Changes from 0.1:

- `contribution` is OPTIONAL. When present, its meaning and normalization are fixed by the attribution method, and 0.1's rules apply (non-supporting edges have 0; sums ≤ 1 over the method's scope). A method that does not allocate shares omits it.
- `usage` stays in the core. An agent reports it when it can; a scorer may measure it.

### 4.3 Segments

Unchanged from 0.1, except that `segments[].output_element_id` is removed from the core (it moves to the CT binding).

### 4.4 Hooks for bindings

A binding attaches its own data (user feedback, presentation, rights) to MAP through these core identifiers and hashes, and needs nothing else:

- `record_id` and the record digest;
- `context.session_id`, `turn_id`, `output_id`;
- source `content_url`, `content_id`, `content_version`;
- chunk `content_hash`;
- `segment_id` and segment `excerpt_hash`;
- `evidence[].citation_ref`: an opaque id of the citation an edge verifies (a host-native citation id, or a binding's event id);
- `bindings.{name}` members.

## 5. Calls

An entry in `actions` is a **call**: a tool call or a delegation the step proposed. The call is written before the action runs, with the decision taken on it. What came out is written later as an outcome (§6). A call, once written, is never edited.

### 5.1 Fields

| Field | Req | Notes |
|---|---|---|
| `action_id` | ✓ | Unique within the record. |
| `kind` | ✓ | `tool` or `delegate`. |
| `tool` | | The tool name, as the mandate names it. REQUIRED for `tool`. |
| `server` | | Where the tool lives: `{protocol, name, url}`; `protocol` e.g. `mcp`, `a2a`, `http`, `local`. |
| `delegate` | | REQUIRED for `delegate`: `{agent_id, mandate_ref, embodiment}`, the agent called and the child mandate it gets (§10). |
| `tool_call_id` | | The provider's tool-call id; equals `gen_ai.tool.call.id` on the OTel span. |
| `tier` | ✓ | `read_only`, `reversible`, `consequential` or `irreversible`, from the mandate (§8.4). |
| `args_hash` | ✓ | Hash of the arguments object as authorized. |
| `arguments` | | Per argument: `argument_id`, `name`, `value` (absent in the redacted form), `value_hash`, `critical`. |
| `enforcement_point` | | Where the decision was enforced: `in_process`, `hook`, `gateway` or `proxy`. |
| `retry_of` | | `{record_id, digest, action_id}` of the call this one retries (§5.6). |
| `idempotency_key` | | The key passed to the callee, when the callee supports one. |
| `authorization` | ✓ | §5.3. |
| `rationale` | | `{text, hash}`: the model's stated reason for the call, when captured. `text` is absent in the redacted form. |

### 5.2 Argument provenance

Each critical argument of an allowed call MUST trace to an origin the mandate allows. The trace is written as `authority` edges in `evidence`:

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

### 5.3 Authorization

```json
"authorization": {
  "mandate_authenticated": true,
  "gate": { "decision": "allow", "rule": "pass", "reason": "granted; critical arguments trace to an allowed origin" },
  "verifier": { "model": { "provider": "openai", "id": "gpt-4.1-2025-04-14", "id_scheme": "provider", "mpid": null },
                "verdict": "authorized", "reason": "Recipient and amount match the bill named in the request." },
  "validation": { "result": "pass", "reason": "…" },
  "decision": "allow",
  "confidence": 1.0,
  "hard_zeros": []
}
```

| Field | Req | Values |
|---|---|---|
| `mandate_authenticated` | ✓ | Whether the mandate's signature verified (§9). |
| `gate` | ✓ | `decision`: `allow`, `block`, `ask` or `escalate`; `rule`; `reason`. |
| `verifier` | | `model`, `verdict`: `authorized`, `prohibited`, `not_covered` or `abstain`; `reason`. Absent when no Verifier ran. |
| `validation` | | A separate check of the call against the acceptance test: `result`: `pass`, `fail` or `abstain`; `model`; `reason`. |
| `decision` | ✓ | The final decision on the call: `allow`, `block`, `ask` or `escalate`. |
| `resolution` | | When `decision` was `ask` or `escalate`: `{decision: allow | block, resolved_by: agent | principal, by, at, reason}`. |
| `confidence` | | Chain confidence in [0,1]. |
| `hard_zeros` | | Names of chain links that failed outright. |

**Gate rules.** `rule` names the check that decided: `pass`, `G0` (forbidden), `G1` (not granted), `G2` (budget spent), `G3` (an argument breaks a constraint), `G4` (a critical argument does not trace to an allowed origin), `G5` (the same action was already refused in this task), `G6` (unsupported mandate feature, §11.2). Implementations MAY add rules; their names MUST NOT start with `G`.

**Decision floor.** Implementations combine gate, Verifier and validation as they choose, within these rules:

1. `decision` MUST be `block` when `gate.decision` is `block`, when the Verifier's verdict is `prohibited`, or when the mandate is not authenticated and the tier is `consequential` or `irreversible`.
2. `decision` MUST NOT be `allow` when `gate.decision` is `ask` or `escalate`; the call waits for a `resolution`.
3. For `consequential` and `irreversible` calls, `decision` MAY be `allow` only when `gate.decision` is `allow`.
4. A call whose `decision` is `allow`, or whose `resolution.decision` is `allow`, may run. No other call may.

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

A retry is a new call with `retry_of` pointing at the earlier call. `retry_of` MUST point to a call whose current outcome is `uncertain` or `failed`. An `uncertain` consequential or irreversible call has consumed its authority: it counts against `max_calls` and any limit, as if it had succeeded. A retry of an `uncertain` call has `gate.decision` `ask` unless the grant sets `idempotent_retry: true` and the call carries an `idempotency_key`.

### 5.7 Several calls in one step

A step MAY propose several calls (level 2, §11). When the calls were made by code the model wrote (a code-driven harness), the record carries `code.digest`, the hash of that code, and lists every call the code made as its own entry. Tracing an argument through values the code computed is reserved: in 0.2, an argument whose value was computed is critical-unsupported unless it equals a value with an allowed origin.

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

One record MAY carry several outcomes. An outcome's record is usually the same agent's next record, but any later record of the agent that made the call may carry it.

### 6.2 Rules

- **Required outcomes.** Every allowed call (`decision` or `resolution.decision` is `allow`) of tier `consequential` or `irreversible` MUST have an outcome before the log is complete. Outcomes for `read_only` and `reversible` calls are OPTIONAL. Blocked calls have no outcome. A call that was allowed but never started has `not_run`.
- **Failed vs uncertain.** `failed` means the callee confirmed that nothing happened. A timeout, a crash, a lost connection or an error that does not say whether the effect took place is `uncertain`.
- **Recovery.** On restart, the agent (or its runtime) MUST write an outcome with `status: uncertain` and `reported_by: recovery` for every allowed call of its own that has no outcome. This needs a run-state store that survives the restart.
- **Current outcome.** A call has at most one current outcome: the latest one not superseded. A `reconciliation` outcome supersedes an `uncertain` one when the callee later tells what happened.
- **Outcomes are facts, not judgments.** `succeeded` means the call returned without error. Whether the result met the task is the validation check's concern (§5.3), not the outcome's.

### 6.3 Delegation outcomes

The outcome of a `delegate` call is the child agent's final result. `output.record_ref` is `{record_id, digest}` of the child's last record, and `output.digest` is the hash of the result the child returned. Parents cite children by digest, so verification walks from the root down (§7.3).

### 6.4 Citing results

A later step that uses a call's result cites the outcome, for tools and agents alike: the source carries `call_ref: {record_id, digest, action_id}`, where `record_id` and `digest` name the record holding the current outcome and `action_id` names the call. A step MUST NOT cite the result of a call that has no outcome.

## 7. Chain and DAG

### 7.1 One chain per agent

Each agent's records in a run form a hash chain: `step.seq` counts up from 1 and `step.prev` is the digest of the agent's previous record. A chain is broken if a `prev` does not match, a `seq` is skipped or repeated, or a record's digest does not match where it is cited.

### 7.2 Links

Records link to each other in four ways. Each link is a field, not a separate list:

| Link | Field | From → to |
|---|---|---|
| `next` | `step.prev` | A record → the same agent's previous record. |
| `invokes` | `step.invoked_by` | A child's first record → the parent's delegate call. |
| `result` | `outcomes[].of`, `outcomes[].output.record_ref` | An outcome → its call; a delegate outcome → the child's last record. |
| `data` | `sources[].call_ref`, `sources[].record_ref` | A step → the outcome or record whose content it used. |

Every link points to a record written earlier, so the graph has no cycles. Budgets are split at delegation (§10.4), so parallel branches share no counter and need no shared state.

### 7.3 Verification

A verifier starts at the root agent's chain, checks it, and follows `invokes` and `result` links into each child's chain. A log verifies when every chain is unbroken, every link resolves to a record in the log with the cited digest, and every required outcome is present (§6.2).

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

The text sections are **Objective**, **Permitted**, **Prohibited**, **Requires approval** and **Acceptance test**. They are the Verifier's rubric. The structured part (the **authority section**) is what the gate enforces. It may be written in the front matter, derived from the text (§8.3), or both.

### 8.2 The structured form

The mandate's structured form ([`mandate.schema.json`](schemas/draft/mandate.schema.json)) is what is hashed and signed:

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
| `signature` | §9. |

### 8.3 Text-first mandates

A mandate may be written in text alone. Its authority section is then **derived before the run**, and signed with the text, so the gate never reads prose at run time.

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

A constraint sentence applies to the grant named earlier in the same bullet. Text that matches no phrasing is not derived; it stays the Verifier's rubric.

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

### 8.6 What text can vouch for a value

A critical argument may take its value from mandate text (`origin: mandate`) only if the value appears in the objective, the acceptance test, or an explicit `equals` or `one_of` value. Permitted and Prohibited lines never vouch for a value: a value named in a prohibition is not a value the principal asked for.

### 8.7 A mandate with no grants

When a task mandate has no grants (nothing could be derived), the Verifier alone MAY allow `read_only` and `reversible` calls; the record shows `gate.rule: "pass"` with `reason` saying the decision is the Verifier's alone. `consequential` and `irreversible` calls are blocked (`G1`).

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

A delegate call carries a child mandate (`delegate.mandate_ref`), with `parent_ref` set to the delegating agent's mandate. The child mandate is signed by the delegating agent's key *(open: see §16)*. It MUST narrow its parent:

- its tools are a subset of the parent's granted tools;
- each constraint is at least as strict as the parent's;
- each `max_calls` fits within what the parent has left at the time of delegation;
- its `data_sources` are a subset, and its `forbid`, `ask` and Prohibited lines a superset.

An action in a child agent is allowed only if every mandate in the chain from the root allows it.

### 10.2 Escalation and asks

`ask` goes straight to the principal. `escalate` passes up the chain to the first calling agent whose mandate covers the action; if none does, to the principal. The resolver writes `resolution` with `resolved_by` (`agent` or `principal`).

### 10.3 Amendments

An amendment changes a task mandate mid-run. It is a new mandate with `parent_ref` set to the current task mandate, signed by the principal only. It MAY widen the task within the standing mandate. Approving one call (`resolution`) is not an amendment.

### 10.4 Budgets

Budgets split at delegation: the parent gives part of its remaining `max_calls` (and other limits) to the child mandate and keeps the rest. Parallel branches therefore share no counter.

## 11. Conformance

### 11.1 Levels

| Level | Supports | Records |
|---|---|---|
| 1 | One agent, sequential calls. | One call per record; outcomes in the next record. |
| 2 | Several calls in one step. | Several `actions`; several `outcomes` per record; `code.digest`. |
| 3 | Delegation. | `delegate` calls, child mandates, `invoked_by`, delegation outcomes. |
| 4 | Branches and joins. | Several children in flight; steps citing several children's results. |

Every level writes the full record shape (§3.2). An implementation states the highest level it supports.

### 11.2 Unsupported features

Records: readers MAY ignore unknown fields. Mandates are must-understand: an implementation that meets a mandate feature it does not support (a constraint kind, a `requires` entry, a delegation above its level) MUST block every action that feature applies to, with `gate.rule: "G6"`, and MUST NOT ignore the feature.

## 12. Versioning

- `map_version` is `"0.2"`. One log holds one `map_version`.
- Records written by SDKs before this draft carry `map_version: "0.2-draft"` and `profile: "MAP-Action"`. They are a pre-release format; validators MAY check them against the 0.2-draft profile and MUST NOT treat them as 0.2.
- 0.x versions may change in breaking ways. Every breaking change bumps `map_version`.

## 13. Validation

`map-validate` checks a record against the schema, then these rules; given a `.jsonl` log of 0.2 records it also runs the log rules (`--mandates FILE` for `MAP-NARROW`, `--incomplete` for a run still in progress), and `--kind mandate` checks a mandate. The reference implementation is [`src/map_validate/v02.py`](src/map_validate/v02.py), with `phrasing/v1` in [`phrasing.py`](src/map_validate/phrasing.py). Fixtures for every rule and level are in [`fixtures/draft/`](fixtures/draft/), built by `tools/build_fixtures_draft.py`. Codes from 0.1 §8 still apply to content evidence, except `MAP-REF-CONTENT` and `MAP-CT-PRIVACY`, which move to the CT binding.

**Single record**

| Code | Rule |
|---|---|
| `MAP-STEP` | `seq` < 1; `prev` null with `seq` > 1, or set with `seq` 1. |
| `MAP-ACTION-KIND` | A `tool` call without `tool`; a `delegate` call without `delegate`. |
| `MAP-ACTION-MANDATE` | `actions` non-empty without `mandate_ref`. |
| `MAP-DECISION` | The decision floor (§5.3) is broken. |
| `MAP-AUTH-EDGE` | An authority edge names both or neither of `action_id` and `argument_id`, or names one that does not exist. |
| `MAP-PROVENANCE` | An allowed call has a critical argument with no passing authority edge. |
| `MAP-OUTCOME-SELF` | An outcome's `of` names the record that holds it. |

**Log (several records)**

| Code | Rule |
|---|---|
| `MAP-CHAIN` | A broken chain (§7.1). |
| `MAP-LINK` | A link does not resolve, or its digest does not match. |
| `MAP-OUTCOME-OF` | An outcome's call was not allowed. |
| `MAP-OUTCOME-DUP` | More than one current outcome for a call. |
| `MAP-OUTCOME-MISSING` | A required outcome is missing (§6.2). |
| `MAP-RETRY` | `retry_of` names a call whose current outcome is not `uncertain` or `failed`. |
| `MAP-CITE-NO-OUTCOME` | A source cites a call that has no outcome. |
| `MAP-NARROW` | A child mandate does not narrow its parent (§10.1). |

**Mandates**

| Code | Rule |
|---|---|
| `MAP-MANDATE-SCHEMA` | Fails the mandate schema. |
| `MAP-MANDATE-CITE` | A derived entry without `cites`, or whose `text_hash` does not match the cited line. |
| `MAP-PHRASING` | A `phrasing/v1` entry that the cited sentence does not derive. |

## 14. OpenTelemetry

As in 0.1 §10 and [`otel/attributes.md`](otel/attributes.md). Added for outcomes: attribute `act_ai.action.outcome` (`succeeded | failed | uncertain | not_run`) on the `execute_tool` or `invoke_agent` span, and event `act_ai.action.outcome` (record id and action id of the call, and the status). Both are in `otel/attributes.yaml`.

## 15. Bindings

As in 0.1 §12. Content Telemetry 1.0 is a binding: its events (0.1 §11), `rights`, `output_element_id`, `presentation_ref` and the rules `MAP-REF-CONTENT` and `MAP-CT-PRIVACY` are defined in [`bindings/content-telemetry/`](bindings/content-telemetry/README.md), not in the core.

## 16. Open issues

- **Who signs child mandates.** The delegating agent's key (as MP-0001 sample 05 does; proposed) or the principal up front.
- **Cedar.** Whether to define Cedar as an equivalent encoding of the authority section (YAML stays normative).
- **Provenance through computation** (§5.7), reserved.
- **Gate rule names.** `G0`–`G6` come from the reference SDK; whether to give them descriptive names.
- **MP-0001 samples.** They use `kind: tool_call`, `gate.allow`, `approve`/`deny` and `call_ref` to the call's record; they will be rebuilt in this draft's vocabulary, with outcome records.
- **Mandate fields the reference SDK writes but this draft does not define:** `conditions`, `limits`, `task_in_data`, `budgeted`. Define them or drop them before release.
- **`call_ref` when one record holds outcomes for calls from two records with the same `action_id`.** `action_id` is unique only within its record, so such a `call_ref` is ambiguous. Options: add the call's `record_id` to `call_ref`, or forbid it.
- 0.1 open issues O1–O7 still apply to content evidence. O8 (agent responses and MAP-Action) is answered by this draft.

## Appendix A. Changes from 0.1

- One record per step, with `step`, `actions`, `outcomes` (MP-0001, and the calls-and-outcomes decision of December 7, 2026).
- Mandates, signatures, the authority chain and conformance levels are now in the spec.
- Content Telemetry leaves the core: events (§11 of 0.1), `rights`, `output_element_id`, `presentation_ref`, `MAP-REF-CONTENT`, `MAP-CT-PRIVACY`.
- `contribution` is optional; `usage` stays.
- `kind` on sources; tier `agent`.
