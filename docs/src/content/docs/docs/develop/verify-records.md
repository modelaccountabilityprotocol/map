---
title: Verify records
description: Check a MAP log's hash chain, signatures and schema.
sidebar:
  order: 3
---

A reader who holds a log, the mandates it cites and the principal’s public key can check three things without
trusting whoever stored them:

1. **Schema.** `map-validate record.json` or `map-validate log.jsonl` (exit 0 = valid).
2. **Chain.** Recompute each record’s digest (`map-validate digest record.json`) and compare it with the next
   record’s previous-hash field. A gap or an edit breaks the chain.
3. **Authority.** Each action record’s `mandate_ref` resolves to a mandate whose hash matches and whose signature
   verifies with the principal’s key.

The [receipt viewer](/docs/tools/receipt-viewer/) does 2 and 3 in the browser.
