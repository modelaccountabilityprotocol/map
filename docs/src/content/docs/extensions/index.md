---
editUrl: false
title: Extensions
description: Extensions, bindings to other formats, and reserved parts of the protocol.
sidebar:
  order: 0
  label: Overview
---

An extension adds data the core does not define (`extensions.{name}`); a binding maps MAP onto another format (`bindings.{name}`). Neither changes the meaning of a core field, and a record stays valid with them removed. Bindings are maintained with the implementation that exports to their format.

| Extension | What it does | Status |
| --- | --- | --- |
| [Attribution](https://github.com/modelaccountabilityprotocol/map/blob/main/extensions/attribution/README.md) | Claims, stance, entailment and contribution shares, and the methods that compute them | Registered with 0.2 |
| [OpenTelemetry](/extensions/opentelemetry/) | MAP attributes on OpenTelemetry spans | Written |
| Model identity (MPID) | Persistent identifiers for models | Reserved field (`mpid`) |
| Trust credentials | Short-lived, revocable credentials for agents and verifiers | Reserved field (`trust_refs`) |
