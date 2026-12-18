# OpenTelemetry attributes (draft)

MAP attributes put a searchable summary of a MAP record on OpenTelemetry spans: how well an output is supported by its sources, and who authorized an action. The signed record stays the receipt. Spans are sampled, batched and can be dropped, so nothing can be gated on telemetry alone.

Machine-readable form: [`attributes.yaml`](attributes.yaml), in the OTel semantic-conventions registry format (`file_format: definition/2`). All attributes are **development** stability.

## Namespace

Attributes use the `act_ai.*` namespace (**Accountable AI**). It covers MAP and the identifiers and mandates around it, so attributes are named by concept, not by protocol. `act_ai.map.version` is the only key that names a protocol. `act` here does not refer to any AI law.

OTel naming guidance recommends a reverse-domain prefix for names used outside one company. If OpenTelemetry or Content Telemetry maintainers ask for one, `act_ai.*` becomes `ai.openaccountability.*`, a mechanical rename.

## Reused OTel attributes

MAP does not redefine what the GenAI semantic conventions already carry ([`semantic-conventions-genai`](https://github.com/open-telemetry/semantic-conventions-genai), checked Nov 25, 2026; all development stability). Use these on the same spans:

| Need | OTel attribute |
|---|---|
| Model identity | `gen_ai.provider.name`, `gen_ai.request.model`, `gen_ai.response.model` (and `openai.response.system_fingerprint` where available) |
| The scored output | `gen_ai.response.id`, plus span parentage |
| Session | `gen_ai.conversation.id` |
| Agent identity | `gen_ai.agent.id`, `gen_ai.agent.name`, `gen_ai.agent.version` |
| The tool call an action record describes | `gen_ai.tool.name`, `gen_ai.tool.call.id` (join key between spans and MAP records) |
| Handoff | `gen_ai.transfer.mode`, `gen_ai.transfer.target.name` |
| Content stored elsewhere | `gen_ai.input.messages_ref`, `gen_ai.output.messages_ref`, `gen_ai.system_instructions_ref` |
| Sources | `gen_ai.data_source.id`, `gen_ai.retrieval.documents`, `mcp.resource.uri` |
| Cross-hop correlation | `mcp.session.id`, `a2a.task.id`, `a2a.message.id`, W3C Trace Context |
| Root agent of a run | `gen_ai.main_agent.id` |
| What the model was offered and told | `gen_ai.tool.definitions_ref`, `gen_ai.prompt.name`, `gen_ai.prompt.version` |
| Skills and memory used as sources | `gen_ai.skill.name`, `gen_ai.memory.record.id` |
| How the action came out (MAP records the decision, not the result) | `error.type` and the span's duration |

**Joining spans and records.** A MAP-Action record carries the provider's tool-call id as `action.tool_call_id`. Join `gen_ai.tool.call.id` on the `execute_tool` span with `action.tool_call_id` in the record; this works for spans that a framework creates itself, without a MAP adapter. `act_ai.record.id` (with `act_ai.action.id`) on the span is the second route. For delegations over A2A, the record also carries `a2a.task.id` and `a2a.message.id`.

## Record attributes

Set on any span that a MAP record describes.

| Attribute | Type | Description |
|---|---|---|
| `act_ai.map.version` | string | `map_version` of the record, e.g. `0.1`. |
| `act_ai.record.id` | string | `record_id` (ULID). |
| `act_ai.record.uri` | string | Absolute URI of the record, if published. |
| `act_ai.record.digest` | string | `sha256:…` digest of the record's JCS form (the `record.digest` of measurement events). |
| `act_ai.model.mpid` | string | Reserved; unset until MPID exists. The provider model string is `gen_ai.response.model`. |

## Content attributes

Set on the span that produced the scored output (e.g. the `gen_ai` inference span), or on a child `act_ai.score` span.

| Attribute | Type | Description |
|---|---|---|
| `act_ai.attribution.method` | string | `attribution.method`, e.g. `segment-entailment/v0`. |
| `act_ai.aggregation.method` | string | `aggregation.method`, e.g. `segment-mean/v0`. |
| `act_ai.segmentation.method` | string | `segmentation.method`: `response`, `paragraph`, `sentence`, `citation-scope` or `custom`. |
| `act_ai.scorer.name` | string | e.g. `map-baseline`. |
| `act_ai.scorer.version` | string | Scorer version. |
| `act_ai.citation.count` | int | Citations counted by `citation-count/v1` (one per segment and source). 0.2 draft. |
| `act_ai.cited_fraction` | double | Share of the output in cited segments (`citation-count/v1`). 0.2 draft. |
| `act_ai.evidence.method` | string[] | Methods of the record's `evidence_weights` entries. 0.2 draft. |
| `act_ai.support` | double | Metric `support`. In 0.2, set only with the attribution extension, as are `act_ai.unsupported_fraction`, `act_ai.contested_fraction`, `act_ai.claim.*`, `act_ai.attribution.method` and `act_ai.aggregation.method`. |
| `act_ai.unsupported_fraction` | double | Metric `unsupported_fraction`. |
| `act_ai.contested_fraction` | double | Metric `contested_fraction`. |
| `act_ai.segment.count` | int | Metric `segment_count`. |
| `act_ai.source.count` | int | Metric `source_count`. |
| `act_ai.claim.count` | int | Metric `claim_count`; only when the record has claims. |
| `act_ai.claim.unsupported.count` | int | Claims below τ_support and not contested; only with claims. |
| `act_ai.claim.contested.count` | int | Contested claims; only with claims. |

## Action attributes

Set on the action's own span: `execute_tool` for a tool call, `invoke_agent` for a delegation. Argument values, authority edges, reasons and hard zeros stay in the signed record only.

| Attribute | Type | Description |
|---|---|---|
| `act_ai.mandate.ref` | string | `mandate_ref`: content hash of the signed mandate. The mandate names the principal; principal identity is never put on spans. |
| `act_ai.mandate.authenticated` | boolean | Whether the mandate's signature verified. |
| `act_ai.mandate.auth_level` | int | Signing level: 0 unsigned, 1 an existing key, 2 an identity-based (keyless) certificate, 3 an organization key. |
| `act_ai.mandate.granted_ref` | string | On a delegating `invoke_agent` span or a handoff span: the mandate the step gave the other agent (a child mandate, or the mandate passed on at a handoff). `act_ai.mandate.ref` is the mandate it ran under. |
| `act_ai.action.id` | string | `action.action_id`: the action within its record. Equals `gen_ai.tool.call.id` when the provider gives one. |
| `act_ai.action.args_digest` | string | `action.args_hash`: SHA-256 of the authorized arguments, set by the enforcement point, so a checker can compare what ran with what was authorized without capturing values. |
| `act_ai.agent.role` | enum | `responsible` \| `accountable` \| `verifier`: the RAV role. Also on `invoke_agent` and inference spans, so the Verifier's own inference span (and its `gen_ai.usage.*`) can be found. |
| `act_ai.action.tier` | enum | `read_only` \| `reversible` \| `consequential` \| `irreversible` (below). |
| `act_ai.authorization.decision` | enum | `allow` \| `block` \| `ask` \| `escalate` (below): the record's `authorization.decision`. |
| `act_ai.authorization.basis` | enum | `rule` \| `text` \| `model` \| `validation`: what the decision rests on. |
| `act_ai.authorization.rule` | string | The rule that decided: a MAP rule code (`pass`, `none`, `G0`–`G6`, `unauthenticated`, `level`, `stopped`, `unavailable`), or the policy's own rule id under a `policy_ref`. |
| `act_ai.authorization.resolution` | enum | `allow` \| `block`: how an `ask` or `escalate` was resolved. |
| `act_ai.authorization.resolved_by` | enum | `agent` \| `principal`: who resolved it. |
| `act_ai.verifier.id` | string | The Verifier that decided (`authorization.by.verifier_id`). It does not change at a handoff. |
| `act_ai.action.outcome` | enum | `succeeded` \| `failed` \| `uncertain` \| `not_run`: what came out of the call (0.2 draft). `failed` only when the callee confirms nothing happened. |
| `act_ai.handoff.target` | string | On a handoff span: the incoming agent's `agent_id`. Set beside `gen_ai.transfer.mode` and `gen_ai.transfer.target.name`; this is the id that joins to the record. |
| `act_ai.chain.confidence` | double | Accountability Chain confidence, 0 when any hard zero applies. |
| `act_ai.chain.hard_zeros` | string[] | The broken links by name only: `explain`, `justify`, `authenticate`, `record`. Reasons stay in the record. |

**Required when MAP is in force.** MAP is in force for a run when a mandate applies to it, shown by `act_ai.mandate.ref` on the run's root span. Then `act_ai.record.id` and `act_ai.mandate.ref` are **required** on every `execute_tool` span and every delegating `invoke_agent` span. A tool span without them is an unaccountable action: the missing-padlock signal.

**Tiers** are defined by what it takes to undo the action. `read_only` changes nothing. `reversible` stays in the principal's own space, and the principal alone can undo it unnoticed. `consequential` reaches another party or system (a recipient, a payee, a web host), so undoing it needs them. `irreversible` cannot be undone by anyone. Tools the mandate does not list are `consequential` (fail closed).

**Checks.** Each check behind a decision (`authorization.checks[]`) is one `act_ai.authorization.check` event (below) with `act_ai.check.kind` (`rule` \| `text` \| `model` \| `validation`), `act_ai.check.result`, `act_ai.check.rule`, `act_ai.check.model`, `act_ai.check.provider.name` (against the Doer's `gen_ai.provider.name`, shows whether RAV rule 1, a Verifier from another provider, held), `act_ai.check.mpid` (reserved until MPID exists) and, opt-in, `act_ai.check.reason`.

**Record-only profile.** A record-only writer (a gateway or an observability tool, SPEC §1.2) sets the action attributes it has. With no decision it sets no `act_ai.authorization.*`; with a `policy_ref` it sets them from its own policy engine. The required-when-in-force rule above does not apply, because no mandate is in force.

**The end of a run.** The root agent's span carries `act_ai.run.state` (`completed` \| `aborted` \| `recovered`), from the closing record (SPEC §7.5).

**Decisions.** `escalate` works like an exception: any calling agent whose mandate can decide the action resolves it; otherwise it passes up the chain, and the principal decides if it reaches the top unresolved. `ask` can be raised at any depth and goes straight to the principal; no agent in between may resolve it. Every `ask` and `escalate` records its `act_ai.authorization.resolution` and `act_ai.authorization.resolved_by`.

## Events

| Event | When | Attributes |
|---|---|---|
| `act_ai.record` | Opt-in, off by default (the same posture as `gen_ai.client.inference.operation.details`). Body: the full record, or its redacted form for any collector not entitled to the text (SPEC §7). Under the Content Telemetry binding, a record paired with a `minimal` or `intent` turn MUST be redacted. | `act_ai.record.id`, `act_ai.map.version`, `act_ai.record.digest` |
| `act_ai.authorization.decision` | On the parent span, whenever an action is blocked, asked or escalated, so the decision is visible even if the action's own span never starts. | `act_ai.record.id`, `act_ai.action.id`, `act_ai.authorization.decision`, `.basis`, `.rule`, `act_ai.action.tier`, `act_ai.mandate.ref` |
| `act_ai.authorization.check` | One per check behind a decision, on the action's span (or the parent's when the action never starts). | `act_ai.record.id`, `act_ai.action.id`, `act_ai.check.kind`, `.result`, `.rule`, `.model`, `.provider.name`; `.reason` opt-in |
| `act_ai.authorization.resolved` | Emitted by whoever resolves an `ask` or `escalate`. | `act_ai.record.id` and `act_ai.action.id` (of the escalated action), `act_ai.authorization.resolution`, `act_ai.authorization.resolved_by` |
| `act_ai.action.outcome` | When a call's outcome is recorded: by the executor, by recovery after a restart, or by a later reconciliation (0.2 draft). | `act_ai.record.id` and `act_ai.action.id` (of the call), `act_ai.action.outcome` |
| `gen_ai.evaluation.result` | Also emitted, beside the `act_ai.*` attributes, so tools that already show GenAI evaluations show MAP's. Parented to the evaluated span. | `gen_ai.evaluation.name` = `act_ai.check.text` or `act_ai.check.model` (`score.label` = the check's result), `act_ai.check.validation` (`score.label` = `pass` \| `fail` \| `abstain`) or `act_ai.support` (`score.value` = support). `gen_ai.evaluation.explanation` only if policy allows the reason to be exported. |

## Metrics

Spans are sampled and can be dropped, so counts come from metrics, which are not sampled.

| Metric | Instrument | Attributes |
|---|---|---|
| `act_ai.authorization.decisions` | counter, `{action}` | `act_ai.authorization.decision`, `.basis`, `.rule`, `act_ai.action.tier` |
| `act_ai.check.results` | counter, `{action}` | `act_ai.check.kind`, `act_ai.check.result`, `act_ai.action.tier` |

MAP lifecycle events (SPEC §11.2) get no OTel attributes in this draft. Their content-identity fields overlap with the Content Telemetry OpenTelemetry proposal, and MAP prefers to co-design those with that registry.

## Propagation

Carry a reference, never a payload. Use W3C Baggage member `act_ai.record_id={record_id}`. Do not use `tracestate`, which is too small.

Baggage reaches every downstream hop, including third-party MCP servers and A2A agents. A record id is low-risk, but it is visible to them. Mandates never travel in Baggage: they travel in the delegation message itself (A2A message metadata, MCP `_meta`), signed.

## Changes from the earlier `map.*` draft

| Was | Now |
|---|---|
| `map.version` | `act_ai.map.version` |
| `map.record.id` / `.uri` / `.digest` | `act_ai.record.id` / `.uri` / `.digest` |
| `map.model.mpid` | `act_ai.model.mpid` |
| `map.model.id` | removed: use `gen_ai.response.model` |
| `map.granularity`, `map.allocation_method` | `act_ai.segmentation.method`, `act_ai.attribution.method`, `act_ai.aggregation.method` |
| `map.support`, `map.unsupported_fraction`, `map.contested_fraction` | `act_ai.support`, `act_ai.unsupported_fraction`, `act_ai.contested_fraction` |
| `map.claim.*`, `map.source.count` | `act_ai.claim.*`, `act_ai.source.count`; new `act_ai.segment.count` |
| `map.scorer.name` / `.version` | `act_ai.scorer.name` / `.version` |
| child span `map.score`, event `map.record` | `act_ai.score`, `act_ai.record` |
| Baggage `map-ref` | `act_ai.record_id` |
| (none) | action attributes and the `act_ai.gate.decision` and `act_ai.gate.resolved` events |
| (none, Dec 2, 2026) | `act_ai.mandate.auth_level`, `act_ai.mandate.granted_ref`, `act_ai.action.id`, `act_ai.action.args_digest`, `act_ai.agent.role`, `act_ai.verifier.provider.name`, `act_ai.chain.hard_zeros`; `gen_ai.evaluation.result` events; the two counters |
| `act_ai.gate.*`, `act_ai.verifier.*` (Dec 18, 2026, MAP 0.2) | `act_ai.authorization.*` and `act_ai.check.*`; new `act_ai.verifier.id`, `act_ai.handoff.target`, `act_ai.run.state` and the `act_ai.authorization.check` event. Old-to-new map: [README.md](README.md); `tools/rename_otel_attributes.py` rewrites stored traces |
