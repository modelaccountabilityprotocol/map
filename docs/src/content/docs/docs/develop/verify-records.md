---
title: Verify records
description: Check a MAP log's hash chain, its mandates and signatures, and the rules a log must follow.
sidebar:
  order: 3
---

A reader who holds a log, the mandates it cites, the principal’s public key and the run’s receipt can check it without
trusting whoever stored it.

## MAP 0.2 logs

```bash
mactp verify-log map.jsonl              # the hash chain of every agent in the log
mactp verify-log map.jsonl --validate   # plus map-validate's checks
mactp verify-log map.jsonl --validate --receipt receipt.json   # plus: the log still matches the run's receipt
map-validate map.jsonl                  # the same checks, from the map repo
```

What is checked:

1. **Chain.** Each agent’s records form a chain: `step.seq` counts up from 1 and `step.prev` is the digest of that
   agent’s previous record (SHA-256 of its JCS form, without `attestation.signature`). An edited, removed or reordered
   record breaks the chain at the next record. The chain alone does not cover the last record, and whoever holds an
   unsigned log can recompute it; that is what the receipt is for (below).
2. **Schema** of every record.
3. **Decisions.** Each call’s decision follows from its checks: a rule block, a prohibited text check or a failed
   validation means `block`; an `ask` or a `not_covered` never means `allow`; `basis` names what the decision rests
   on.
4. **Provenance.** A call allowed on the rules has a passing authority edge for every critical argument.
5. **Links and outcomes.** Every reference names an earlier record with a matching digest; every allowed
   consequential or irreversible call has an outcome; an outcome belongs to a call that was allowed to run; `action_id`
   is unique in the run. Pass `--incomplete` for a run still in progress.

## The receipt

When a run closes (`run.close()`, or leaving `with run:`), `mactp` returns its receipt: the run id and, for each
agent, the `seq` and digest of its last record. `receipt=` on `mactp.run` hands it to the principal or a witness.
Because each record holds the digest of the one before it, that one digest commits to the whole log. `--receipt`
checks that the log still ends where the receipt says, with the same digest: a changed record, or one removed from
or added to the end, fails. `map-validate digest map.jsonl` prints a log’s receipt; `map-validate map.jsonl --receipt
receipt.json` checks one.

The receipt protects against the log’s writer only if someone other than the writer keeps it. A receipt you
recompute from the log yourself shows only that the log has not changed since then.

## Mandates and keys

```bash
mactp mandate verify TASK.signed.json --pubkey principal.pub.pem
```

Each record’s `mandate_ref` is the SHA-256 of the mandate’s JCS bytes without its signature: hash the mandate you were
given and compare. Then verify its signature with the principal’s public key.

## Run folders and older records

Records written before `mactp` 0.2.0a1 use the pre-release MAP-Action preview format (`map_version: "0.2-draft"`) or `0.1`, with one chain over the file
(`prev_hash`, `record_hash`). A run folder holds `map_records.jsonl`, `mandates.jsonl` (every mandate the records
cite) and `keys.json` (the public keys that signed them).

```bash
mactp audit path/to/run-folder
```

`audit` checks the chain, that each mandate hashes to its `mandate_ref` and verifies with a key in `keys.json`, and
that every mandate a record cites is present. `mactp verify-log` checks the chain alone. `map-validate` checks MAP 0.2
logs only.

## In the browser

The [receipt viewer](/docs/tools/receipt-viewer/) recomputes the chain and checks the mandate signature in the browser.

## What a valid log does and doesn’t prove

A valid log, checked against a receipt someone other than the writer kept, proves the records were not changed after
the receipt was issued; without a receipt it proves only that the log is internally consistent. A valid log also
proves that every call cites a mandate signed with the key you trust, and that each decision is consistent with the checks recorded beside it. It does not prove that the
recorder recorded every call the agent made, or that the tools returned what the outcomes say: a record written by the
agent’s own process (`attestation.issuer: "self"`) is that process’s statement. A Verifier run as a separate service,
keeping its own copy of the log, closes part of that gap.
