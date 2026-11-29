---
title: Versioning
description: How MAP versions its specification and what 0.x means.
sidebar:
  order: 4
---

- The record carries `map_version`. Releases use semantic versions.
- **0.x may break.** Any 0.x release can change the record shape. Pin the version you implement.
- **1.0** waits for two independent implementations.
- URLs follow the version: `/specification/0.1/` is the latest release, `/specification/draft/` is work in progress, and
  `/specification/latest/` always points at the latest release.
- JSON Schemas are served at the URL in their `$id`, for example
  [`/schemas/0.1/record.schema.json`](/schemas/0.1/record.schema.json).
- Changes go through [proposals](/proposals/).
