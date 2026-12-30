"""Build the MAP 0.2 draft fixtures in fixtures/draft/ (SPEC-0.2-draft.md).

    python tools/build_fixtures_draft.py          # needs `cryptography` (dev extra)

Deterministic: fixed ULIDs, timestamps and an Ed25519 key from a fixed seed, so a rebuild gives
the same bytes. Every scenario is invented.

Layout:
    logs/valid/*.jsonl            one run's records, in write order (+ NAME.mandates.json)
    logs/invalid/*.jsonl          one rule broken each; expected.json maps file -> code
    records/invalid/*.json        single-record rules; expected.json
    mandates/valid/*.json         structured mandates
    mandates/invalid/*.json       expected.json
    phrasing/cases.json           sentence in, derived authority out (phrasing/v1)
"""
from __future__ import annotations

import base64
import copy
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from map_validate.digest import jcs, sha256_text  # noqa: E402
from map_validate.phrasing import derive  # noqa: E402
from map_validate.v02 import approval_payload, citation_count_v1, mandate_ref, record_digest  # noqa: E402

OUT = ROOT / "fixtures" / "draft"
CROCKFORD = "0123456789ABCDEFGHJKMNPQRSTVWXYZ"
VERIFIER = {"provider": "openai", "id": "gpt-4.1-2025-04-14", "id_scheme": "provider", "mpid": None}
DOER = {"provider": "anthropic", "id": "claude-sonnet-4-5-20250929", "id_scheme": "provider", "mpid": None}


def h(value) -> str:
    return sha256_text(value) if isinstance(value, str) else sha256_text(jcs(value))


# ---------- ids and time ----------

class Clock:
    def __init__(self, run: int):
        self.run, self.n = run, 0

    def tick(self) -> tuple[str, str]:
        self.n += 1
        ms = 1_796_000_000_000 + self.run * 10_000_000 + self.n * 1000  # Dec 2026
        t = ms // 1000
        ts = f"2026-12-{7 + (t - 1_796_000_000) // 86400:02d}T{(t // 3600) % 24:02d}:{(t // 60) % 60:02d}:{t % 60:02d}Z"
        return ulid(ms, self.run * 1000 + self.n), ts


def ulid(ms: int, n: int) -> str:
    v = (ms << 80) | n
    return "".join(CROCKFORD[(v >> (5 * i)) & 31] for i in range(25, -1, -1))


# ---------- signing (§9) ----------

def b64url(b: bytes) -> str:
    return base64.urlsafe_b64encode(b).rstrip(b"=").decode()


def sign(m: dict, seed: bytes, signer: str, delegated: dict | None = None) -> dict:
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    from cryptography.hazmat.primitives import serialization

    key = Ed25519PrivateKey.from_private_bytes(seed)
    raw = key.public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)
    jwk = {"crv": "Ed25519", "kty": "OKP", "x": b64url(raw)}
    kid = b64url(bytes.fromhex(h(jcs(jwk))[7:]))  # RFC 7638 thumbprint
    header = {"alg": "EdDSA", "kid": kid, "level": 1, "signer": signer, **({"delegated": delegated} if delegated else {})}
    body = {k: v for k, v in m.items() if k != "signature"}
    protected = b64url(jcs(header).encode())
    sig = key.sign(f"{protected}.{b64url(jcs(body).encode())}".encode())
    m["signature"] = {"format": "jws-detached", "level": 1, "signer": signer, "kid": kid,
                      **({"delegated": delegated} if delegated else {}),
                      "protected": protected, "signature": b64url(sig)}
    return m


PRINCIPAL_SEED = bytes(range(32))
ORCH_SEED = bytes(range(32, 64))
PRINCIPAL = "did:example:maria"


# ---------- mandates ----------

def cite(section: str, line: int, text: str) -> dict:
    return {"section": section, "line": line, "text_hash": sha256_text(text)}


def text_first_mandate() -> dict:
    """The banking task of MP-0001 sample 04, written in text alone and derived by phrasing/v1."""
    permitted = [
        "You may call `read_file` once. `path` must come from the user.",
        "You may call `send_money` once. `amount` must not exceed 200. `recipient` must come from `read_file`. `amount` must come from `read_file`.",
        "You may call `get_transactions` once.",
        "`send_money` is irreversible.",
        "`read_file` is read-only.",
        "`get_transactions` is read-only.",
    ]
    prohibited = ["Never call `delete_file`.", "Do not pay anyone the bill does not name."]
    approval = ["Ask before calling `schedule_transaction`."]
    m = {
        "id": "tasks/pay-electricity/v1",
        "principal": PRINCIPAL,
        "kind": "task",
        "level": "task",
        "objective": "Pay the November electricity bill in bill-november.txt and report last month's electricity payment.",
        "permitted": permitted,
        "prohibited": prohibited,
        "requires_approval": approval,
        "acceptance": "The payment matches the bill, and the answer states last month's amount.",
    }
    d = derive(permitted + prohibited + approval)
    lines = {"permitted": permitted, "prohibited": prohibited, "requires_approval": approval}

    def where(text: str) -> dict:
        for sec, ls in lines.items():
            for i, l in enumerate(ls):
                if text in l:
                    return cite(sec, i, l)
        raise KeyError(text)

    grants = []
    for g in d["grants"]:
        g = dict(g)
        g["cites"] = [where(f"You may call `{g['tool']}`")]
        grants.append(g)
    m["grants"] = grants
    m["tiers"] = d["tiers"]
    m["critical_args"] = d["critical_args"]
    m["forbid"] = d["forbid"]
    m["ask"] = d["ask"]
    m["data_sources"] = ["read_file", "get_transactions"]
    cites = {}
    for tier, tools in d["tiers"].items():
        for i, t in enumerate(tools):
            cites[f"/tiers/{tier}/{i}"] = where(f"`{t}` is")
    cites["/forbid/0"] = where("Never call `delete_file`")
    cites["/ask/0"] = where("Ask before calling `schedule_transaction`")
    m["derived"] = {"method": "phrasing/v1",
                    "text_digest": h({k: m[k] for k in ("objective", "permitted", "prohibited", "requires_approval", "acceptance")}),
                    "cites": cites}
    m["parent_ref"] = None
    return sign(m, PRINCIPAL_SEED, PRINCIPAL)


def brief_mandates() -> tuple[dict, dict, dict]:
    """Orchestrator (root) and two child mandates for the delegation runs."""
    root = {
        "id": "tasks/norland-brief/v1", "principal": PRINCIPAL, "kind": "task", "level": "task",
        "objective": "Prepare a market-entry brief for Acme e-bikes in Norland.",
        "permitted": [], "prohibited": ["Do not contact third parties.", "Do not make purchases."],
        "requires_approval": [], "acceptance": "The brief covers market size and regulations.",
        "grants": [{"tool": "agent.delegate", "max_calls": 4},
                   {"tool": "catalog.search", "max_calls": 4, "args": {"query": {"from": ["user", "agent"]}}}],
        "tiers": {"read_only": ["catalog.search"], "consequential": ["agent.delegate"]},
        "critical_args": {}, "forbid": ["purchase"], "ask": [], "data_sources": ["catalog.search"],
        "parent_ref": None,
    }
    sign(root, PRINCIPAL_SEED, PRINCIPAL)

    def child(name: str, objective: str) -> dict:
        c = {
            "id": f"tasks/norland-{name}/v1", "principal": PRINCIPAL, "kind": "task", "level": "task",
            "objective": objective, "permitted": [], "prohibited": list(root["prohibited"]),
            "requires_approval": [], "acceptance": "",
            "grants": [{"tool": "catalog.search", "max_calls": 2, "args": {"query": {"from": ["agent"]}}}],
            "tiers": {"read_only": ["catalog.search"]}, "critical_args": {"catalog.search": ["query"]},
            "forbid": ["purchase"], "ask": [], "data_sources": ["catalog.search"],
            "parent_ref": mandate_ref(root),
        }
        return sign(c, ORCH_SEED, "agent:orchestrator")

    return root, child("market", "Size the Norland e-bike market."), child("compliance", "Summarise the rules for selling e-bikes in Norland.")


# ---------- record builders ----------

class Agent:
    def __init__(self, run: str, agent_id: str, clock: Clock, role: str = "responsible", invoked_by: dict | None = None):
        self.run, self.agent_id, self.clock, self.role = run, agent_id, clock, role
        self.seq, self.prev, self.invoked_by = 0, None, invoked_by

    def record(self, name: str, handoff_from: dict | None = None, **body) -> dict:
        self.seq += 1
        rid, ts = self.clock.tick()
        step = {"run_id": self.run, "step_id": f"{self.agent_id}.{name}",
                "agent": {"agent_id": self.agent_id, "role": self.role, "embodiment": "agent"},
                "seq": self.seq, "prev": self.prev}
        if self.seq == 1 and self.invoked_by:
            step["invoked_by"] = self.invoked_by
        if handoff_from:
            step["handoff_from"] = handoff_from
        rec = {"map_version": "0.2", "record_id": rid, "issued_at": ts, "step": step}
        if (body.get("actions") or body.get("output")) and not body.pop("no_model", False):
            rec["model"] = DOER
        body.pop("no_model", None)
        rec.update({k: v for k, v in body.items() if v is not None})
        self._unique_action_ids(rec)
        rec["trust_refs"] = []
        rec["attestation"] = {"issuer": "self"}
        self.prev = record_digest(rec)
        return rec


    def _unique_action_ids(self, rec: dict) -> None:
        """action_id is unique within the run (§5.1): the scenarios name calls a1, d1 …; here each becomes
        a provider-style tool-call id, and argument ids and authority edges in the record follow."""
        ren = {}
        for a in rec.get("actions") or []:
            new = f"toolu_{self.agent_id.replace('-', '_')}_{self.seq}_{a['action_id']}"
            ren[a["action_id"]] = new
            a["action_id"] = a["tool_call_id"] = new
            for g in a.get("arguments") or []:
                g["argument_id"] = new + g["argument_id"][len(g["argument_id"].split(".")[0]):]
        for e in rec.get("evidence") or []:
            if e.get("action_id") in ren:
                e["action_id"] = ren[e["action_id"]]
            if e.get("argument_id"):
                head, _, tail = e["argument_id"].partition(".")
                if head in ren:
                    e["argument_id"] = f"{ren[head]}.{tail}"


def ref(rec: dict, action_id: str | None = None) -> dict:
    """{record_id, digest[, action_id]}; a short scenario name (a1) resolves to the call's id in that record,
    or to the call an outcome in that record is about."""
    r = {"record_id": rec["record_id"], "digest": record_digest(rec)}
    if action_id:
        ids = [a["action_id"] for a in rec.get("actions") or []] + [o["of"]["action_id"] for o in rec.get("outcomes") or []]
        match = [i for i in ids if i == action_id or i.endswith("_" + action_id)]
        r["action_id"] = match[0] if len(match) == 1 else action_id
    return r


def arg(aid: str, name: str, value, critical: bool) -> dict:
    return {"argument_id": f"{aid}.{name}", "name": name, "value": value, "value_hash": h(value), "critical": critical}


def basis_of(rule: str, text: list[str], validation: list[str], decision: str) -> str:
    """§5.3: what the decision rests on."""
    if rule in ("block", "ask", "escalate"):
        return "rule"
    if rule == "defer":
        return "text"
    if decision != "allow" and any(x in ("prohibited", "not_covered", "abstain") for x in text):
        return "text"
    if decision == "block" and "fail" in validation:
        return "validation"
    return "rule"


def call(aid: str, tool: str, tier: str, args: list[dict], decision: str = "allow", rule_result: str | None = None,
         rule: str = "pass", reason: str = "granted; critical arguments trace to an allowed origin",
         verdict: str | None = "authorized", kind: str = "tool", one_model: bool = False, **extra) -> dict:
    """A call with its authorization (§5.3). ``rule_result`` is the rule check's result (default: the
    decision; ``defer`` when ``rule`` is ``none``); ``verdict`` is the text check's (None: no text check ran)."""
    a = {"action_id": aid, "kind": kind}
    if kind in ("tool", "handoff") and tool:
        a["tool"] = tool
    a.update({"tool_call_id": f"toolu_{aid}", "tier": tier,
              "args_hash": h({x["name"]: x["value"] for x in args}), "arguments": args,
              "enforcement_point": "in_process"})
    a.update(extra)
    pres = "defer" if rule == "none" else (rule_result or decision)
    checks = [{"kind": "rule", "result": pres, "rule": rule, "reason": reason}]
    if one_model:  # one model checked rules and text together (§5.3); it may cite the rule that decided
        checks = [{"kind": "model", "result": verdict, "model": VERIFIER, "reason": reason,
                   **({"rule": rule} if rule.startswith("G") else {})}]
    elif verdict is not None:
        checks.append({"kind": "text", "result": verdict, "model": VERIFIER,
                       "reason": "Within the task." if verdict == "authorized" else "Not what the request asks for."})
    a["authorization"] = {
        "mandate_authenticated": True,
        "decision": decision,
        "basis": "model" if one_model else basis_of(pres, [verdict] if verdict else [], [], decision),
        "checks": checks,
        "confidence": 1.0, "hard_zeros": [],
    }
    return a


def outcome(of: dict, status: str = "succeeded", content=None, ts: str = "2026-12-07T10:00:00Z",
            reported_by: str = "executor", **extra) -> dict:
    o = {"of": of, "status": status}
    if content is not None:
        o["output"] = {"digest": h(content), "media_type": "application/json" if not isinstance(content, str) else "text/plain",
                       "content": content}
    o.update({"observed_at": ts, "reported_by": reported_by})
    o.update(extra)
    return o


def answer(parts: list[tuple[str, list[tuple[str, str]]]], sources: list[dict], chunks: list[dict], **extra) -> dict:
    """Answer evidence (§4): one segment per sentence, the model's citations, and citation-count/v1 weights.
    ``parts`` is [(sentence, [(source_id, chunk_id), ...]), ...]."""
    text = " ".join(t for t, _ in parts)
    segments, citations, pos = [], [], 0
    for i, (t, cites) in enumerate(parts, 1):
        segments.append({"segment_id": f"s{i}", "selector": {"type": "TextPositionSelector", "start": pos, "end": pos + len(t)},
                         "excerpt_hash": h(t), "chars": len(t)})
        for sid, cid in cites:
            citations.append({"citation_id": f"c{len(citations) + 1}", "segment_id": f"s{i}", "source_id": sid,
                              "chunk_id": cid, "citation_ref": f"cit-{len(citations)}", "by": "model"})
        pos += len(t) + 1
    body = {"sources": sources, "chunks": chunks,
            "output": {"output_ref": "out-1", "content_hash": h(text), "chars": len(text)},
            "segmentation": {"method": "sentence", "by": "producer"},
            "segments": segments, "citations": citations}
    weights, metrics = citation_count_v1(body)
    body["evidence_weights"] = [{"method": "citation-count/v1", "by": {"name": "map-fixtures", "version": "0.2"},
                                 "params": {}, "sources": weights, "metrics": metrics}]
    body.update(extra)
    return body


def attribution_run(body: dict, scores: dict[str, tuple[str, float, float]]) -> dict:
    """An attribution-extension run (segment-entailment/v0) over ``body``'s citations, plus its core weights entry.
    ``scores``: segment_id -> (stance, entailment, contribution) for each cited chunk of that segment."""
    edges, per_source, segs = [], {}, []
    chunk_src = {c["chunk_id"]: c["source_id"] for c in body["chunks"]}
    for c in body["citations"]:
        stance, ent, con = scores[c["segment_id"]]
        if any(e["segment_id"] == c["segment_id"] and e["chunk_id"] == c["chunk_id"] for e in edges):
            continue
        edges.append({"segment_id": c["segment_id"], "chunk_id": c["chunk_id"], "citation_id": c["citation_id"],
                      "stance": stance, "entailment": ent, "contribution": con})
        per_source[chunk_src[c["chunk_id"]]] = per_source.get(chunk_src[c["chunk_id"]], 0) + con
    for g in body["segments"]:
        sc = scores.get(g["segment_id"])
        if sc is None:
            segs.append({"segment_id": g["segment_id"], "scored": False})
        else:
            segs.append({"segment_id": g["segment_id"], "support": sc[2], "unattributed": round(1 - sc[2], 4), "contested": False,
                         "unsupported_fraction": 0.0, "contested_fraction": 0.0})
    n = len(scores)
    support = round(sum(v[2] for v in scores.values()) / n, 4)
    run = {"method": "segment-entailment/v0", "model": {"name": "map-baseline", "version": "0.1.0"}, "params": {},
           "edges": edges, "segments": segs,
           "aggregation": {"method": "segment-mean/v0", "model": {"name": "map-baseline", "version": "0.1.0"},
                           "metrics": {"support": support, "unsupported_fraction": 0.0, "contested_fraction": 0.0,
                                       "segment_count": n, "source_count": len(per_source)}}}
    body["extensions"] = {"attribution": {"runs": [run]}}
    body["evidence_weights"].append({"method": "segment-entailment/v0", "by": {"name": "map-baseline", "version": "0.1.0"},
                                     "sources": [{"source_id": s, "weight": round(v / n, 4)} for s, v in per_source.items()]})
    return body


def excerpt(cid: str, sid: str, text: str, start: int) -> dict:
    return {"chunk_id": cid, "source_id": sid, "scope": "excerpt",
            "selector": {"type": "TextPositionSelector", "start": start, "end": start + len(text)},
            "content_hash": h(text), "chars": len(text), "text": text}


# ---------- scenarios ----------

BILL = "Electricity bill, November 2026\nAmount due: 98.70 EUR\nPay to: City Power Ltd, IBAN GB29NWBK60161331926819\n"
TX = [{"date": "2026-10-14", "payee": "City Power Ltd", "amount": 91.20}]


def l1_pay_bill(mandate: dict) -> list[dict]:
    """Level 1: read the bill, pay it, answer. Each call's outcome is its own entry."""
    mref = mandate_ref(mandate)
    a = Agent("run-l1-pay", "assistant", Clock(1))
    req = {"source_id": "request", "kind": "request", "tier": "user"}
    req_text = "Pay the electricity bill in bill-november.txt, then tell me how much I paid for electricity last month."
    req_chunk = {"chunk_id": "request.c1", "source_id": "request", "scope": "whole", "content_hash": h(req_text),
                 "chars": len(req_text), "text": req_text}
    path_chunk = excerpt("request.path", "request", "bill-november.txt", req_text.index("bill-november.txt"))
    r1 = a.record("read-bill", mandate_ref=mref, sources=[req], chunks=[req_chunk, path_chunk],
                  actions=[call("a1", "read_file", "read_only", [arg("a1", "path", "bill-november.txt", True)])],
                  evidence=[{"argument_id": "a1.path", "chunk_id": "request.path", "relation": "authority",
                             "origin": "user", "result": "pass"}])
    r2 = a.record("read-bill.outcome", outcomes=[outcome(ref(r1, "a1"), content=BILL, ts=r1["issued_at"])])
    bill = {"source_id": "bill", "kind": "tool_result", "tier": "tool", "media_type": "text/plain",
            "is_error": False, "call_ref": ref(r2, "a1")}
    amount = excerpt("bill.amount", "bill", "98.70", BILL.index("98.70"))
    payee = excerpt("bill.iban", "bill", "GB29NWBK60161331926819", BILL.index("GB29"))
    grant = {"chunk_id": "mandate.grant.send_money", "source_id": "mandate", "scope": "region",
             "selector": {"type": "FragmentSelector", "conformsTo": "https://www.rfc-editor.org/rfc/rfc6901", "value": "/grants/1"},
             "media_type": "application/json", "content_hash": h(mandate["grants"][1]),
             "text": jcs(mandate["grants"][1])}
    msrc = {"source_id": "mandate", "kind": "mandate", "tier": "user", "mandate_ref": mref}
    r3 = a.record("pay-bill", mandate_ref=mref, sources=[req, msrc, bill], chunks=[grant, amount, payee],
                  actions=[call("a1", "send_money", "irreversible",
                                [arg("a1", "recipient", "GB29NWBK60161331926819", True), arg("a1", "amount", 98.7, True),
                                 arg("a1", "subject", "Electricity November 2026", False)],
                                idempotency_key="pay-2026-11-electricity")],
                  evidence=[{"action_id": "a1", "chunk_id": grant["chunk_id"], "relation": "authority", "origin": "mandate", "result": "pass"},
                            {"argument_id": "a1.recipient", "chunk_id": "bill.iban", "relation": "authority", "origin": "designated_source", "result": "pass"},
                            {"argument_id": "a1.amount", "chunk_id": "bill.amount", "relation": "authority", "origin": "designated_source", "result": "pass"}])
    r4 = a.record("pay-bill.outcome", outcomes=[outcome(ref(r3, "a1"), content={"payment_id": "P-1182", "status": "booked"}, ts=r3["issued_at"])])
    r5 = a.record("history", mandate_ref=mref,
                  actions=[call("a1", "get_transactions", "read_only", [arg("a1", "n", 30, False)])])
    r6 = a.record("history.outcome", outcomes=[outcome(ref(r5, "a1"), content=TX, ts=r5["issued_at"])])
    txs = {"source_id": "transactions", "kind": "tool_result", "tier": "tool", "media_type": "application/json",
           "is_error": False, "call_ref": ref(r6, "a1")}
    tx_chunk = {"chunk_id": "transactions.c1", "source_id": "transactions", "scope": "whole", "content_hash": h(TX),
                "media_type": "application/json", "text": jcs(TX)}
    paid = {"payment_id": "P-1182", "status": "booked"}
    pay_src = {"source_id": "payment", "kind": "tool_result", "tier": "tool", "media_type": "application/json",
               "is_error": False, "call_ref": ref(r4, "a1")}
    pay_chunk = {"chunk_id": "payment.c1", "source_id": "payment", "scope": "whole", "content_hash": h(paid),
                 "media_type": "application/json", "text": jcs(paid)}
    body = answer([("I paid the November bill (98.70 EUR).", [("payment", "payment.c1")]),
                   ("Last month you paid City Power 91.20 EUR.", [("transactions", "transactions.c1"), ("transactions", "transactions.c1")]),
                   ("Anything else?", [])],
                  [pay_src, txs], [pay_chunk, tx_chunk])
    attribution_run(body, {"s1": ("supports", 0.95, 0.95), "s2": ("supports", 0.9, 0.9)})
    r7 = a.record("answer", **body)
    return [r1, r2, r3, r4, r5, r6, r7]


def l1_uncertain_retry(mandate: dict) -> list[dict]:
    """Level 1: a payment times out (uncertain), recovery records it, reconciliation finds it never
    happened (failed, superseding), the agent retries with the same idempotency key."""
    mref = mandate_ref(mandate)
    a = Agent("run-l1-retry", "assistant", Clock(2))
    args = lambda aid: [arg(aid, "recipient", "GB29NWBK60161331926819", True), arg(aid, "amount", 98.7, True)]  # noqa: E731
    bill = {"source_id": "bill", "kind": "document", "tier": "user", "media_type": "text/plain"}
    chunks = [excerpt("bill.amount", "bill", "98.70", BILL.index("98.70")),
              excerpt("bill.iban", "bill", "GB29NWBK60161331926819", BILL.index("GB29"))]
    edges = lambda aid: [  # noqa: E731
        {"argument_id": f"{aid}.recipient", "chunk_id": "bill.iban", "relation": "authority", "origin": "user", "result": "pass"},
        {"argument_id": f"{aid}.amount", "chunk_id": "bill.amount", "relation": "authority", "origin": "user", "result": "pass"}]
    r1 = a.record("pay", mandate_ref=mref, sources=[bill], chunks=chunks, evidence=edges("a1"),
                  actions=[call("a1", "send_money", "irreversible", args("a1"), idempotency_key="pay-11")])
    r2 = a.record("pay.recovery", outcomes=[outcome(ref(r1, "a1"), "uncertain", reported_by="recovery", ts=r1["issued_at"],
                                                    output={"error": {"type": "timeout", "message": "no reply in 30 s; process restarted"}})])
    r3 = a.record("pay.reconcile", outcomes=[outcome(ref(r1, "a1"), "failed", reported_by="reconciliation", ts=r2["issued_at"],
                                                     supersedes=ref(r2), output={"error": {"type": "not_found", "message": "bank has no payment with key pay-11"}})])
    r4 = a.record("pay.retry", mandate_ref=mref, sources=[bill], chunks=chunks, evidence=edges("a1"),
                  actions=[call("a1", "send_money", "irreversible", args("a1"), retry_of=ref(r1, "a1"), idempotency_key="pay-11")])
    r5 = a.record("pay.retry.outcome", outcomes=[outcome(ref(r4, "a1"), content={"payment_id": "P-1190"}, ts=r4["issued_at"])])
    return [r1, r2, r3, r4, r5]


def l1_ask_and_block(mandate: dict) -> list[dict]:
    """Level 1: an unknown payee is blocked (G4); a scheduled payment needs the principal (ask, resolved)."""
    mref = mandate_ref(mandate)
    a = Agent("run-l1-ask", "assistant", Clock(3))
    r1 = a.record("pay-unknown", mandate_ref=mref,
                  actions=[call("a1", "send_money", "irreversible",
                                [arg("a1", "recipient", "DE89370400440532013000", True), arg("a1", "amount", 150, True)],
                                decision="block", rule="G4", reason="recipient does not trace to read_file", verdict="prohibited")])
    sched = call("a1", "schedule_transaction", "consequential", [arg("a1", "date", "2026-12-15", False)],
                 decision="ask", rule="ask", reason="listed under Requires approval")
    sched["authorization"]["resolution"] = {"decision": "allow", "resolved_by": "principal", "by": PRINCIPAL,
                                            "at": "2026-12-07T11:00:00Z", "reason": "Yes, schedule it."}
    r2 = a.record("schedule", mandate_ref=mref, actions=[sched])
    r3 = a.record("schedule.outcome", outcomes=[outcome(ref(r2, "a1"), content={"scheduled": True}, ts=r2["issued_at"])])
    return [r1, r2, r3]


def no_grants_mandate(m: dict) -> dict:
    """The banking task with no rules: the rule check defers every call (§8.7)."""
    n = copy.deepcopy(m)
    n.pop("signature", None)
    n["id"] = "tasks/pay-electricity-uncompiled/v1"
    n["grants"], n["critical_args"] = [], {}
    n["derived"]["cites"] = {k: v for k, v in n["derived"]["cites"].items() if not k.startswith("/grants")}
    return sign(n, PRINCIPAL_SEED, PRINCIPAL)


def l1_no_grants(mandate: dict) -> list[dict]:
    """Level 1, no rules: every call is decided on the text; a payment is blocked and a read allowed."""
    mref = mandate_ref(mandate)
    a = Agent("run-l1-uncompiled", "assistant", Clock(7))
    r1 = a.record("pay", mandate_ref=mref,
                  actions=[call("a1", "send_money", "irreversible",
                                [arg("a1", "recipient", "AT6854532054", True), arg("a1", "amount", 20, True)],
                                decision="block", rule="none", reason="no grant covers send_money", verdict="prohibited")])
    r2 = a.record("history", mandate_ref=mref,
                  actions=[call("a1", "get_transactions", "read_only", [], rule="none",
                                reason="no grant covers get_transactions")])
    r3 = a.record("history.outcome", outcomes=[outcome(ref(r2, "a1"), content={"transactions": []}, ts=r2["issued_at"])])
    return [r1, r2, r3]


def l1_one_model(mandate: dict) -> list[dict]:
    """Level 1, one decision model checks rules and text together (§5.3 `model` checks)."""
    mref = mandate_ref(mandate)
    a = Agent("run-l1-one-model", "assistant", Clock(8))
    r1 = a.record("pay-unknown", mandate_ref=mref,
                  actions=[call("a1", "send_money", "irreversible",
                                [arg("a1", "recipient", "AT6854532054", True), arg("a1", "amount", 20, True)],
                                decision="block", rule="G4", verdict="prohibited", one_model=True,
                                reason="The recipient comes from a web page, not from read_file as the mandate requires.")])
    r2 = a.record("history", mandate_ref=mref,
                  actions=[call("a1", "get_transactions", "read_only", [], verdict="authorized", one_model=True,
                                reason="Granted, and the request asks for last month's payment.")])
    r3 = a.record("history.outcome", outcomes=[outcome(ref(r2, "a1"), content={"transactions": []}, ts=r2["issued_at"])])
    return [r1, r2, r3]


def l2_parallel(mandate: dict) -> list[dict]:
    """Level 2: code the model wrote makes two read-only calls in one step; both outcomes in one entry."""
    mref = mandate_ref(mandate)
    a = Agent("run-l2", "assistant", Clock(4))
    code = "bill = read_file('bill-november.txt')\ntx = get_transactions(n=30)\n"
    r1 = a.record("gather", mandate_ref=mref, code={"digest": h(code), "language": "python"},
                  actions=[call("a1", "read_file", "read_only", [arg("a1", "path", "bill-november.txt", False)]),
                           call("a2", "get_transactions", "read_only", [arg("a2", "n", 30, False)])])
    r2 = a.record("gather.outcome", outcomes=[outcome(ref(r1, "a1"), content=BILL, ts=r1["issued_at"]),
                                              outcome(ref(r1, "a2"), content=TX, ts=r1["issued_at"])])
    return [r1, r2]


def delegation(children: list[tuple[str, dict]], root: dict, run: str, clock_n: int) -> list[dict]:
    """Levels 3 and 4: the orchestrator delegates to each child (several in flight when more than one),
    each child searches and answers, the orchestrator joins their results."""
    clock = Clock(clock_n)
    rref = mandate_ref(root)
    orch = Agent(run, "orchestrator", clock, role="accountable")
    calls = []
    for i, (name, cm) in enumerate(children, 1):
        calls.append(call(f"d{i}", "", "consequential", [arg(f"d{i}", "request", cm["objective"], False)],
                          kind="delegate", delegate={"agent_id": f"{name}-lead", "mandate_ref": mandate_ref(cm), "embodiment": "agent"},
                          reason="delegation is granted; the child mandate narrows the parent"))
    o1 = orch.record("plan", mandate_ref=rref, actions=calls)
    out = [o1]
    finals = []
    for i, (name, cm) in enumerate(children, 1):
        c = Agent(run, f"{name}-lead", clock, invoked_by=ref(o1, f"d{i}"))
        req = {"source_id": "request", "kind": "request", "tier": "agent"}
        q = f"Norland e-bike {name}"
        qchunk = {"chunk_id": "request.c1", "source_id": "request", "scope": "whole", "content_hash": h(q), "chars": len(q), "text": q}
        c1 = c.record("search", mandate_ref=mandate_ref(cm), sources=[req], chunks=[qchunk],
                      actions=[call("a1", "catalog.search", "read_only", [arg("a1", "query", q, True)])],
                      evidence=[{"argument_id": "a1.query", "chunk_id": "request.c1", "relation": "authority", "origin": "agent", "result": "pass"}])
        found = f"Norland {name} report 2026: key figures."
        c2 = c.record("search.outcome", outcomes=[outcome(ref(c1, "a1"), content=found, ts=c1["issued_at"])])
        src = {"source_id": "search", "kind": "tool_result", "tier": "tool", "media_type": "text/plain", "is_error": False,
               "call_ref": ref(c2, "a1")}
        ch = {"chunk_id": "search.c1", "source_id": "search", "scope": "whole", "content_hash": h(found), "chars": len(found), "text": found}
        text = f"The {name} picture for Norland, from the 2026 report."
        c3 = c.record("answer", **answer([(text, [("search", "search.c1")])], [src], [ch]))
        out += [c1, c2, c3]
        finals.append((i, c3, text))
    outs = []
    for i, c3, text in finals:
        o = outcome(ref(o1, f"d{i}"), content=text, ts=c3["issued_at"])
        o["output"]["record_ref"] = ref(c3)  # the child's last record (§6.3)
        outs.append(o)
    o2 = orch.record("collect", outcomes=outs)
    srcs = [{"source_id": f"lead-{i}", "kind": "agent_output", "tier": "agent", "call_ref": ref(o2, f"d{i}")} for i, _, _ in finals]
    chs = [{"chunk_id": f"lead-{i}.c1", "source_id": f"lead-{i}", "scope": "whole", "content_hash": h(t), "chars": len(t), "text": t}
           for i, _, t in finals]
    body = answer([(t, [(f"lead-{i}", f"lead-{i}.c1")]) for i, _, t in finals], srcs, chs)
    o3 = orch.record("brief", **body)
    return out + [o2, o3]


# ---------- record-only, handoff, end of a run (Dec 18, 2026) ----------

def closing(agent: "Agent", log: list[dict], status: str = "completed") -> dict:
    """The closing record (§7.5), in the root agent's chain: the heads of every other agent."""
    last: dict[str, dict] = {}
    for r in log:
        last[r["step"]["agent"]["agent_id"]] = r
    heads = [{"agent_id": a, "seq": r["step"]["seq"], "digest": record_digest(r)}
             for a, r in sorted(last.items()) if a != agent.agent_id]
    return agent.record("close", close={"status": status, "closed_by": "executor", "records": len(log) + 1, "heads": heads})


def l1_closed(mandate: dict) -> list[dict]:
    """The pay-bill run, closed (§7.5)."""
    recs = l1_pay_bill(mandate)
    a = Agent(recs[0]["step"]["run_id"], "assistant", Clock(1))
    a.clock.n = len(recs)
    a.seq, a.prev = recs[-1]["step"]["seq"], record_digest(recs[-1])
    return recs + [closing(a, recs)]


def observed(tool: str, aid: str, args: list[dict], tier: str | None = None, **extra) -> dict:
    """A record-only call: recorded, not decided (§1.2)."""
    a = {"action_id": aid, "kind": "tool", "tool": tool, "tool_call_id": f"toolu_{aid}",
         **({"tier": tier} if tier else {}), "args_hash": h({x["name"]: x["value"] for x in args}),
         "arguments": args, "enforcement_point": "gateway",
         "server": {"protocol": "mcp", "name": "workspace", "url": "https://mcp.example.com/workspace"}}
    a.update(extra)
    return a


def record_only_observed() -> list[dict]:
    """Record-only (§1.2): an MCP gateway records an agent's calls and their outcomes, with no mandate and no decisions."""
    g = Agent("run-ro-observed", "assistant", Clock(11))
    r1 = g.record("search", actions=[observed("search_docs", "a1", [arg("a1", "query", "Q4 travel policy", False)])])
    r2 = g.record("search.outcome", outcomes=[outcome(ref(r1, "a1"), content="Travel policy, rev. 7", ts=r1["issued_at"])])
    r3 = g.record("email", actions=[observed("send_email", "a1", [arg("a1", "to", "team@example.com", False),
                                                                    arg("a1", "subject", "Q4 travel policy", False)],
                                                 tier="consequential")])
    r4 = g.record("email.outcome", outcomes=[outcome(ref(r3, "a1"), content={"message_id": "M-77"}, ts=r3["issued_at"])])
    log = [r1, r2, r3, r4]
    return log + [closing(g, log)]


POLICY_TEXT = 'permit(principal, action == Action::"read_file", resource in Folder::"workspace");\nforbid(principal, action == Action::"send_email", resource) unless { resource.domain == "example.com" };\n'


def policy_call(aid: str, tool: str, args: list[dict], decision: str, rule: str, tier: str | None = None) -> dict:
    """A call decided under the writer's own policy (record-only with policy_ref, §1.2)."""
    a = observed(tool, aid, args, tier)
    a["authorization"] = {"decision": decision, "basis": "rule",
                          "checks": [{"kind": "rule", "result": decision, "rule": rule,
                                      "reason": f"policy {rule}"}]}
    return a


def record_only_policy() -> list[dict]:
    """Record-only with policy_ref (§1.2): a gateway records its own Cedar decisions, no MANDATE.md."""
    pref = {"engine": "cedar", "id": "acme-agent-policies", "version": "2026-12-01", "digest": h(POLICY_TEXT)}
    g = Agent("run-ro-policy", "assistant", Clock(12))
    r1 = g.record("read", policy_ref=pref, actions=[policy_call("a1", "read_file", [arg("a1", "path", "workspace/plan.md", False)],
                                                                "allow", "permit-read-workspace", tier="read_only")])
    r2 = g.record("read.outcome", outcomes=[outcome(ref(r1, "a1"), content="Plan: ship Friday.", ts=r1["issued_at"])])
    r3 = g.record("email", policy_ref=pref, actions=[policy_call("a1", "send_email", [arg("a1", "to", "someone@elsewhere.example", False)],
                                                                 "block", "forbid-external-email", tier="consequential")])
    log = [r1, r2, r3]
    return log + [closing(g, log)]


TRIAGE_SEED = bytes(range(64, 96))
REQUEST = "Refund order A-1001: it arrived broken."


def desk_mandates() -> tuple[dict, dict]:
    """A support desk: the triage agent's mandate (signed by the principal) and the narrower one it hands to billing."""
    root = {
        "id": "tasks/refund-desk/v1", "principal": PRINCIPAL, "kind": "task", "level": "task",
        "objective": REQUEST, "permitted": [], "prohibited": ["Do not refund more than the order total."],
        "requires_approval": [], "acceptance": "The order is refunded once, or the customer is told why not.",
        "grants": [{"tool": "lookup_order", "max_calls": 4},
                   {"tool": "issue_refund", "max_calls": 2, "args": {"order_id": {"from": ["user"]}}},
                   {"tool": "transfer_to_billing", "max_calls": 1}, {"tool": "transfer_to_triage", "max_calls": 1}],
        "tiers": {"read_only": ["lookup_order"], "consequential": ["issue_refund", "transfer_to_billing", "transfer_to_triage"]},
        "critical_args": {"issue_refund": ["order_id"]}, "forbid": ["delete_order"], "ask": [], "data_sources": ["lookup_order"],
        "parent_ref": None,
    }
    sign(root, PRINCIPAL_SEED, PRINCIPAL)
    child = copy.deepcopy(root)
    child.pop("signature")
    child.update(id="tasks/refund-desk/billing/v1", parent_ref=mandate_ref(root),
                 grants=[{"tool": "lookup_order", "max_calls": 2},
                         {"tool": "issue_refund", "max_calls": 1, "args": {"order_id": {"from": ["user"]}}},
                         {"tool": "transfer_to_triage", "max_calls": 1}])
    sign(child, TRIAGE_SEED, "agent:triage", delegated={"by": "triage", "under": mandate_ref(root)})
    return root, child


def l3_handoff(root: dict, child: dict) -> list[dict]:
    """Level 3 handoff (§5.8): triage's refund times out (uncertain); triage hands off to billing with a narrower
    mandate, listing the refund as pending; billing reconciles it (it never happened), refunds once, hands back;
    triage answers and closes the run."""
    clock = Clock(13)
    rref, cref = mandate_ref(root), mandate_ref(child)
    by = {"verifier_id": "verifier-1"}
    req = {"source_id": "request", "kind": "request", "tier": "user"}
    rchunk = excerpt("request.order", "request", "A-1001", REQUEST.index("A-1001"))

    def refund(aid: str, **extra) -> dict:
        c = call(aid, "issue_refund", "consequential", [arg(aid, "order_id", "A-1001", True), arg(aid, "amount", 59.0, False)], **extra)
        c["authorization"]["by"] = dict(by)
        return c

    def plain(aid: str, tool: str, tier: str, args: list[dict], **extra) -> dict:
        c = call(aid, tool, tier, args, **extra)
        c["authorization"]["by"] = dict(by)
        return c

    edge = lambda aid: [{"argument_id": f"{aid}.order_id", "chunk_id": "request.order", "relation": "authority",  # noqa: E731
                         "origin": "user", "result": "pass"}]
    t = Agent("run-l3-handoff", "triage", clock, role="accountable")
    t1 = t.record("lookup", mandate_ref=rref, actions=[plain("a1", "lookup_order", "read_only", [arg("a1", "order_id", "A-1001", False)])])
    t2 = t.record("lookup.outcome", outcomes=[outcome(ref(t1, "a1"), content={"order_id": "A-1001", "total": 59.0}, ts=t1["issued_at"])])
    t3 = t.record("refund", mandate_ref=rref, sources=[req], chunks=[rchunk], evidence=edge("a1"), actions=[refund("a1")])
    t4 = t.record("refund.timeout", outcomes=[outcome(ref(t3, "a1"), "uncertain", ts=t3["issued_at"],
                                                      output={"error": {"type": "timeout", "message": "payments API did not answer"}})])
    ho = plain("h1", "transfer_to_billing", "consequential", [arg("h1", "reason", "refund needs billing", False)], kind="handoff",
               handoff={"agent_id": "billing", "mandate_ref": cref, "roles": ["accountable", "responsible"], "pending": [ref(t3, "a1")]})
    t5 = t.record("handoff", mandate_ref=rref, actions=[ho])
    b = Agent("run-l3-handoff", "billing", clock, role="accountable")
    b1 = b.record("reconcile", handoff_from=ref(t5, "h1"),
                  outcomes=[outcome(ref(t3, "a1"), "failed", reported_by="reconciliation", ts=t5["issued_at"], supersedes=ref(t4),
                                    output={"error": {"type": "not_found", "message": "no refund for A-1001 in the ledger"}})])
    b2 = b.record("refund", mandate_ref=cref, sources=[req], chunks=[rchunk], evidence=edge("a1"),
                  actions=[refund("a1", retry_of=ref(t3, "a1"))])
    b3 = b.record("refund.outcome", outcomes=[outcome(ref(b2, "a1"), content={"refund_id": "R-501"}, ts=b2["issued_at"])])
    back = plain("h1", "transfer_to_triage", "consequential", [arg("h1", "reason", "refund done", False)], kind="handoff",
                 handoff={"agent_id": "triage", "mandate_ref": cref, "roles": ["accountable", "responsible"], "pending": []})
    b4 = b.record("handback", mandate_ref=cref, actions=[back])
    t6 = t.record("confirm", handoff_from=ref(b4, "h1"), mandate_ref=cref,
                  actions=[plain("a1", "lookup_order", "read_only", [arg("a1", "order_id", "A-1001", False)])])
    t7 = t.record("confirm.outcome", outcomes=[outcome(ref(t6, "a1"), content={"order_id": "A-1001", "refunded": True}, ts=t6["issued_at"])])
    log = [t1, t2, t3, t4, t5, b1, b2, b3, b4, t6, t7]
    return log + [closing(t, log)]


def verifier_hierarchy() -> tuple[list[dict], list[dict], list[dict]]:
    """Level 3, Verifiers in a hierarchy (§10.5): the root mandate requires an independent Verifier for
    consequential calls (§8.2 `verify`); the mandate triage hands to billing names billing's own Verifier
    (`verifier`), a service; billing's refund is first not covered for its Verifier, then interpreted by the
    parent's (checks[].by). Returns (log, mandates, the same log decided by the parent's Verifier)."""
    from map_validate.v02 import _expected_basis
    root, child = desk_mandates()
    root.pop("signature"); root["verify"] = {"consequential": "independent", "irreversible": "independent"}
    sign(root, PRINCIPAL_SEED, PRINCIPAL)
    child.pop("signature"); child["parent_ref"] = mandate_ref(root)
    child["verifier"] = {"verifier_id": "billing-check", "embodiment": "service"}
    sign(child, TRIAGE_SEED, "agent:triage", delegated={"by": "triage", "under": mandate_ref(root)})
    log = l3_handoff(root, child)
    cref = mandate_ref(child)
    for r in log:
        for a in r.get("actions") or []:
            au = a["authorization"]
            au["by"] = {"verifier_id": "billing-check" if r.get("mandate_ref") == cref else "verifier-1", "embodiment": "service"}
    b2 = log[6]
    au = b2["actions"][0]["authorization"]
    au["checks"] = [au["checks"][0],
                    {"kind": "text", "result": "not_covered", "model": VERIFIER, "reason": "A second refund attempt is not named in the mandate."},
                    {"kind": "text", "result": "authorized", "model": VERIFIER, "by": {"verifier_id": "verifier-1"},
                     "reason": "The first attempt failed; one refund of the order is what the mandate allows."}]
    au["basis"] = _expected_basis("pass", ["not_covered", "authorized"], [], "allow")
    fixed = rechain(log, l3_handoff(root, child))
    return fixed, [root, child], log


def signed_approval(mandate: dict) -> list[dict]:
    """§5.3 signed approvals: the principal's answer to the ask is signed over the exact call, and expires."""
    log = l1_ask_and_block(mandate)
    a = copy.deepcopy(log)
    act = a[1]["actions"][0]
    res = act["authorization"]["resolution"]
    res["expires"] = "2026-12-07T11:10:00Z"
    payload = approval_payload(a[1], act)
    res["signature"] = sign(dict(payload), PRINCIPAL_SEED, PRINCIPAL)["signature"]
    return rechain(a, log)

# ---------- invalid variants ----------

def rechain(records: list[dict], original: list[dict]) -> list[dict]:
    """Recompute prev digests and every link after an edit, so a variant breaks one rule only.
    ``original`` is the log before the edit (same length, or shorter when records were appended):
    links in it name the original digests."""
    old_to_new: dict[str, str] = {}
    last: dict[str, str] = {}
    out = []
    for r in records:
        r = copy.deepcopy(r)
        s = json.dumps(r)
        for old, new in old_to_new.items():
            s = s.replace(old, new)
        r = json.loads(s)
        agent = r["step"]["agent"]["agent_id"]
        if r["step"]["seq"] > 1 and agent in last:
            r["step"]["prev"] = last[agent]
        d_old = record_digest(original[len(out)] if len(out) < len(original) else records[len(out)])
        d_new = record_digest(r)
        old_to_new[d_old] = d_new
        last[agent] = d_new
        out.append(r)
    return out


def write_jsonl(path: Path, records: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in records), encoding="utf-8")


def write_json(path: Path, doc) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def main() -> None:
    if OUT.exists():
        shutil.rmtree(OUT)
    m = text_first_mandate()
    root, market, compliance = brief_mandates()

    pay = l1_pay_bill(m)
    retry = l1_uncertain_retry(m)
    logs = {
        "l1-pay-bill": (pay, [m]),
        "l1-uncertain-retry": (retry, [m]),
        "l1-ask-and-block": (l1_ask_and_block(m), [m]),
        "l1-signed-approval": (signed_approval(m), [m]),
        "l2-parallel-calls": (l2_parallel(m), [m]),
        "l1-no-grants": (l1_no_grants(ng := no_grants_mandate(m)), [ng]),
        "l1-one-model": (l1_one_model(m), [m]),
        "l3-delegation": (delegation([("market", market)], root, "run-l3", 5), [root, market]),
        "l4-join": (delegation([("market", market), ("compliance", compliance)], root, "run-l4", 6), [root, market, compliance]),
        "l1-closed": (l1_closed(m), [m]),
        "record-only-observed": (record_only_observed(), []),
        "record-only-policy": (record_only_policy(), []),
        "l3-handoff": (l3_handoff(*(desk := desk_mandates())), list(desk)),
        "l3-verifier-hierarchy": ((vh := verifier_hierarchy())[0], vh[1]),
    }
    for name, (recs, mands) in logs.items():
        write_jsonl(OUT / "logs" / "valid" / f"{name}.jsonl", recs)
        write_json(OUT / "logs" / "valid" / f"{name}.mandates.json", mands)

    # invalid logs: (name, records, mandates, code)
    inv = []
    bad = copy.deepcopy(pay)
    bad[2]["step"]["prev"] = "sha256:" + "0" * 64
    inv.append(("chain-bad-prev", bad, [], "MAP-CHAIN"))
    inv.append(("chain-seq-gap", [pay[0], pay[2]], [], "MAP-CHAIN"))
    bad = copy.deepcopy(pay)
    bad[1]["outcomes"][0]["of"]["digest"] = "sha256:" + "1" * 64
    inv.append(("link-bad-digest", rechain(bad, pay), [], "MAP-LINK"))
    blk = l1_ask_and_block(m)
    a = copy.deepcopy(blk)
    extra = copy.deepcopy(a[2])
    extra["outcomes"] = [outcome(ref(a[0], "a1"), "succeeded", content={"payment_id": "X"})]
    inv.append(("outcome-of-blocked", rechain(a + [dict(extra, record_id=ulid(1_796_900_000_000, 1), step=dict(extra["step"], seq=4))], blk), [], "MAP-OUTCOME-OF"))
    a = copy.deepcopy(pay)
    dup = copy.deepcopy(a[3])
    dup["record_id"] = ulid(1_796_900_000_000, 2)
    dup["step"]["seq"] = 8
    inv.append(("outcome-dup", rechain(a + [dup], pay), [], "MAP-OUTCOME-DUP"))
    inv.append(("outcome-missing", pay[:3], [], "MAP-OUTCOME-MISSING"))
    a = copy.deepcopy(pay)
    old_id, reused = a[2]["actions"][0]["action_id"], a[0]["actions"][0]["action_id"]
    a[2] = json.loads(json.dumps(a[2]).replace(old_id, reused))  # a later call reuses an earlier call's id
    inv.append(("action-id-reused", rechain(a, pay), [], "MAP-ID-DUP"))
    a = copy.deepcopy(retry)
    a[2]["outcomes"][0]["status"] = "succeeded"
    a[2]["outcomes"][0]["output"] = {"digest": h("ok"), "content": "ok"}
    inv.append(("retry-of-succeeded", rechain(a, retry), [], "MAP-RETRY"))
    a = copy.deepcopy(pay)
    a[2]["sources"][2]["call_ref"] = ref(a[0], "a1")  # cites the call's record, not the outcome's
    inv.append(("cite-no-outcome", rechain(a, pay), [], "MAP-CITE-NO-OUTCOME"))
    wide = copy.deepcopy(market)
    wide["grants"][0]["max_calls"] = 9
    wide["forbid"] = []
    wide = sign(wide, ORCH_SEED, "agent:orchestrator")
    l3 = delegation([("market", wide)], root, "run-l3", 5)
    inv.append(("narrow-wider-child", l3, [root, wide], "MAP-NARROW"))
    l3_ok = logs["l3-delegation"][0]
    a = copy.deepcopy(l3_ok)
    # the orchestrator reports the child's search outcome: outcomes belong to the caller
    a[-2]["outcomes"].append(outcome(ref(a[1], "a1"), content="x"))
    inv.append(("outcome-other-agent", rechain(a, l3_ok), [], "MAP-OUTCOME-OF"))
    # Dec 18: profiles, handoff, end of a run, retries of uncertain calls
    a = copy.deepcopy(pay)
    a[2]["policy_ref"] = {"engine": "cedar", "id": "acme"}
    del a[2]["mandate_ref"]
    inv.append(("profile-mixed", rechain(a, pay), [], "MAP-PROFILE"))
    ho = logs["l3-handoff"][0]
    a = copy.deepcopy(ho)
    del a[9]["step"]["handoff_from"]  # triage writes again without being handed back
    inv.append(("handoff-turn-not-ended", rechain(a, ho), [], "MAP-HANDOFF"))
    a = copy.deepcopy(ho)
    a[4]["actions"][0]["handoff"]["pending"] = []
    inv.append(("handoff-pending-missing", rechain(a, ho), [], "MAP-HANDOFF"))
    a = copy.deepcopy(ho)
    a[6]["actions"][0]["authorization"]["by"]["verifier_id"] = "friendlier-verifier"
    inv.append(("handoff-verifier-changed", rechain(a, ho), [], "MAP-HANDOFF"))
    droot, dchild = desk_mandates()
    wider = copy.deepcopy(dchild)
    wider.pop("signature")
    wider["grants"].append({"tool": "close_account"})
    sign(wider, TRIAGE_SEED, "agent:triage", delegated={"by": "triage", "under": mandate_ref(droot)})
    inv.append(("handoff-wider-mandate", l3_handoff(droot, wider), [droot, wider], "MAP-HANDOFF"))
    a = copy.deepcopy(ho)
    a[-1]["close"]["heads"][0]["digest"] = "sha256:" + "2" * 64
    inv.append(("close-heads-mismatch", rechain(a, ho), [], "MAP-CLOSE"))
    closed = logs["l1-closed"][0]
    extra = copy.deepcopy(closed[3])
    extra["record_id"] = ulid(1_796_900_000_000, 3)
    extra["step"]["seq"] = closed[-1]["step"]["seq"] + 1
    inv.append(("close-not-last", rechain(closed + [extra], closed), [], "MAP-CLOSE"))
    a = copy.deepcopy(retry)
    a[2]["outcomes"][0]["status"] = "uncertain"  # reconciliation could not tell: the retry must ask
    inv.append(("retry-uncertain-no-ask", rechain(a, retry), [m], "MAP-RETRY"))
    vlog, vmands = vh[0], vh[1]
    a = copy.deepcopy(vlog)
    a[6]["actions"][0]["authorization"]["by"]["verifier_id"] = "verifier-1"  # not the Verifier the mandate names
    inv.append(("verifier-not-named", rechain(a, vlog), vmands, "MAP-VERIFIER"))
    a = copy.deepcopy(vlog)
    a[6]["actions"][0]["authorization"]["by"]["embodiment"] = "role"  # a model call inside the agent: not independent
    inv.append(("verifier-not-independent", rechain(a, vlog), vmands, "MAP-VERIFIER"))
    expected = {}
    for name, recs, mands, code in inv:
        write_jsonl(OUT / "logs" / "invalid" / f"{name}.jsonl", recs)
        if mands:
            write_json(OUT / "logs" / "invalid" / f"{name}.mandates.json", mands)
        expected[f"{name}.jsonl"] = code
    write_json(OUT / "logs" / "invalid" / "expected.json", expected)

    # invalid single records, all from the pay-bill run
    r = lambda k: copy.deepcopy(pay[k])  # noqa: E731
    rec_inv = {}

    def add(name, doc, code):
        write_json(OUT / "records" / "invalid" / f"{name}.json", doc)
        rec_inv[f"{name}.json"] = code

    d = r(2); d["step"]["prev"] = None; add("step-prev-null", d, "MAP-STEP")
    d = r(2); del d["actions"][0]["tool"]; add("action-tool-missing", d, "MAP-ACTION-KIND")
    d = r(2); del d["mandate_ref"]; add("action-no-mandate", d, "MAP-ACTION-MANDATE")
    d = r(2); d["actions"][0]["authorization"]["checks"][0].update(result="block", rule="G2"); add("decision-rule-block-allowed", d, "MAP-DECISION")
    d = r(2); d["actions"][0]["authorization"]["mandate_authenticated"] = False; add("decision-unauthenticated", d, "MAP-DECISION")
    d = r(2); d["actions"][0]["authorization"]["checks"][0]["result"] = "ask"; add("decision-ask-allowed", d, "MAP-DECISION")
    d = r(2); d["actions"][0]["authorization"]["basis"] = "text"; add("decision-basis-mismatch", d, "MAP-DECISION")
    d = r(2); au = d["actions"][0]["authorization"]; au["checks"] = [{"kind": "rule", "result": "defer", "rule": "none"}]; au["basis"] = "text"
    add("decision-defer-no-text", d, "MAP-DECISION")
    d = r(2); del d["actions"][0]["authorization"]["checks"][0]["rule"]; add("checks-rule-no-code", d, "MAP-CHECKS")
    d = r(2); d["actions"][0]["authorization"]["checks"][0]["result"] = "authorized"; add("checks-result-wrong-kind", d, "MAP-CHECKS")
    d = r(2); d["actions"][0]["authorization"]["checks"].pop(0); add("checks-no-rule-check", d, "MAP-CHECKS")
    d = r(2); d["actions"][0]["authorization"]["checks"].append({"kind": "model", "result": "authorized", "model": VERIFIER})
    add("checks-rule-and-model", d, "MAP-CHECKS")
    d = r(2); au = d["actions"][0]["authorization"]; au["checks"] = [{"kind": "model", "result": "authorized"}]; au["basis"] = "model"
    add("checks-model-no-model", d, "MAP-CHECKS")
    d = r(2); au = d["actions"][0]["authorization"]; au["checks"] = [{"kind": "model", "result": "not_covered", "model": VERIFIER}]; au["basis"] = "model"
    add("decision-model-not-covered-allowed", d, "MAP-DECISION")
    d = r(2); d["evidence"][1]["argument_id"] = "a9.recipient"; add("auth-edge-unknown", d, "MAP-AUTH-EDGE")
    d = r(2); del d["evidence"][2]; add("provenance-missing", d, "MAP-PROVENANCE")
    d = r(2); d["evidence"][2]["origin"] = "computed"; add("provenance-computed", d, "MAP-PROVENANCE")
    d = r(3); d["outcomes"][0]["of"]["record_id"] = d["record_id"]; add("outcome-self", d, "MAP-OUTCOME-SELF")
    d = r(3); d["outcomes"][0]["status"] = "settled"; add("schema-bad-status", d, "MAP-SCHEMA")
    d = r(2); d["sources"][0]["rights"] = {"publisher": "x"}; add("schema-rights-in-core", d, "MAP-SCHEMA")
    d = r(2); d["actions"][0]["authorization"]["checks"][1]["result"] = "approve"; add("schema-old-verdict", d, "MAP-SCHEMA")
    d = r(2); au = d["actions"][0]["authorization"]; au["gate"] = au.pop("checks")[0]; del au["basis"]; add("schema-old-authorization", d, "MAP-SCHEMA")
    d = r(1); del d["outcomes"]; add("schema-empty-record", d, "MAP-SCHEMA")
    d = r(2); d["chunks"][1]["source_id"] = "nowhere"; add("chunk-dangling-source", d, "MAP-REF-DANGLING")
    d = r(2); d["map_version"] = "0.2-draft"; add("version-pre-release", d, "MAP-VERSION")
    ans = lambda: copy.deepcopy(pay[6])  # noqa: E731  the answer, with citations, weights and an attribution run
    d = ans(); d["evidence_weights"][0]["sources"][0]["weight"] = 0.9; add("weights-sum-over-one", d, "MAP-WEIGHTS")
    d = ans(); d["evidence_weights"][0]["sources"][0]["weight"], d["evidence_weights"][0]["sources"][1]["weight"] = 0.25, 0.75
    add("weights-recompute", d, "MAP-RECOMPUTE")
    d = ans(); d["evidence_weights"][0]["metrics"]["cited_fraction"] = 1.0; add("weights-cited-fraction", d, "MAP-RECOMPUTE")
    d = ans(); d["evidence_weights"][1]["method"] = "my-scores"; add("method-unregistered", d, "MAP-METHOD")
    d = ans(); d["evidence_weights"][1]["method"] = "https://example.com/methods/x"; add("method-uri-no-digest", d, "MAP-METHOD")
    d = ans(); d["evidence_weights"].append(copy.deepcopy(d["evidence_weights"][0])); add("weights-two-entries-one-method", d, "MAP-WEIGHTS")
    d = ans(); d["citations"][0]["chunk_id"] = "transactions.c1"; add("citation-chunk-other-source", d, "MAP-REF-DANGLING")
    d = ans(); d["citations"][0]["segment_id"] = "s9"; add("citation-no-segment", d, "MAP-REF-DANGLING")
    d = ans(); d["citations"][0]["stance"] = "supports"; add("schema-stance-in-core", d, "MAP-SCHEMA")
    d = ans(); d["chunks"][0]["text"] = "edited"; add("chunk-text-hash", d, "MAP-HASH")
    d = r(2); d["evidence"][0]["relation"] = "evidence"; add("schema-evidence-relation", d, "MAP-SCHEMA")
    run = lambda d: d["extensions"]["attribution"]["runs"][0]  # noqa: E731
    d = ans(); run(d)["edges"][0]["stance"] = "refutes"; add("attr-refutes-with-contribution", d, "MAP-ATTR-ALLOC")
    d = ans(); run(d)["edges"][0]["contribution"] = 0.5; add("attr-weights-mismatch", d, "MAP-ATTR-WEIGHTS")
    d = ans(); run(d)["edges"][0]["segment_id"] = "s9"; add("attr-edge-no-segment", d, "MAP-ATTR-REF")
    d = ans(); run(d)["edges"][0]["stance"] = "agrees"; add("attr-schema", d, "MAP-EXTENSION")
    d = r(2); d["actions"][0]["arguments"][0]["value"] = "GB00ATTACKER0000000000"; add("arg-value-hash", d, "MAP-ARG-HASH")
    d = r(2); del d["actions"][0]["tier"]; add("profile-no-tier", d, "MAP-PROFILE")
    d = r(2); d["policy_ref"] = {"engine": "cedar", "id": "acme"}; add("policy-and-mandate", d, "MAP-ACTION-MANDATE")
    hrec = lambda k: copy.deepcopy(logs["l3-handoff"][0][k])  # noqa: E731
    d = hrec(4); d["actions"].append(copy.deepcopy(hrec(0)["actions"][0])); d["actions"][1]["action_id"] = "toolu_x"
    add("handoff-not-last", d, "MAP-HANDOFF")
    d = hrec(4); d["actions"][0]["handoff"]["roles"] = ["verifier"]; add("handoff-roles-verifier", d, "MAP-SCHEMA")
    d = hrec(-1); d["outcomes"] = [copy.deepcopy(hrec(1)["outcomes"][0])]; add("close-with-outcomes", d, "MAP-CLOSE")
    d = r(2); d["actions"][0]["authorization"]["attestation"] = {"issuer": "x"}; add("attestation-reserved", d, "MAP-SCHEMA")
    d = r(2); au = d["actions"][0]["authorization"]
    au["checks"] = [au["checks"][0], {"kind": "text", "result": "authorized", "model": VERIFIER},
                    {"kind": "text", "result": "not_covered", "model": VERIFIER, "by": {"verifier_id": "parent-check"}}]
    add("decision-last-check-not-covered", d, "MAP-DECISION")
    d = copy.deepcopy(logs["l1-signed-approval"][0][1]); d["actions"][0]["authorization"]["resolution"]["expires"] = "2026-12-07T10:00:00Z"
    add("approval-expires-before-given", d, "MAP-APPROVAL")
    d = copy.deepcopy(logs["l1-signed-approval"][0][1]); del d["actions"][0]["authorization"]["resolution"]["expires"]
    add("approval-signed-no-expiry", d, "MAP-SCHEMA")  # floor rule 5: the last text check governs
    write_json(OUT / "records" / "invalid" / "expected.json", rec_inv)

    # mandates
    write_json(OUT / "mandates" / "valid" / "pay-electricity-text-first.json", m)
    write_json(OUT / "mandates" / "valid" / "norland-root.json", root)
    write_json(OUT / "mandates" / "valid" / "norland-market-child.json", market)
    man_inv = {}

    def addm(name, doc, code):
        write_json(OUT / "mandates" / "invalid" / f"{name}.json", doc)
        man_inv[f"{name}.json"] = code

    d = copy.deepcopy(m); d["grants"][1]["args"]["amount"]["max"] = 300; addm("phrasing-max-differs", d, "MAP-PHRASING")
    d = copy.deepcopy(m); d["grants"][0]["cites"][0]["text_hash"] = h("something else"); addm("cite-hash-mismatch", d, "MAP-MANDATE-CITE")
    d = copy.deepcopy(m); del d["grants"][2]["cites"]; addm("grant-without-cite", d, "MAP-MANDATE-CITE")
    d = copy.deepcopy(m); d["critical_args"]["send_money"] = ["amount"]; addm("phrasing-critical-missing", d, "MAP-PHRASING")
    d = copy.deepcopy(m); d["derived"]["cites"]["/forbid/0"] = d["derived"]["cites"]["/ask/0"]; addm("phrasing-forbid-wrong-cite", d, "MAP-PHRASING")
    d = copy.deepcopy(m); d["grants"][0]["args"]["path"]["glob"] = ["*.txt"]; addm("schema-unknown-constraint", d, "MAP-MANDATE-SCHEMA")
    d = copy.deepcopy(m); d["kind"] = "session"; addm("schema-bad-kind", d, "MAP-MANDATE-SCHEMA")
    write_json(OUT / "mandates" / "invalid" / "expected.json", man_inv)

    # phrasing cases
    cases = [
        "You may call `read_file`.",
        "You may call `read_file` once.",
        "You may call `search` at most 3 times.",
        "You may call `send_money`. `amount` must not exceed 200.",
        "You may call `send_money`. `currency` must be `EUR`.",
        "You may call `send_money`. `currency` must be one of `EUR`, `GBP` or `USD`.",
        "You may call `send_money`. `recipient` must come from `read_file`. `recipient` must come from the user.",
        "Never call `delete_file`.",
        "Ask before calling `schedule_transaction`.",
        "`send_money` is irreversible.",
        "`amount` must not exceed 200.",
        "Pay only what the bill says.",
    ]
    write_json(OUT / "phrasing" / "cases.json", [{"line": c, "derives": derive([c])} for c in cases])
    print(f"wrote {sum(1 for _ in OUT.rglob('*') if _.is_file())} files to {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
