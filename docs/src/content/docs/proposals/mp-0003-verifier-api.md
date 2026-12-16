---
editUrl: false
title: "MP-0003: Verifier API"
description: A standard request and response for asking a Verifier to judge an action.
sidebar:
  order: 3
---

**Status:** idea

Any party should be able to run a Verifier, and any agent should be able to call one. The proposal: a small, open
request (mandate, proposed action, evidence) and response (allow, deny or escalate; reasons; the Verifier’s model
identity and version) that a gate can call over HTTP, with the verdict written into the MAP record.

Not drafted yet.
