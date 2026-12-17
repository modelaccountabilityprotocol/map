# MAP-Core v0.1 — records and events

**Status:** Draft. `map_version` 0.x may change in breaking ways (see [CHANGELOG](CHANGELOG.md)). Version 1.0 requires two independent implementations.

**Revision of November 16, 2026.** Claims are now optional. Attribution works at one of three levels (citation, segment, claim), and an evidence edge attaches to a segment or to a claim (§1, §3, §5, §8, §9, §11.3, §13). The base URL is `https://modelaccountabilityprotocol.io`. This builds on the revision of October 15, 2026 (pluggable attribution and aggregation methods, citation-based attribution, W3C selectors for non-text content, claim `form` and `category`). The schemas, validator, fixtures and OTel attributes carry the new base URL but do not match the rest of this text yet.

The key words MUST, MUST NOT, SHOULD, SHOULD NOT and MAY are to be read as described in RFC 2119 and RFC 8174 when, and only when, they appear in all capitals.

---

## 1. Scope

MAP-Core defines two things:

- A **record** says how well one model output is supported by the content placed in the model's context. It *qualifies* the support (which chunks support, qualify, refute or only mention each part of the output, and how the output uses them) and *quantifies* it (how strongly, what share of the grounding each chunk is owed, and how much of the output is supported, unsupported or contested).
- **Events** report what happened to content during an agent interaction (retrieved, ingested, cited, presented, engaged) and what a scorer measured about the output (scored, attributed, contested, citation verified).

Attribution is done by a named **attribution method**, run by an identified model. Its results are summarized by a named **aggregation method**, also run by an identified model (§5). Either measurement can come from any party.

The part of the output that is scored against a chunk is called a **unit**. A unit is a segment or a claim. v0.1 covers three levels of attribution, and all three use the same record shape:

| Level | Unit | What is scored |
|---|---|---|
| **Citation** | A segment: the span of output a citation points at. | Each citation is one edge from the cited segment to the cited source. |
| **Segment** | A segment: the response, a paragraph or a sentence. | Each (segment, chunk) pair. |
| **Claim** | A claim extracted from the output. | Each (claim, chunk) pair. |

**Claims are optional.** A record at the citation or segment level has no claims. Only the claim level requires them. Every level produces the same core metrics (§5.3), so a consumer can read the support for an output without knowing, or caring, whether claims were extracted.

Outputs and sources may be text, media (image, audio, video) or structured data (tables, JSON). Positions in either are expressed with W3C Web Annotation selectors (§4).

MAP-Core is written for the people who build and use agents: developers checking grounding, users deciding whether to trust an answer, and the operators who settle with publishers. It makes its own choices. Where another specification already has a good answer (text offsets, hashing, privacy levels, selectors), MAP adopts it on purpose and states it here as a MAP rule, so that MAP does not depend on that specification.

Other systems connect through **bindings** (§12). A binding maps MAP onto another format and may add namespaced members, but it never changes the meaning of a core field. The first binding is [Content Telemetry 1.0](bindings/content-telemetry/README.md) (SPUR Coalition), with a reference tool, `mactp-ct` (in the MAP Python SDK; `map-spur` in `map-validate` until December 8, 2026), that produces the CT view of MAP data.

Out of scope for v0.1: model persistent identifiers (MPID), trust credentials (MAP-Trust), agent action chains (MAP-Action), and compensation or settlement values. Fields for the first two are reserved (§3.4).

## 2. Documents

| Document | Schema | Purpose |
|---|---|---|
| Record | [`schemas/0.1/record.schema.json`](schemas/0.1/record.schema.json) | The normalized claim/evidence graph. The artifact of record. |
| Event | [`schemas/0.1/event.schema.json`](schemas/0.1/event.schema.json) | One lifecycle or measurement event (§11). Streams are JSON Lines. |
| Inline annotation | [`schemas/0.1/claim-ref.schema.json`](schemas/0.1/claim-ref.schema.json) | `map_claim_ref`: a thin anchor in a response's annotation array. |
| Binding schemas | [`schemas/0.1/bindings/`](schemas/0.1/bindings) | Members and artifacts defined by bindings (§12). |

Schema `$id`s live under `https://modelaccountabilityprotocol.io/schemas/{version}/`. JSON Schema draft 2020-12.

**Split rule.** Anchors are positional and go inline. The graph is relational and goes in the record. An annotation MUST NOT carry sources, chunks or evidence. Inlining them duplicates shared chunks and makes contributions unsafe to sum. Events carry summaries and a reference to the record, never the graph.

## 3. The record

### 3.1 Top level

| Field | Req | Notes |
|---|---|---|
| `map_version` | ✓ | `"0.1"`. |
| `record_id` | ✓ | ULID. Unique per issuer. |
| `issued_at` | ✓ | RFC 3339. |
| `attribution` | ✓ | The attribution method, the model that ran it, and its parameters (§5.2). |
| `aggregation` | ✓ | The aggregation method, the model that ran it, and the record-level metrics (§5.3). |
| `segmentation` | | How the output was cut into segments. `method` is `response`, `paragraph`, `sentence`, `citation-scope` or `custom`. `by` is `provider` when the boundaries are the model provider's citation scopes, and `producer` otherwise. SHOULD be present when `by` would be `producer`. |
| `redacted` | | `true` for the redacted form (§7). |
| `model` | ✓ | The model whose output is attributed (§3.4). |
| `context` | | Join keys `session_id`, `turn_id`, `output_id` (§6). |
| `output` | | `output_ref` (opaque pointer), `content_hash`, size (§4.3), and `parts` when the output has more than one part (e.g. text and an image). Each part has `part_id`, `media_type`, `content_hash` and a size. The output content itself is never in the record. |
| `segments`, `sources`, `chunks`, `evidence` | ✓ | The normalized collections (§3.2). |
| `claims` | | Present only when the attribution method works at the claim level (§5.1). Absent or empty otherwise. |
| `trust_refs` | | Reserved. MUST be empty. |
| `attestation` | | §3.5. |
| `bindings` | | Binding members (§12). Also allowed on sources and evidence edges. |
| `extensions` | | Vendor data. Consumers MUST ignore unknown keys. |

### 3.2 Collections

- **segments**: spans of the output. Each has a `selector` (§4.1) into one output part, `part_id` (MAY be omitted when the output has one part), `media_type` (default `text/plain`), `excerpt_hash`, and the segment metrics `support`, `unsupported_fraction` and `contested_fraction`, which the aggregation method computes. A segment with no `selector` covers its whole part. Segments of the same part MUST NOT overlap. When their selectors are text or byte positions, they MUST also be in order.

  A segment is scored in one of two ways, fixed by the attribution method:
  - **directly** (citation and segment levels): evidence edges name the segment. The segment carries `unattributed` and `contested` as a claim would, and MAY carry a `stance_summary`. It has no `claim_ids`.
  - **through its claims** (claim level): the segment lists its `claim_ids`, and its metrics are computed from those claims.

  A segment MAY have no edges and no claims (e.g. "Here is what I found."). The producer marks such a segment `scored: false`, and it is excluded from record metrics. An unmarked segment with no supporting edge counts as unsupported.
- **claims** (optional): an attributable unit of the output, finer than or different from a segment, of any modality. Used only at the claim level. The attribution method fixes how claims are derived (§5.1). Each claim has:
  - a `form` (below) and a `claim_hash`;
  - one or more `anchors` into segments, each a `segment_id` plus an optional `selector` (no selector means the whole segment);
  - the claim scores `support`, `unattributed`, `contested`, and an optional `stance_summary`;
  - an optional `category`: `factual`, `numeric`, `causal`, `temporal`, `comparative`, `opinion` or `other`.

  A claim MAY anchor into several segments. When a record has claims, a segment's `claim_ids` MUST equal the set of claims anchored in it.

  | `form` | The claim is | Carries | `claim_hash` is over |
  |---|---|---|---|
  | `span` | A verbatim span of the output, in any modality: a whole segment or part of one. | Exactly one anchor. `text` is optional, and allowed only for text spans. | The anchored content (§4.2). |
  | `text` | A statement derived from the output: a restatement or decomposition of what it asserts, or a description of non-text content or of one aspect of it. | `text`. | The `text`. |
  | `resource` | An external resource that the output references or embeds. | `resource`: `iri`, and optionally `media_type`, `content_hash` and `metadata`. | `resource.content_hash` when present, otherwise the JCS form of `{iri, metadata}`. |

  Every form anchors into the output, so that claims can be rendered and rolled up. A `text` claim anchors to what it restates or describes. A `resource` claim anchors to where the output references or embeds the resource. For a `span` claim that covers a whole segment, `claim_hash` equals the segment's `excerpt_hash`. The forms follow the W3C Web Annotation model: an anchor is a target (a source plus a selector), a `text` claim is a textual body, and a `resource` claim is a specific resource.
- **sources**: a document, identified by `source_id` and, where known, `content_url` (an IRI), `content_id` and `content_version`. `tier` says who put it in context: `system`, `operator`, `user`, `retrieved` (default) or `tool`. `rights` carries `publisher`, `holder_isni`, `license`, and the opaque `license_ref` and `terms_ref`, which MUST be passed through unchanged. Provider-native citation objects (`url_citation`, `file_citation`, `char_location`, …) MAY be embedded unchanged in `locators`. Locators are pointers, not identity.
- **chunks**: the part of a source that was placed in the generation context or offered to the model as a reference. `scope` is one of:
  - `whole`: the entire source, with no `selector`. This is the default at the citation level.
  - `excerpt`: a selected range of the source, such as text, a page range or a time range.
  - `region`: a spatial or structural part, such as an image area, table cells or a JSON subtree.

  `excerpt` and `region` chunks MUST have a `selector` (§4.1) into the source. Every chunk has a `content_hash` (§4.2), a `media_type` (default `text/plain`) and a size (§4.3). `text` is optional, and is absent in the redacted form.
- **evidence**: one edge per (unit, chunk) pair that was scored. An edge names its unit with exactly one of `segment_id` or `claim_id`. Each edge has a `stance`, an `entailment` score and a `contribution` score, and MAY have a `usage` and a `citation_ref` (§6). A record MUST NOT mix the two: either every edge names a segment, or every edge names a claim.

### 3.3 Stance, usage and scores

An edge describes the relation between a chunk and a unit (a segment or a claim) on two independent axes. In the tables below, "the unit" is whichever the edge names.

**Stance**: what the chunk does to the unit's truth.

| Stance | Meaning |
|---|---|
| `supports` | The chunk entails the unit. |
| `qualifies` | The chunk supports the unit but carries a scope or condition the unit drops. |
| `refutes` | The chunk contradicts the unit. |
| `mentions` | Topically related; does not bear on the unit's truth. |
| `insufficient` | Scored; settles nothing. |

**Usage** (optional): how the output uses the chunk's content, as measured.

| Usage | Meaning |
|---|---|
| `quote` | The output reproduces a span of the chunk verbatim. |
| `paraphrase` | The output restates the chunk's content in other words, in the same language. |
| `translation` | The output restates the chunk's content in another language. |
| `reference` | The output points to the source without restating its content. |
| `rebuttal` | The output reports the chunk's content in order to dispute or correct it. |

The axes do not determine each other. A rebuttal of a source is usually scored `refutes` (the source contradicts what the output asserts), but "Reuters reported X" is `supports` from Reuters even when the output goes on to dispute X. Absent `usage` means the scorer did not classify it.

The schema accepts all five stances. A v0.1 baseline scorer is expected to emit only `supports`, `refutes` and `insufficient`, and MAY omit `usage`.

- **`entailment`** ∈ [0,1]: how strongly the chunk bears on the unit, independent of every other chunk. It is not normalized, so several chunks may each score 0.9.
- **`contribution`** ∈ [0,1]: the share of the unit's grounding owed to this chunk. Contributions MUST sum to ≤ 1 over the scope the attribution method declares (per unit unless stated, §5.1). For per-unit methods, the unit's `unattributed` MUST equal 1 − that sum. Edges whose stance is not `supports` or `qualifies` MUST have `contribution` 0. How citation-level methods record a citation whose stance nobody has assessed is open (§13, O1).

**Metrics.** `unsupported_fraction` means *no source underwrites this* (retrieve more or hedge). `contested_fraction` means *a source argues against this* (stop or escalate). They MUST NOT be merged (§5.3).

### 3.4 Model identity (interim)

```json
"model": { "provider": "anthropic", "id": "claude-sonnet-4-5-20250929", "id_scheme": "provider", "mpid": null }
```

`model.id` is the raw provider string. Open-weight models SHOULD add `weights_digest` and/or a `purl` (e.g. `pkg:huggingface/org/name@sha`). `mpid` is reserved and MUST be `null` in v0.1. Producers will fill it once MPID tooling exists. The record shape will not change.

### 3.5 Attestation

`attestation` is optional. Unsigned records SHOULD set `issuer` to `"self"` or to the name of the attributing model. The models that produced the scores are named in `attribution.model` and `aggregation.model` (§5), not here. A signed record carries `issuer` as a DID (e.g. `did:web:…`) and `signature` as a detached JWS over the JCS form (RFC 8785) of the record with `attestation.signature` removed. Signing becomes mandatory at a later conformance level.

## 4. Spans, selectors and hashes

### 4.1 Selectors

Positions in outputs and in sources use the selectors of the W3C Web Annotation Data Model. A selector is an object with a `type` and the members that type defines.

| Content | Selector | Example `value` / members |
|---|---|---|
| Text | `TextPositionSelector`: `start`, `end` in Unicode code points | `"start": 0, "end": 118` |
| Any byte stream | `DataPositionSelector`: `start`, `end` in bytes | `"start": 2048, "end": 4096` |
| Audio, video | `FragmentSelector`, `conformsTo` Media Fragments (`http://www.w3.org/TR/media-frags/`) | `"t=12.5,30"` |
| Image region | `FragmentSelector` with Media Fragments `xywh=`, or `SvgSelector` for other shapes | `"xywh=percent:10,20,40,30"` |
| JSON | `FragmentSelector`, `conformsTo` RFC 6901 (JSON Pointer) | `"/rows/3/price"` |
| CSV and tables | `FragmentSelector`, `conformsTo` RFC 7111 | `"row=4-6"` |
| Paged documents | `FragmentSelector`, `conformsTo` RFC 8118 (PDF fragments) | `"page=7"` |

`TextPositionSelector` offsets are code points with no normalization. `RangeSelector` and `refinedBy` MAY combine selectors (e.g. a text position within page 7). Other Web Annotation selector types MAY be used. A consumer that does not understand a selector MUST still accept the record, and treats the span as opaque.

A selector on a segment or an anchor is relative to the output part, not to the enclosing segment. A validator checks that an anchor lies inside its segment when both use the same position selector type.

### 4.2 Hashes

- Hashes are `sha256:{lowercase hex}`.
- Text is hashed over the UTF-8 bytes of the exact text. JSON values are hashed over their JCS form (RFC 8785). Other content is hashed over its exact bytes.
- `segments[].excerpt_hash` is the hash of the content the segment selects.
- `chunks[].content_hash` is the hash of the exact content placed in context. When the agent chunked a source, it is the chunk hash, not the document hash. For a `whole` chunk, it is the hash of the whole source as given to the model.
- When the selected content cannot be extracted as exact bytes (an image region, or a time range of compressed audio), the hash is over the whole part or source, and the selector identifies the region within it.
- When `text` is present, the hash and `chars` MUST match it.

### 4.3 Sizes

Text sizes are `chars` (code points). Other content uses `bytes`, plus an optional `duration_ms` for audio and video.

The text rules (code points, SHA-256 over UTF-8) are the same as Content Telemetry 1.0's by design, so the two formats' hashes and counts can be compared without conversion. They are MAP's rules, and stay MAP's if CT changes.

## 5. Attribution and aggregation methods

A record is produced in two stages. Each stage is a named method run by an identified model:

- **Attribution** produces the claims, each edge's stance, entailment and contribution, and the claim scores.
- **Aggregation** produces the segment metrics and the record-level metrics from the attribution output.

Naming both lets any party supply either measurement. It also lets publishers see, and contest, exactly how a number was produced.

### 5.1 Method registry

Methods are named `{name}/v{n}` and listed in the MAP method registry. A registry entry MUST declare:

- **for an attribution method:**
  - its level (`citation`, `segment` or `claim`), which fixes the unit its edges name;
  - the segmentation it expects or produces;
  - for the claim level, how claims are derived, including which `form`s it emits and how they are anchored;
  - the stances and usages it emits;
  - what contributions are normalized over (per unit unless stated otherwise);
  - its parameters and their defaults.
- **for an aggregation method:** the metrics it produces and their definitions, its metrics schema, and its parameters and their defaults.

The method fixes the level and how any claims are derived, so records carry no separate level or claim-mode field. A record MUST carry in `params` every parameter whose value differs from the registry default. A method that is not registered MAY be named by an absolute URI that resolves to its declaration. Such records are valid, but a validator cannot recompute their figures. Consumers MUST NOT sum or compare contributions across records with different attribution methods or parameters.

### 5.2 Attribution

```json
"attribution": {
  "method": "proportional-entailment/v0",
  "model": { "name": "map-baseline", "version": "0.1.0" },
  "params": {}
}
```

`model.name` is required. `model` also takes the members of §3.4 where they apply, so the attributing model can later carry an MPID.

#### 5.2.1 `proportional-entailment/v0` (claim level)

Declares the following:

- **Level:** claim.
- **Claims:** `span` claims, one per sentence, each anchored to its whole segment.
- **Stances:** `supports`, `refutes` and `insufficient`.
- **Contributions:** normalized per claim.
- **Parameter:** τ_contest = 0.5.

For each claim:

1. **Dedup.** Group the claim's edges by (stance, chunk `content_hash`). Identical chunks from different sources (syndicated copy) form one group. A group's weight is the maximum entailment among its edges.
2. Let *S* be the groups with stance `supports` or `qualifies`, and *R* the groups with stance `refutes`. Let s_max = max weight over *S* and r_max = max weight over *R* (0 if empty).
3. `claim.support` = max(0, s_max − r_max). `claim.contested` = (r_max ≥ τ_contest). `claim.unattributed` = 1 − `claim.support`.
4. Each group g in *S* gets support × w_g / Σ_S w. The group's share is split equally among its edges. All other edges get 0.
5. `stance_summary` counts edges (before dedup) per stance. Zero counts MAY be omitted.

#### 5.2.2 `segment-entailment/v0` (segment level)

Declares the following:

- **Level:** segment. No claims.
- **Segmentation:** `response`, `paragraph` or `sentence`, named in `segmentation.method`.
- **Stances:** `supports`, `refutes` and `insufficient`.
- **Contributions:** normalized per segment.
- **Parameter:** τ_contest = 0.5.

The computation is §5.2.1 with "segment" in place of "claim": dedup, `support`, `contested`, `unattributed`, contributions and `stance_summary` are computed per segment from the edges that name it, and written on the segment.

#### 5.2.3 `citation/v0` (citation level, provisional)

The structure is fixed:

- **Level:** citation. No claims.
- One segment per cited span. Segments are the provider's citation scopes (`segmentation.by` = `provider`) unless the producer re-segments the output.
- One `whole` chunk per cited source.
- One edge per citation, from the cited segment to the cited chunk. `citation_ref` names the `content_cited` event or the host-native citation.

An edge's stance, entailment and contribution, and what contributions are normalized over, are still open (§13, O1–O3). Until they are settled, `citation/v0` records are informative, and validators check their structure only.

### 5.3 Aggregation

```json
"aggregation": {
  "method": "segment-mean/v0",
  "model": { "name": "map-baseline", "version": "0.1.0" },
  "metrics": { "support": 0.82, "unsupported_fraction": 0.1, "contested_fraction": 0.0, "segment_count": 9, "claim_count": 12, "source_count": 4 }
}
```

Every record MUST carry these core metrics, whatever the method and whatever the level, so that records from different attribution and aggregation models can be read side by side:

| Metric | Meaning |
|---|---|
| `support` | Overall support for the output, in [0,1]. |
| `unsupported_fraction` | Share of the output that no source underwrites (retrieve more, or hedge). |
| `contested_fraction` | Share of the output that a source argues against (stop, or escalate). |
| `segment_count` | Number of scored segments. |
| `source_count` | Number of sources. |

`claim_count` (the number of claims) MUST be present when the record has claims, and MUST be absent otherwise.

`unsupported_fraction` and `contested_fraction` MUST NOT be merged. A method MAY add metrics. Added metrics MUST be described by the JSON Schema named in `metrics_schema` (a URI) together with `metrics_schema_digest`, unless the method's registry entry already names that schema.

#### 5.3.1 `segment-mean/v0`

Parameter: τ_support = 0.5.

Segment metrics depend on how the segment is scored (§3.2):

- **Through its claims** (n > 0 claims): `support` = the mean claim support; `contested_fraction` = (contested claims) / n; `unsupported_fraction` = (claims that are not contested and have support < τ_support) / n.
- **Directly:** `support` is the segment's own support from the attribution method; `contested_fraction` is 1 if the segment is contested and 0 otherwise; `unsupported_fraction` is 1 if the segment is not contested and has support < τ_support, and 0 otherwise.

Segments marked `scored: false` get 0 for all three and are left out of the record metrics.

Record metrics: the three fractions are means over the scored segments. When every such segment is text, they are weighted by the segment's `chars`. Otherwise every segment weighs the same. `segment_count` = the number of scored segments, `source_count` = |sources|, and `claim_count` = |claims| when the record has claims.

Usage does not enter attribution or aggregation in v0.1. Producers SHOULD round scores to 4 decimal places. Validators compare with tolerance 1e-3. The reference implementation of both §5.2.1 and §5.3.1 is [`src/map_validate/alloc.py`](src/map_validate/alloc.py).

## 6. Identifiers and joins

- `context.session_id`, `turn_id` and `output_id` are opaque strings assigned by the emitter. The same values appear on MAP events, so a record joins to the events of the turn and output it scores.
- `segments[].output_element_id` names the element of the output (passage, card, caption) that holds the segment.
- `evidence[].citation_ref` is the `event_id` of the `content_cited` event (§11) that this edge verifies, or a host-native citation id when there is no MAP event.
- Event `citation_ref` and `presentation_ref` (§11) refer to other events by `event_id`.

MAP does not constrain identifier formats beyond this. A binding that needs a particular format (CT requires UUIDs) derives it (see the binding).

## 7. Redacted form

A redacted record sets `redacted: true`. It omits `claims[].text`, `claims[].resource.iri`, `claims[].resource.metadata`, `chunks[].text`, and any embedded media. It keeps every selector, hash, stance and score, so anyone who holds the original content can still verify it. Producers SHOULD serve the redacted form to parties not entitled to the content, and MAY keep the full record behind an access-controlled reference. A binding MAY require the redacted form in specific cases (CT does, at its `intent` and `minimal` privacy levels).

## 8. Validation

`map-validate` checks the schema, then these rules. Each failure has a stable code. Every rule except `MAP-RECOMPUTE` applies to every method. `MAP-RECOMPUTE` applies only to methods with a reference implementation (in v0.1, `proportional-entailment/v0`, `segment-entailment/v0` and `segment-mean/v0`).

| Code | Rule |
|---|---|
| `MAP-SCHEMA` | Fails the JSON Schema. |
| `MAP-VERSION` | Unknown `map_version`. |
| `MAP-ID-DUP` | Duplicate id within a collection; two edges for the same (unit, chunk); a duplicate `event_id` in a session. |
| `MAP-REF-DANGLING` | Reference to a segment, claim, source, chunk, output part or event that does not exist, or that names an event of the wrong type. |
| `MAP-REF-CONTENT` | A presentation names a citation, or an engagement names a presentation, about different content. |
| `MAP-SELECTOR` | A position selector with `start ≥ end`; overlapping segments in one part, or position-selector segments out of order; an anchor outside its segment (same selector type); `chars` or `bytes` not matching the content. |
| `MAP-SEGMENT-CLAIMS` | In a record with claims, a segment's `claim_ids` does not match the claims anchored in it. |
| `MAP-EDGE-UNIT` | An edge names both a segment and a claim, or neither; a record mixes segment edges and claim edges; the edges' unit does not match the attribution method's level; a record has claims but its method is not at the claim level. |
| `MAP-CLAIM-FORM` | A claim's members do not match its `form`: a `span` claim with more than one anchor, or with `text` on a non-text span; an unredacted `text` claim without `text`; a `resource` claim without `resource`. |
| `MAP-CHUNK-SCOPE` | A `whole` chunk with a selector, or an `excerpt` or `region` chunk without one. |
| `MAP-HASH` | A hash does not match the content it covers. |
| `MAP-METHOD` | `attribution.method` or `aggregation.method` is neither registered nor an absolute URI, or `params` names a parameter the registered method does not declare. |
| `MAP-METRICS` | A core metric is missing; `claim_count` is present without claims or missing with them; or added metrics fail `metrics_schema`. |
| `MAP-ALLOC-NONSUPPORT` | A non-supporting edge has contribution > 0. |
| `MAP-ALLOC-SUM` | Contributions sum to > 1 over the method's normalization scope, or (for per-unit methods) the unit's `unattributed` ≠ 1 − sum. |
| `MAP-RECOMPUTE` | A derived value disagrees with the reference implementation of its method (§5). Replaces `MAP-ROLLUP`. |
| `MAP-BINDING` | A known binding member fails its binding schema (§12). |
| `MAP-CT-PRIVACY` | Content Telemetry binding: the paired CT turn is `minimal`/`intent` but the record carries content. |

## 9. Inline annotation

`map_claim_ref` carries either `start_index` and `end_index` (text output) or a `selector` (§4.1, non-text output), plus `segment_id`, `support`, `unsupported`, `contested` and `record_uri`, and `claim_ids` when the record has claims. The annotation keeps its v0.1 name although it now anchors a segment with or without claims; renaming it is open (§13, O6). Hosts that define annotation offsets (e.g. UTF-16 or bytes) use their own convention for `start_index` and `end_index`. Otherwise offsets are code points. Normative bindings to specific APIs (Open Responses, Anthropic citations, Gemini grounding, MCP `_meta`) are out of scope for v0.1.

## 10. OpenTelemetry

See [otel/attributes.md](otel/attributes.md) and the machine-readable [otel/attributes.yaml](otel/attributes.yaml). MAP attributes use the `act_ai.*` namespace (Accountable AI; it replaces the earlier `map.*` draft, Dec 1, 2026). They put a summary of a record on spans: the record reference, the core metrics (§5.3) and the attribution, aggregation and segmentation methods for content, and the mandate reference, tier, gate decision and its resolution, and Verifier verdict for actions. Model, response, tool-call, conversation and agent identity reuse the OpenTelemetry GenAI attributes (`gen_ai.*`) and are not redefined. Telemetry is sampled and can be dropped, so the record, not the span, is the receipt. Propagate a reference only: W3C Baggage `act_ai.record_id`.

When a mandate applies to a run (`act_ai.mandate.ref` on the run's root span), `act_ai.record.id` and `act_ai.mandate.ref` are REQUIRED on every `execute_tool` span and every delegating `invoke_agent` span; a tool span without them is an unaccountable action. A MAP-Action record carries the provider's tool-call id (`action.tool_call_id`), so records join spans on `gen_ai.tool.call.id` even when the framework, not a MAP adapter, created the span. Decision and verdict counts are also emitted as metrics (`act_ai.gate.decisions`, `act_ai.verifier.verdicts`), and verdicts as `gen_ai.evaluation.result` events (Dec 2, 2026).

## 11. Events

### 11.1 Envelope

| Field | Req | Notes |
|---|---|---|
| `map_version` | ✓ | `"0.1"`. |
| `event_id` | ✓ | Unique within the session. UUID or ULID RECOMMENDED. |
| `type` | ✓ | §11.2 or §11.3. |
| `timestamp` | ✓ | RFC 3339. UTC SHOULD be used. |
| `observer` | | `agent`, `origin`, `edge`, `index` (lifecycle) or `scorer` (measurement). Required on `content_retrieved`. |
| `session_id`, `turn_id`, `output_id`, `output_element_id` | | Join keys (§6). |
| `content_url`, `content_id` | | Content identity. Content events MUST carry at least one. `content_url` is an IRI. |
| `rights` | | As on sources (§3.2). |
| `citation_ref`, `presentation_ref` | | References to other events by `event_id`. |
| `model`, `turn` | | Turn events only. `model` is the §3.4 object. |
| `record` | | Measurement events only, and required there: `{record_id, ref, digest}` where `digest` is SHA-256 over the JCS form of the record served at `ref`. |
| `data` | | Type-specific (below). |
| `bindings`, `extensions` | | §12; vendor data. |

### 11.2 Lifecycle events

Lifecycle events are claims by the system that did the work. A scorer MUST NOT emit them.

| Type | Meaning | Required |
|---|---|---|
| `content_retrieved` | Content fetched by, or served to, the agent. | `observer`, content identity |
| `content_ingested` | Content entered the generation model's context. Content used only for selection (embedding search, re-ranking, routing) is not ingested. | content identity, `data.scope` (`session` \| `turn`) |
| `content_cited` | The output explicitly associates the content with an output element. | `output_id`, content identity |
| `content_presented` | Content or a reference to it was made perceivable to a recipient. | `output_id`, content identity, `data.presentation_kind`, `data.presentation_type` |
| `content_engaged` | An observable action on a presentation. | `presentation_ref`, content identity, `data.engagement_type` |
| `turn_started`, `turn_completed` | A query arrived; the response finished. | `turn_id`, `turn` |

**Why "ingested".** MAP keeps three things apart that are often all called grounding: content *entering the context* (`content_ingested`), the output being *supported by* content (a measurement: `content_attributed`), and the output *citing* content (`content_cited`). An answer can ingest a source and never rely on it, rely on a source it never cites, or cite a source that refutes it. Only measurement can tell these apart.

`content_ingested` data: `scope`, `tier`, `chunk_id`, `content_hash`, `chars`, `tokens`, `cached`, `provenance` (`agent_fetched` requires `cached: false`, `agent_cached` requires `cached: true`, `third_party_sourced`), `content_version`, `content_last_modified`, `media_type`. `content_cited` data: `usage` (§3.3, the emitter's own classification), `position`, `chunk_id`, `claim_ids`, `content_hash`, `excerpt_hash`, `excerpt_chars`, `excerpt_tokens`, `media_type`. `turn` fields: `privacy_level`, `query_text`, `response_text`, `query_intent`, `response_type`, `response_mode`, `topics`, `query_tokens`, `response_tokens`, `ad_rendered`. A turn MUST NOT carry a field above its `privacy_level`; MAP adopts CT 1.0's privacy table (§5.5) for this. Retrieval, presentation and engagement data use CT 1.0 §6.1–6.3 and §6.6–6.7 field names.

Where these names and values match Content Telemetry, that is a deliberate alignment. They are defined here.

### 11.3 Measurement events

Measurement events are computed by a scorer from a record. They MUST carry `record` and `output_id`, and `observer` MUST be `scorer`. They summarize; the record is authoritative.

| Type | One per | data |
|---|---|---|
| `output_scored` | record | `attribution_method`, `aggregation_method`, `segmentation_method` (when the record has one), and the core metrics (§5.3). |
| `content_attributed` | chunk with a supporting edge of contribution > 0 | `chunk_id`, `source_id`, `content_hash`, `segment_ids`, `max_entailment`, `contribution` (sum over the units it supports), `share` (contribution / number of scored units: `claim_count` at the claim level, `segment_count` otherwise; sums to ≤ 1 over a record), `cited` (whether a `content_cited` event of the output links to the chunk). All required. `claim_ids` is added when the record has claims. |
| `content_contested` | chunk with a refuting edge ≥ τ_contest | `chunk_id`, `source_id`, `content_hash`, `segment_ids`, `max_entailment`; `claim_ids` when the record has claims. |
| `citation_verified` | `content_cited` event of the scored output | `citation_ref`; `verdict`, `claimed_usage`, `measured_usage`, `stance`, `entailment`, `segment_ids`, `chunk_id`; `claim_ids` when the record has claims. |

The edges a citation is verified against are those whose `citation_ref` names it. If there are none: the edges whose chunk matches the citation's `chunk_id` (else `content_hash`, else source identity), restricted to the units in the segments the citation points at (`claim_ids` when present, else `excerpt_hash`, else `output_element_id`).

The verdict is the first rule that applies:

| # | Verdict | Rule |
|---|---|---|
| 1 | `no_evidence` | No edge links the citation to the record. |
| 2 | `consistent` | The citation's claimed usage is `rebuttal` and a refuting edge exists. |
| 3 | `consistent` or `usage_mismatch` | A supporting edge exists. Take the one with the highest entailment. `usage_mismatch` when both the claimed and the measured usage are known and map to different citation categories (e.g. claimed `quote`, measured `paraphrase`); otherwise `consistent`. |
| 4 | `refuted` | A refuting edge with entailment ≥ τ_contest exists. |
| 5 | `unsupported` | Anything else: only `mentions`, `insufficient`, or weak refuting edges. |

The reference derivation is `mactp.integrations.content_telemetry.derive_measurements` (was `map_validate.spur.derive_measurements` until December 8, 2026).

### 11.4 Streams

A stream is a JSON Lines file of events. Within a session, `event_id` MUST be unique, and `citation_ref` and `presentation_ref` MUST resolve to a `content_cited` and `content_presented` event respectively, about the same content (no conflicting `content_url` or `content_id`). `map-validate FILE.jsonl` checks a stream.

## 12. Bindings

A binding maps MAP records and events onto another format. It is a separate document under [`bindings/`](bindings) and MAY:

- define a member under `bindings.{name}` on records, sources, evidence edges and events, with a schema in `schemas/{version}/bindings/{name}/`, for values that exist only because of the other format;
- add validation rules, with codes prefixed `MAP-{NAME}-`;
- define a projection and a reference tool.

A binding MUST NOT change the meaning of a core field or make a core-optional field required for core conformance. Consumers MUST ignore unknown binding members. A record or event that is valid MAP stays valid if every `bindings` member is removed.

| Binding | Document | Tool |
|---|---|---|
| `ct`: Content Telemetry 1.0 (SPUR Coalition) | [bindings/content-telemetry/README.md](bindings/content-telemetry/README.md) | `mactp-ct` (MAP Python SDK) |

## 13. Open issues

- **O1. Stance of an unassessed citation.** A citation-level method may record a citation that nobody has checked. This edge needs some way to say "asserted, not assessed", which the current stance vocabulary and the rule "only `supports`/`qualifies` carry contribution" do not allow.
- **O2. Source weighting.** How citation-level methods weight sources or domains: inline weights, or a `weight_scheme` plus a `weights_ref` and digest.
- **O3. Normalization and counting.** What citation contributions add up to 1 over (citation, segment or response); whether repeated citations of one source count once; whether to add an `uncited_fraction` metric.
- **O4. URL-only citations.** Whether `content_hash` may be absent when only a URL was cited and the content given to the model is unknown, with dedup falling back to the canonical URL.
- **O5. Compensation.** Per-source compensation values (tokens or currency) are deferred beyond v0.1.
- **O6. Names that say "claim".** `map_claim_ref` and `claim-ref.schema.json` now anchor a segment whether or not it has claims. Whether to rename them (e.g. `map_support_ref`) before 1.0.
- **O7. Mixed levels.** v0.1 forbids mixing segment edges and claim edges in one record. Whether a record may score some segments directly and others through claims.
- **O8. Agent responses and MAP-Action.** How an agent's final response, intermediate outputs and tool calls are captured, and what MAP-Action shares with MAP-Core (envelope, model identity, hashes, attestation, events) as opposed to what it defines itself (mandate, action, gate, verifier).
