---
editUrl: false
title: Extensions
description: Bindings to other formats, and reserved parts of the protocol.
sidebar:
  order: 0
  label: Overview
---

A binding maps MAP onto another format. It may add namespaced members but never changes the meaning of a core field.

| Extension | What it does | Status |
| --- | --- | --- |
| [Content Telemetry](/extensions/content-telemetry/) | Projects MAP lifecycle events onto Content Telemetry 1.0 (SPUR Coalition); records travel as evidence | Binding written; reference tool `mactp-ct` in the Python SDK |
| [OpenTelemetry](/extensions/opentelemetry/) | MAP attributes on OpenTelemetry spans | Written |
| Model identity (MPID) | Persistent identifiers for models | Reserved field (`mpid`) |
| Trust credentials | Short-lived, revocable credentials for agents and verifiers | Reserved field (`trust_refs`) |
