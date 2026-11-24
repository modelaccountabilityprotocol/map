# Changelog

**0.x versions may change in breaking ways.** Every breaking change bumps `map_version`. The validator keeps schemas and fixtures for every published version, so `map-validate` can check older records.

## 0.1 — unreleased

First draft of MAP-Core.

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
- OpenTelemetry `map.*` attributes (draft; to be coordinated with the CT OTel registry).
- `map-validate` CLI with stable error codes; validates `.jsonl` event streams (`MAP-REF-CONTENT`, event-level `MAP-ID-DUP`/`MAP-REF-DANGLING`, `MAP-BINDING`).
