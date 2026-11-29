---
title: SDKs
description: Libraries that implement MAP.
---

| Language | Package | Repository | Status |
| --- | --- | --- | --- |
| Python | `mactp` | [python-sdk](https://github.com/modelaccountabilityprotocol/python-sdk) | 0.1.0 pre-release, not on PyPI |
| TypeScript | | | Planned |

## Python: `mactp`

| Package | Role |
| --- | --- |
| `mactp.shared` | The protocol: mandates, records, signing. No model calls, no network |
| `mactp.server` | The checking side: gate, Verifier, `Engine` |
| `mactp.client` | The checked side: the Accountable role’s mandate compiler |
| `mactp.principal` | Stand-ins for the principal in tests and experiments |
| `mactp.integrations` | One adapter per framework |
| `mactp.llm` | Provider clients for the Verifier and the compiler |

The package boundary is the trust boundary: `server` imports neither `client` nor `principal`. The protocol is MAP;
`mactp` is the package and import name, because `map` collides with a Python builtin.
