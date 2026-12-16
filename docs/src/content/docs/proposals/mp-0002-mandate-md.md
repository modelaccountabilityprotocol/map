---
editUrl: false
title: "MP-0002: MANDATE.md v0.1"
description: A file format for an agent's permission, readable by people, a gate and a Verifier.
sidebar:
  order: 2
---

**Status:** draft

Free text (objective, permitted, prohibited, requires approval, acceptance test) is the Verifier’s rubric. YAML front
matter (tiers, critical arguments, grants, forbid, ask) is what a gate enforces. An optional `cedar` section carries a
Cedar policy set for Cedar-based authorization systems. Standing mandates layer and only narrow.

Current description: [Write a mandate](/docs/develop/write-a-mandate/). Reference parser: `mactp.shared.mandate`.
