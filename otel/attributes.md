# OpenTelemetry attributes (draft)

MAP attributes carry **MAP measurements**: support, unsupported and contested fractions, contribution, and the record reference. MAP lifecycle events (SPEC §11.2) are not given OTel attributes in v0.1. Their content-identity fields overlap with the Content Telemetry OpenTelemetry proposal (`proposal/opentelemetry-semantic-conventions`, status *discussing*), and MAP prefers to co-design those with that registry rather than ship a parallel set.

Machine-readable form: [`attributes.yaml`](attributes.yaml). All attributes are **experimental**.

## Span attributes

Set these on the span that produced the scored output (e.g. the `gen_ai` inference span), or on a child `map.score` span.

| Attribute | Type | Description |
|---|---|---|
| `map.version` | string | `map_version` of the record, e.g. `0.1`. |
| `map.record.id` | string | `record_id` (ULID). |
| `map.record.uri` | string | Resolvable URI of the record, if published. |
| `map.record.digest` | string | `sha256:…` JCS digest (the `record.digest` of measurement events). |
| `map.granularity` | string | `response` \| `sentence`. |
| `map.allocation_method` | string | e.g. `proportional-entailment/v0`. |
| `map.scorer.name` | string | e.g. `map-baseline`. |
| `map.scorer.version` | string | Scorer version. |
| `map.model.id` | string | Provider model string (`model.id`). |
| `map.model.mpid` | string | Reserved; unset in v0.1. |
| `map.support` | double | `rollup.support`. |
| `map.unsupported_fraction` | double | `rollup.unsupported_fraction`. |
| `map.contested_fraction` | double | `rollup.contested_fraction`. |
| `map.claim.count` | int | `rollup.claim_count`. |
| `map.source.count` | int | `rollup.source_count`. |
| `map.claim.unsupported.count` | int | Claims below τ_support and not contested. |
| `map.claim.contested.count` | int | Contested claims. |

## Event: `map.record`

Opt-in. Carries the full record (or the redacted form) as the event body. It inherits the content-capture posture of `gen_ai.client.inference.operation.details`: off by default. Emit the redacted form to any collector not entitled to the text (SPEC §7). Under the Content Telemetry binding, a record paired with a `minimal` or `intent` turn MUST be redacted.

## Propagation

Carry a reference, never a payload. Use W3C Baggage member `map-ref={record_id}`. Do not use `tracestate`, which is too small.

## Naming note

`map.*` is an unprefixed namespace. OTel naming guidance recommends a reverse-domain prefix for non-semconv attributes, to avoid future clashes. Moving to `io.modelaccountabilityprotocol.map.*` is a mechanical rename if the OTel or CT maintainers ask for it.
