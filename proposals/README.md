# Proposals

Proposed changes to MAP that are not part of the published spec. Each proposal is numbered **MP-NNNN** and lives in its own folder. Nothing here validates against the released schemas, and any of it may change or be dropped.

| Proposal | Status | Folder |
|---|---|---|
| MP-0001 One record for content and actions | Draft (samples, November 16, 2026). Uses the gate and Verifier labels of that date (`gate.allow`, `approve` / `deny`); the December 1, 2026 vocabulary (`allow \| block \| ask \| escalate`, `authorized \| prohibited \| not_covered \| abstain`) will be applied when the proposal is written up. | [`mp-0001/`](mp-0001/) |

`mp-0001/build_samples.py` rebuilds and checks the samples (needs `cryptography`); `mp-0001/test_samples.py` runs the same checks under pytest.
