---
title: Validator
description: map-validate, the reference validator for MAP records and event streams.
---

`map-validate` ships with [`map-spec`](https://github.com/modelaccountabilityprotocol/map-spec).

```bash
pip install -e .                         # from a map-spec checkout, until it is on PyPI
map-validate path/to/record.json         # exit 0 = valid, 1 = invalid
map-validate --json record.json          # machine-readable errors
map-validate session.jsonl               # an event stream
map-validate digest record.json          # digest for a record reference
```

Invalid fixtures in `fixtures/0.1/invalid/` are each tagged with the error they must raise; an implementation can
use them as a conformance suite.
