---
title: Versioning
description: How MAP versions its specification and what 0.x means.
sidebar:
  order: 5
---

- The record carries `map_version`. Releases use semantic versions.
- **0.x may break.** Any 0.x release can change the record shape. Pin the version you implement.
- **1.0** waits for two independent implementations.
- URLs follow the version: `/specification/0.2/` is the latest release; `/specification/0.1/` leads to the previous one,
  kept at the `validator-v0.1.0` tag; and
  `/specification/latest/` always points at the latest release. Work on the next version will appear at
  `/specification/draft/`.
- JSON Schemas are served at the URL in their `$id`, for example
  [`/schemas/0.2/record.schema.json`](/schemas/0.2/record.schema.json).
- Changes go through [proposals](/proposals/).
