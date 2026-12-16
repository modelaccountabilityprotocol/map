---
editUrl: false
title: "MP-0001: One record for content and actions"
description: Merge MAP-Core and MAP-Action into a single record per step.
sidebar:
  order: 1
---

**Status:** draft · **Created:** 2026-11-16

## Problem
v0.1 scores answers against sources but leaves agent actions out of scope. A second, separate action record would
duplicate the envelope, model identity, hashes and attestation, and split one agent run across two formats.

## Change
One record describes one step (one model output). Its required fields follow from its contents: evidence edges and
support metrics for content; `mandate_ref`, authority edges, gate decision and Verifier verdict for actions. Edges
share one shape with a `relation` of `evidence` or `authority`. The call graph is stored in the records.

## Status of the work
Five [worked samples](https://github.com/modelaccountabilityprotocol/map/tree/main/proposals/mp-0001/samples) are built and checked. The spec text, schemas and
validator are next.
