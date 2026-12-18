# MAP OpenTelemetry attributes

- [`attributes.md`](attributes.md): the attributes, events and metrics, with how to use them.
- [`attributes.yaml`](attributes.yaml): the same, in the OTel semantic-conventions registry format, for `weaver registry check`.
- [`manifest.yaml`](manifest.yaml): the weaver registry manifest.

## Renamed in MAP 0.2 (December 18, 2026)

The decision on a call now has one namespace, `act_ai.authorization.*`, and each check behind it is an `act_ai.authorization.check` event with `act_ai.check.*` attributes (SPEC-0.2 §14). The old names held the gate's decision and the Verifier's verdict separately; in 0.2 a decision can rest on a rule, text, model or validation check, so the names follow the record's `authorization` object.

| Before 0.2 | 0.2 |
|---|---|
| attribute `act_ai.gate.decision` | `act_ai.authorization.decision` |
| attribute `act_ai.gate.rule` | `act_ai.authorization.rule` |
| attribute `act_ai.gate.resolution` | `act_ai.authorization.resolution` |
| attribute `act_ai.gate.resolved_by` | `act_ai.authorization.resolved_by` |
| attribute `act_ai.verifier.verdict` | `act_ai.check.result`, with `act_ai.check.kind` = `text` |
| attribute `act_ai.verifier.model` | `act_ai.check.model` |
| attribute `act_ai.verifier.provider.name` | `act_ai.check.provider.name` |
| attribute `act_ai.verifier.mpid` | `act_ai.check.mpid` |
| event `act_ai.gate.decision` | `act_ai.authorization.decision` |
| event `act_ai.gate.resolved` | `act_ai.authorization.resolved` |
| metric `act_ai.gate.decisions` | `act_ai.authorization.decisions` |
| metric `act_ai.verifier.verdicts` | `act_ai.check.results` |
| `gen_ai.evaluation.name` = `act_ai.verifier` | `act_ai.check.text` (or `act_ai.check.model`) |
| `gen_ai.evaluation.name` = `act_ai.verifier.validation` | `act_ai.check.validation` |

New in 0.2: `act_ai.authorization.basis`, `act_ai.check.kind`, `act_ai.check.rule`, `act_ai.check.reason` (opt-in), `act_ai.verifier.id`, `act_ai.handoff.target`, `act_ai.run.state`, and the `act_ai.authorization.check` event. `act_ai.mandate.granted_ref` is also set on handoff spans.

To rewrite stored traces (OTLP JSON or JSON Lines):

```sh
python tools/rename_otel_attributes.py old-traces.json new-traces.json
```
