---
title: Validator
description: map-validate, the reference validator for MAP records, logs and mandates.
---

`map-validate` ships with [`map-spec`](https://github.com/modelaccountabilityprotocol/map-spec).

```bash
pip install "map-validate @ git+https://github.com/modelaccountabilityprotocol/map-spec"   # until it is on PyPI
map-validate map.jsonl                  # a MAP 0.2 log: every record, then the log rules
map-validate --incomplete map.jsonl     # a run still in progress: skip the missing-outcome check
map-validate --mandates m.json map.jsonl  # with the structured mandates, also check that child mandates narrow
map-validate record.json                # one record (0.1 or 0.2) or one mandate
map-validate --json map.jsonl           # machine-readable findings
map-validate digest record.json         # a record's digest, as links and chains use it
```

Exit status 0 means valid, 1 invalid. Each finding has a code (`MAP-CHAIN`, `MAP-DECISION`, `MAP-PROVENANCE`,
`MAP-OUTCOME-MISSING`, `MAP-ID-DUP`, …), a JSON Pointer to the field and a message.

## Conformance

`fixtures/draft/` in map-spec holds valid and invalid records, logs and mandates for every 0.2 feature, at each
conformance level; each invalid file is tagged with the finding it must raise. An SDK copies them at a pinned commit and
runs them as its conformance tests (`mactp` does: `schema/PINNED.json`). The 0.1 fixtures are in `fixtures/0.1/`.
