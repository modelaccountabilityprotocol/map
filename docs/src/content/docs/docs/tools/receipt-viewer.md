---
title: Receipt viewer
description: Inspect a MAP log in the browser and check its chain and signatures.
---

The receipt viewer loads a MAP log, its mandates and the principal’s public key. For each action it shows the mandate
it ran under, who signed it, the gate decision and the Verifier verdict, then recomputes the hash chain and checks the
signature in the browser. Edit a record and the check fails at that point.

Try it on [openaccountability.ai](https://openaccountability.ai/#receipt) with synthetic sample records. A standalone
version that opens your own files is planned for this site.
