# MAP method registry

**Status:** draft, with MAP 0.2 (December 8, 2026).

A record's `evidence_weights` (SPEC-0.2-draft §4.4) names the method that computed each entry. This registry says, for each method, how the weights are computed. The record carries only the method's name and any parameters that differ from the defaults.

| Method | Defined in | Weighs | Needs | Reference implementation |
|---|---|---|---|---|
| `citation-count/v1` | Core, SPEC-0.2-draft §4.5 | sources | citations | `map_validate.v02.citation_count_v1` |
| `proportional-entailment/v0` | [Attribution extension](../extensions/attribution/README.md) | sources (from claim-level contributions) | `extensions.attribution` | `map_validate.alloc` (0.1 shapes; port pending) |
| `segment-entailment/v0` | [Attribution extension](../extensions/attribution/README.md) | sources (from segment-level contributions) | `extensions.attribution` | `map_validate.alloc` (0.1 shapes; port pending) |

`citation/v0` (0.1) is withdrawn: citations are core data in 0.2, and `citation-count/v1` weighs them.

## What an entry must declare

- the name, `{name}/v{n}`; a change in what the weights mean is a new `v{n}`;
- what it reads (core fields, or an extension);
- the computation, precisely enough to reimplement;
- its parameters and their defaults;
- what the weights are normalized over, and that they sum to at most 1 within an entry;
- the shape of `sources[].detail` and of `metrics`;
- rounding, and the tolerance validators use;
- a reference implementation, if any.

## Methods that are not registered

A producer may use an unregistered method by naming it with an absolute URI that resolves to a document declaring the items above, and putting the hash of that document in `definition_digest`. The record is valid; a validator checks the weights against the rules every method follows (SPEC-0.2-draft §4.4) but cannot recompute them.

## Adding a method

Open a proposal (`proposals/MP-NNNN/`) with the declaration and, ideally, a reference implementation and fixtures. Methods defined by an extension are registered with that extension.
