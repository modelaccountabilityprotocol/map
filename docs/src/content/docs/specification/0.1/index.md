---
editUrl: false
title: Specification 0.1
slug: specification/0.1
description: MAP v0.1, the latest release.
sidebar:
  order: 0
  label: Overview
---

MAP v0.1 defines the **record** that scores a model output against the content in its context, and the **events**
that report what happened to that content. It is a draft release: 0.x versions may break.

| Document | |
| --- | --- |
| [Records and events](/specification/0.1/record/) | The normative text |
| [Changelog](/specification/0.1/changelog/) | What changed |
| [`record.schema.json`](/schemas/0.1/record.schema.json) | JSON Schema for a record |
| [`event.schema.json`](/schemas/0.1/event.schema.json) | JSON Schema for an event |
| [`claim-ref.schema.json`](/schemas/0.1/claim-ref.schema.json) | Inline claim annotation |

Out of scope in 0.1: agent actions (see the [draft](/specification/draft/)), model identity (MPID) and trust
credentials. Fields for the last two are reserved.

The key words MUST, MUST NOT, SHOULD, SHOULD NOT and MAY are to be read as described in RFC 2119 and RFC 8174 when,
and only when, they appear in all capitals.
