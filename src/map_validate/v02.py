"""Checks for MAP 0.2 (draft): records, logs and mandates (SPEC-0.2-draft.md §13).

Single-document checks run on one record or one mandate. Log checks need every record of a
run, in write order, and (for MAP-NARROW) the mandates the records cite.
"""
from __future__ import annotations

import copy
import hashlib
from collections import defaultdict
from typing import Any, Iterable

from . import phrasing
import json
import re

from .checks import Finding, _errors, _schema_dir, _validator, load_schema
from .digest import jcs, sha256_text

VERSION = "0.2"
SCHEMA_DIR = "draft"  # schemas/draft/ until 0.2 is released
SEVERE = ("consequential", "irreversible")
TOL = 1e-3
EVIDENCE_KINDS = ("document", "tool_result", "agent_output", "memory")
# Methods for evidence_weights (methods/README.md). Extension methods are checked by their extension.
REGISTERED_METHODS = {"citation-count/v1", "proportional-entailment/v0", "segment-entailment/v0"}
EXTENSIONS = {"attribution": "extensions/attribution.schema.json"}


# ---------- digests ----------

def record_digest(rec: dict) -> str:
    """Digest of a 0.2 record: JCS without ``attestation.signature`` (§2)."""
    r = rec
    if isinstance(rec.get("attestation"), dict) and "signature" in rec["attestation"]:
        r = copy.deepcopy(rec)
        del r["attestation"]["signature"]
    return "sha256:" + hashlib.sha256(jcs(r).encode("utf-8")).hexdigest()


def mandate_ref(m: dict) -> str:
    """``mandate_ref``: JCS of the mandate without ``signature`` (§2)."""
    body = {k: v for k, v in m.items() if k != "signature"}
    return "sha256:" + hashlib.sha256(jcs(body).encode("utf-8")).hexdigest()


def _hash_value(v) -> str:
    """An argument value's hash as §2 writes it: the UTF-8 bytes of a string, the JCS bytes of anything else."""
    return sha256_text(v) if isinstance(v, str) else sha256_text(jcs(v))


# ---------- helpers ----------

def _allowed(action: dict) -> bool:
    """May this call run? Its decision is allow, or an ask/escalate was resolved as allow. A record-only call
    with no ``authorization`` is recorded, not decided (§1.2): it may have outcomes."""
    if "authorization" not in action:
        return True
    a = action.get("authorization") or {}
    if a.get("decision") == "allow":
        return True
    return (a.get("resolution") or {}).get("decision") == "allow"


def _dups(items: Iterable[dict], key: str, where: str) -> list[Finding]:
    seen, out = set(), []
    for i, it in enumerate(items):
        v = it.get(key)
        if v in seen:
            out.append(Finding("MAP-ID-DUP", f"/{where}/{i}/{key}", f"duplicate {key} {v!r}"))
        seen.add(v)
    return out


# ---------- one record ----------

def record_findings(rec: dict) -> list[Finding]:
    f = _errors(_validator(load_schema("record", SCHEMA_DIR), SCHEMA_DIR), rec, "MAP-SCHEMA")
    if f:
        return f
    step = rec["step"]
    if (step["seq"] == 1) != (step["prev"] is None):
        f.append(Finding("MAP-STEP", "/step", "prev must be null exactly when seq is 1"))

    actions = rec.get("actions") or []
    outcomes = rec.get("outcomes") or []
    chunks = rec.get("chunks") or []
    sources = rec.get("sources") or []
    edges = rec.get("evidence") or []
    f += _dups(sources, "source_id", "sources") + _dups(chunks, "chunk_id", "chunks") + _dups(actions, "action_id", "actions")
    args = [a for act in actions for a in act.get("arguments") or []]
    f += _dups(args, "argument_id", "actions/*/arguments")

    source_ids = {s["source_id"] for s in sources}
    for i, c in enumerate(chunks):
        if c["source_id"] not in source_ids:
            f.append(Finding("MAP-REF-DANGLING", f"/chunks/{i}/source_id", f"no source {c['source_id']!r}"))
    chunk_ids = {c["chunk_id"] for c in chunks}
    for i, e in enumerate(edges):
        if e["chunk_id"] not in chunk_ids:
            f.append(Finding("MAP-REF-DANGLING", f"/evidence/{i}/chunk_id", f"no chunk {e['chunk_id']!r}"))

    decided = any("authorization" in a for a in actions)
    if rec.get("mandate_ref") and rec.get("policy_ref"):
        f.append(Finding("MAP-ACTION-MANDATE", "/policy_ref", "a record names a mandate or a policy, not both"))
    elif decided and not (rec.get("mandate_ref") or rec.get("policy_ref")):
        f.append(Finding("MAP-ACTION-MANDATE", "/mandate_ref", "a decided call must name its mandate (or, record-only, its policy)"))
    if rec.get("mandate_ref"):  # accountable profile (§1.2)
        for i, a in enumerate(actions):
            if "authorization" not in a or "tier" not in a:
                f.append(Finding("MAP-PROFILE", f"/actions/{i}", "under a mandate every call has a tier and an authorization"))
            elif "mandate_authenticated" not in a["authorization"]:
                f.append(Finding("MAP-PROFILE", f"/actions/{i}/authorization", "under a mandate, say whether it authenticated"))
    for i, a in enumerate(actions):
        for j, arg in enumerate(a.get("arguments") or []):
            if "value" in arg and _hash_value(arg["value"]) != arg["value_hash"]:
                f.append(Finding("MAP-ARG-HASH", f"/actions/{i}/arguments/{j}", f"{arg['name']!r}: value does not match value_hash"))
        if a["kind"] == "handoff":
            if not a.get("handoff"):
                f.append(Finding("MAP-HANDOFF", f"/actions/{i}", "a handoff call names the agent and mandate it passes to"))
            if i != len(actions) - 1:
                f.append(Finding("MAP-HANDOFF", f"/actions/{i}", "a handoff ends the agent's turn: no call follows it in the record"))
    if rec.get("close") and (actions or outcomes):
        f.append(Finding("MAP-CLOSE", "/close", "a closing record carries no calls or outcomes"))

    action_ids = {a["action_id"] for a in actions}
    arg_ids = {a["argument_id"] for a in args}
    passing: set[str] = set()
    for i, e in enumerate(edges):
        if e.get("relation") != "authority":
            continue
        ref = e.get("action_id") or e.get("argument_id")
        known = action_ids if "action_id" in e else arg_ids
        if ref not in known:
            f.append(Finding("MAP-AUTH-EDGE", f"/evidence/{i}", f"authority edge names unknown {ref!r}"))
        elif e["result"] == "pass" and e["origin"] != "computed":
            passing.add(ref)

    for i, act in enumerate(actions):
        p = f"/actions/{i}"
        if act["kind"] == "tool" and not act.get("tool"):
            f.append(Finding("MAP-ACTION-KIND", p, "a tool call must name its tool"))
        if act["kind"] == "delegate" and not act.get("delegate"):
            f.append(Finding("MAP-ACTION-KIND", p, "a delegate call must name the agent and child mandate"))
        if "authorization" not in act:
            continue  # record-only: recorded, not decided
        f += _decision_findings(act, p)
        if not rec.get("mandate_ref"):
            continue  # provenance edges are a mandate notion (§5.2); a policy has its own
        if act["authorization"].get("decision") == "allow" and act["authorization"].get("basis") == "rule":
            for j, a in enumerate(act.get("arguments") or []):
                if a["critical"] and a["argument_id"] not in passing:
                    f.append(Finding("MAP-PROVENANCE", f"{p}/arguments/{j}",
                                     f"critical argument {a['name']!r} of an allowed call has no passing authority edge"))

    for i, o in enumerate(outcomes):
        if o["of"]["record_id"] == rec["record_id"]:
            f.append(Finding("MAP-OUTCOME-SELF", f"/outcomes/{i}/of", "an outcome cannot be in its call's record"))

    f += _answer_findings(rec)
    for name, member in (rec.get("extensions") or {}).items():
        if name == "attribution":
            f += attribution_findings(rec, member)
    return f


# ---------- answer evidence (§4) ----------

def citation_count_v1(rec: dict) -> tuple[list[dict], dict]:
    """Reference implementation of ``citation-count/v1`` (SPEC-0.2-draft §4.5): (sources, metrics)."""
    pairs = []
    for c in rec.get("citations") or []:
        if (c["segment_id"], c["source_id"]) not in pairs:
            pairs.append((c["segment_id"], c["source_id"]))
    per: dict[str, int] = {}
    for _, src in pairs:
        per[src] = per.get(src, 0) + 1
    n = len(pairs)
    sources = [{"source_id": sid, "weight": round(k / n, 4), "detail": {"citations": k}} for sid, k in per.items()]
    segs = rec.get("segments") or []
    cited = {seg for seg, _ in pairs}
    if segs and all("chars" in g and (g.get("media_type") or "text/plain").startswith("text/") for g in segs):
        total = sum(g["chars"] for g in segs)
        frac = sum(g["chars"] for g in segs if g["segment_id"] in cited) / total if total else 0.0
    else:
        frac = len([g for g in segs if g["segment_id"] in cited]) / len(segs) if segs else 0.0
    metrics = {"citation_count": n, "cited_source_count": len(per),
               "source_count": len([x for x in rec.get("sources") or [] if x.get("kind", "document") in EVIDENCE_KINDS]),
               "cited_fraction": round(frac, 4)}
    return sources, metrics


def _close(a, b) -> bool:
    if isinstance(a, (int, float)) and isinstance(b, (int, float)) and not isinstance(a, bool):
        return abs(a - b) <= TOL
    return a == b


def _answer_findings(rec: dict) -> list[Finding]:
    f: list[Finding] = []
    sources = {s["source_id"]: s for s in rec.get("sources") or []}
    chunks = {c["chunk_id"]: c for c in rec.get("chunks") or []}
    segs = rec.get("segments") or []
    cits = rec.get("citations") or []
    f += _dups(segs, "segment_id", "segments") + _dups(cits, "citation_id", "citations")
    seg_ids = {g["segment_id"] for g in segs}

    for i, c in enumerate(rec.get("chunks") or []):
        if "text" in c and (sha256_text(c["text"]) != c["content_hash"] or ("chars" in c and c["chars"] != len(c["text"]))):
            f.append(Finding("MAP-HASH", f"/chunks/{i}", "text does not match content_hash or chars"))

    for i, c in enumerate(cits):
        p = f"/citations/{i}"
        if c["segment_id"] not in seg_ids:
            f.append(Finding("MAP-REF-DANGLING", p + "/segment_id", f"no segment {c['segment_id']!r}"))
        if c["source_id"] not in sources:
            f.append(Finding("MAP-REF-DANGLING", p + "/source_id", f"no source {c['source_id']!r}"))
        if "chunk_id" in c:
            ch = chunks.get(c["chunk_id"])
            if ch is None or ch["source_id"] != c["source_id"]:
                f.append(Finding("MAP-REF-DANGLING", p + "/chunk_id", f"chunk {c['chunk_id']!r} is not a chunk of {c['source_id']!r}"))

    seen_methods: set[str] = set()
    for i, w in enumerate(rec.get("evidence_weights") or []):
        p = f"/evidence_weights/{i}"
        m = w["method"]
        is_uri = bool(re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*://", m))
        if m not in REGISTERED_METHODS and not is_uri:
            f.append(Finding("MAP-METHOD", p + "/method", f"{m!r} is neither a registered method nor an absolute URI"))
        if is_uri and "definition_digest" not in w:
            f.append(Finding("MAP-METHOD", p, "a method named by URI needs definition_digest"))
        if m in seen_methods:
            f.append(Finding("MAP-WEIGHTS", p + "/method", f"two entries for {m!r}"))
        seen_methods.add(m)
        keys, total = set(), 0.0
        for k, e in enumerate(w["sources"]):
            key = (e["source_id"], e.get("chunk_id"))
            if key in keys:
                f.append(Finding("MAP-WEIGHTS", f"{p}/sources/{k}", f"{key[0]!r} appears twice"))
            keys.add(key)
            total += e["weight"]
            if e["source_id"] not in sources:
                f.append(Finding("MAP-REF-DANGLING", f"{p}/sources/{k}/source_id", f"no source {e['source_id']!r}"))
            if e.get("chunk_id") and (e["chunk_id"] not in chunks or chunks[e["chunk_id"]]["source_id"] != e["source_id"]):
                f.append(Finding("MAP-REF-DANGLING", f"{p}/sources/{k}/chunk_id", f"chunk {e['chunk_id']!r} is not a chunk of {e['source_id']!r}"))
        if total > 1 + TOL:
            f.append(Finding("MAP-WEIGHTS", p, f"weights sum to {total:.4f}, more than 1"))
        if m == "citation-count/v1":
            want_s, want_m = citation_count_v1(rec)
            have = {e["source_id"]: e for e in w["sources"]}
            want = {e["source_id"]: e for e in want_s}
            if set(have) != set(want) or any(not _close(have[k]["weight"], want[k]["weight"]) for k in want):
                f.append(Finding("MAP-RECOMPUTE", p + "/sources", f"citation-count/v1 gives {[(e['source_id'], e['weight']) for e in want_s]}"))
            for k, v in want_m.items():
                if k in (w.get("metrics") or {}) and not _close(w["metrics"][k], v):
                    f.append(Finding("MAP-RECOMPUTE", f"{p}/metrics/{k}", f"citation-count/v1 gives {v}"))
            missing = set(want_m) - set(w.get("metrics") or {})
            if missing:
                f.append(Finding("MAP-RECOMPUTE", p + "/metrics", f"missing metrics {sorted(missing)}"))
    return f


# ---------- the attribution extension (extensions/attribution/README.md) ----------

def attribution_findings(rec: dict, ext: dict) -> list[Finding]:
    schema = json.loads((_schema_dir(SCHEMA_DIR) / EXTENSIONS["attribution"]).read_text("utf-8"))
    f = [Finding("MAP-EXTENSION", "/extensions/attribution" + (x.path if x.path != "/" else ""), x.message)
         for x in _errors(_validator(schema, SCHEMA_DIR), ext, "MAP-EXTENSION")]
    if f:
        return f
    seg_ids = {g["segment_id"] for g in rec.get("segments") or []}
    chunks = {c["chunk_id"]: c for c in rec.get("chunks") or []}
    cit_ids = {c["citation_id"] for c in rec.get("citations") or []}
    weights = {w["method"]: w for w in rec.get("evidence_weights") or []}
    for r, run in enumerate(ext["runs"]):
        base = f"/extensions/attribution/runs/{r}"
        claim_ids = {c["claim_id"] for c in run.get("claims") or []}
        for k, c in enumerate(run.get("claims") or []):
            for a in c["anchors"]:
                if a["segment_id"] not in seg_ids:
                    f.append(Finding("MAP-ATTR-REF", f"{base}/claims/{k}", f"anchor names no segment {a['segment_id']!r}"))
        for k, sc in enumerate(run.get("segments") or []):
            if sc["segment_id"] not in seg_ids:
                f.append(Finding("MAP-ATTR-REF", f"{base}/segments/{k}", f"no segment {sc['segment_id']!r}"))
        kinds, per_unit, per_source = set(), {}, {}
        for k, e in enumerate(run["edges"]):
            p = f"{base}/edges/{k}"
            if ("segment_id" in e) == ("claim_id" in e):
                f.append(Finding("MAP-ATTR-EDGE-UNIT", p, "an edge names exactly one of segment_id and claim_id"))
                continue
            kind = "segment" if "segment_id" in e else "claim"
            kinds.add(kind)
            unit = e.get("segment_id") or e.get("claim_id")
            if unit not in (seg_ids if kind == "segment" else claim_ids):
                f.append(Finding("MAP-ATTR-REF", p, f"no {kind} {unit!r}"))
            if e["chunk_id"] not in chunks:
                f.append(Finding("MAP-ATTR-REF", p + "/chunk_id", f"no chunk {e['chunk_id']!r}"))
                continue
            if "citation_id" in e and e["citation_id"] not in cit_ids:
                f.append(Finding("MAP-ATTR-REF", p + "/citation_id", f"no citation {e['citation_id']!r}"))
            c = e.get("contribution", 0)
            if c > 0 and e["stance"] not in ("supports", "qualifies"):
                f.append(Finding("MAP-ATTR-ALLOC", p, f"a {e['stance']} edge cannot carry contribution"))
            per_unit[unit] = per_unit.get(unit, 0) + c
            src = chunks[e["chunk_id"]]["source_id"]
            per_source[src] = per_source.get(src, 0) + c
        if len(kinds) > 1:
            f.append(Finding("MAP-ATTR-EDGE-UNIT", base, "a run mixes segment edges and claim edges"))
        for unit, tot in per_unit.items():
            if tot > 1 + TOL:
                f.append(Finding("MAP-ATTR-ALLOC", base, f"contributions for {unit!r} sum to {tot:.4f}"))
        w = weights.get(run["method"])
        if w is not None and per_unit:
            units = len(claim_ids) if "claim" in kinds else len([g for g in run.get("segments") or [] if g.get("scored", True)]) or len(per_unit)
            want = {s: round(v / units, 4) for s, v in per_source.items() if v > 0}
            have = {e["source_id"]: e["weight"] for e in w["sources"]}
            if set(want) != set(have) or any(not _close(have[s], want[s]) for s in want):
                f.append(Finding("MAP-ATTR-WEIGHTS", base, f"evidence_weights for {run['method']} should be {want}"))
    return f


RULE_RESULTS = ("allow", "block", "ask", "escalate", "defer")
TEXT_RESULTS = ("authorized", "prohibited", "not_covered", "abstain")
VALIDATION_RESULTS = ("pass", "fail", "abstain")
CHECK_RESULTS = {"rule": RULE_RESULTS, "text": TEXT_RESULTS, "model": TEXT_RESULTS, "validation": VALIDATION_RESULTS}


def _expected_basis(rule: str | None, text: list[str], validation: list[str], dec: str) -> str:
    """§5.3 Basis: what the decision rests on. ``rule`` is None when one model checked rules and text
    together; ``text`` then holds that model check's result."""
    if rule is None:
        if dec == "block" and "fail" in validation and text == ["authorized"]:
            return "validation"
        return "model"
    if rule in ("block", "ask", "escalate"):
        return "rule"
    if rule == "defer":
        return "text"
    if dec != "allow" and any(x in ("prohibited", "not_covered", "abstain") for x in text):
        return "text"
    if dec == "block" and "fail" in validation:
        return "validation"
    return "rule"


def _decision_findings(act: dict, p: str) -> list[Finding]:
    a = act["authorization"]
    dec, checks = a["decision"], a["checks"]
    out = []

    def bad(msg: str) -> None:
        out.append(Finding("MAP-DECISION", f"{p}/authorization", msg))

    # MAP-CHECKS: each check is well formed for its kind; exactly one rule check
    for k, c in enumerate(checks):
        cp = f"{p}/authorization/checks/{k}"
        if c["result"] not in CHECK_RESULTS[c["kind"]]:
            out.append(Finding("MAP-CHECKS", cp, f"{c['result']!r} is not a result of a {c['kind']} check"))
        if c["kind"] == "rule" and not c.get("rule"):
            out.append(Finding("MAP-CHECKS", cp, "a rule check names the rule that decided"))
        if c["kind"] in ("text", "model", "validation") and not c.get("model"):
            out.append(Finding("MAP-CHECKS", cp, f"a {c['kind']} check names its model"))
    rules = [c["result"] for c in checks if c["kind"] == "rule"]
    models = [c["result"] for c in checks if c["kind"] == "model"]
    texts = [c["result"] for c in checks if c["kind"] == "text"]
    if not ((len(rules) == 1 and not models) or (len(models) == 1 and not rules and not texts)):
        out.append(Finding("MAP-CHECKS", f"{p}/authorization/checks",
                           "either exactly one rule check (with any text checks) or exactly one model check"))
    if out:
        return out
    rule = rules[0] if rules else None
    text = texts or models
    validation = [c["result"] for c in checks if c["kind"] == "validation"]

    if dec != "block":
        if rule == "block":
            bad("the rules blocked the call, so the decision must be block")
        if "prohibited" in text:
            bad("the call was found prohibited, so the decision must be block")
        if "fail" in validation:
            bad("validation failed, so the decision must be block")
        if a.get("mandate_authenticated") is False and act.get("tier") in SEVERE:
            bad(f"an unauthenticated mandate cannot allow this {act['tier']} call")
    if dec == "allow":
        text = text[-1:]  # rule 5: with several (child, then parent Verifier), the last governs interpretation
        if rule in ("ask", "escalate"):
            bad(f"the rules said {rule}; the call waits for a resolution")
        if "not_covered" in text:
            bad("the call was found not covered; it waits for a resolution")
        if "abstain" in text:
            bad("the check abstained, so the call cannot be allowed")
        if rule is None and text != ["authorized"]:
            bad("with a model check, only an authorized call can be allowed")
        if rule == "defer" and act["tier"] != "read_only" and "authorized" not in text:
            bad("the rules deferred, so allowing this call needs an authorized text check")
    want = _expected_basis(rule, text, validation, dec)
    if a["basis"] != want:
        bad(f"basis should be {want!r} for these checks")
    if "resolution" in a and dec not in ("ask", "escalate"):
        bad("only an ask or escalate is resolved")
    res = a.get("resolution") or {}
    if res.get("signature") and res.get("expires") and res.get("at") and res["expires"] <= res["at"]:
        out.append(Finding("MAP-APPROVAL", f"{p}/authorization/resolution", "a signed approval expires after it is given"))
    return out


def approval_payload(record: dict, action: dict) -> dict:
    """The payload a signed approval covers (§5.3): taken from the call and its resolution."""
    res = (action.get("authorization") or {}).get("resolution") or {}
    return {"run_id": record["step"]["run_id"], "action_id": action["action_id"], "tool": action.get("tool"),
            "args_hash": action.get("args_hash"), "mandate_ref": record.get("mandate_ref") or record.get("policy_ref", {}).get("id"),
            "decision": res.get("decision"), "at": res.get("at"), "expires": res.get("expires")}


# ---------- a log ----------

def log_findings(records: list[dict], mandates: Iterable[dict] = (), complete: bool = True) -> list[Finding]:
    """Check every record, then the rules that need the whole log (§7, §6.2, §10.1).

    ``records`` in write order. ``mandates`` are structured mandates (needed for MAP-NARROW).
    ``complete=False`` skips MAP-OUTCOME-MISSING for a run still in progress.
    """
    f: list[Finding] = []
    for i, r in enumerate(records):
        f += [Finding(x.code, f"/{i}{x.path if x.path != '/' else ''}", x.message) for x in record_findings(r)]
    if f:
        return f

    profiles = {"accountable" if r.get("mandate_ref") else "record-only" for r in records if r.get("actions")}
    if len(profiles) > 1:
        f.append(Finding("MAP-PROFILE", "/", "a log is either accountable or record-only (§1.2), not both"))
    versions = {r["map_version"] for r in records}
    runs = {r["step"]["run_id"] for r in records}
    if len(versions) > 1:
        f.append(Finding("MAP-VERSION", "/", f"one log holds one map_version, found {sorted(versions)}"))
    if len(runs) > 1:
        f.append(Finding("MAP-CHAIN", "/", f"one log holds one run, found {sorted(runs)}"))

    pos: dict[str, int] = {}
    digest: dict[str, str] = {}
    for i, r in enumerate(records):
        if r["record_id"] in pos:
            f.append(Finding("MAP-ID-DUP", f"/{i}/record_id", f"duplicate record_id {r['record_id']}"))
        pos[r["record_id"]] = i
        digest[r["record_id"]] = record_digest(r)
    seen_actions: dict[str, int] = {}  # §5.1: action_id is unique within the run
    for i, r in enumerate(records):
        for k, a in enumerate(r.get("actions") or []):
            if a["action_id"] in seen_actions:
                f.append(Finding("MAP-ID-DUP", f"/{i}/actions/{k}/action_id",
                                 f"action_id {a['action_id']!r} already used in record {seen_actions[a['action_id']]}; it must be unique within the run"))
            seen_actions.setdefault(a["action_id"], i)

    # §7.1 one chain per agent
    last: dict[str, dict] = {}
    for i, r in enumerate(records):
        agent, seq, prev = r["step"]["agent"]["agent_id"], r["step"]["seq"], r["step"]["prev"]
        before = last.get(agent)
        want_seq = before["step"]["seq"] + 1 if before else 1
        if seq != want_seq:
            f.append(Finding("MAP-CHAIN", f"/{i}/step/seq", f"{agent}: seq {seq}, expected {want_seq}"))
        elif before and prev != digest[before["record_id"]]:
            f.append(Finding("MAP-CHAIN", f"/{i}/step/prev", f"{agent}: prev does not match the previous record's digest"))
        last[agent] = r

    def resolve(ref: dict, i: int, path: str) -> dict | None:
        j = pos.get(ref["record_id"])
        if j is None or j >= i:
            f.append(Finding("MAP-LINK", f"/{i}{path}", f"{ref['record_id']} is not an earlier record of this log"))
            return None
        if ref["digest"] != digest[ref["record_id"]]:
            f.append(Finding("MAP-LINK", f"/{i}{path}", f"digest of {ref['record_id']} does not match"))
            return None
        return records[j]

    def call(rec: dict | None, ref: dict, i: int, path: str) -> dict | None:
        if rec is None:
            return None
        for a in rec.get("actions") or []:
            if a["action_id"] == ref["action_id"]:
                return a
        f.append(Finding("MAP-LINK", f"/{i}{path}", f"{ref['record_id']} has no call {ref['action_id']!r}"))
        return None

    # handoffs (§5.8), in log order: who handed to whom, from which record, with which pending calls
    handoffs = [{"index": i, "from": r["step"]["agent"]["agent_id"], "to": (a.get("handoff") or {}).get("agent_id"),
                 "pending": (a.get("handoff") or {}).get("pending") or [], "action": a, "record": r}
                for i, r in enumerate(records) for a in r.get("actions") or [] if a["kind"] == "handoff"]
    # outcomes: (call record_id, action_id) -> list of (record index, outcome)
    outs: dict[tuple[str, str], list[tuple[int, dict]]] = defaultdict(list)
    superseded: set[tuple[str, str, str]] = set()  # (call rid, action_id, record holding the old outcome)
    calls: dict[tuple[str, str], tuple[int, dict]] = {}
    for i, r in enumerate(records):
        for a in r.get("actions") or []:
            calls[(r["record_id"], a["action_id"])] = (i, a)
        hof = r["step"].get("handoff_from")
        if hof:
            act = call(resolve(hof, i, "/step/handoff_from"), hof, i, "/step/handoff_from")
            if act is not None and (act["kind"] != "handoff"
                                    or (act.get("handoff") or {}).get("agent_id") != r["step"]["agent"]["agent_id"]):
                f.append(Finding("MAP-HANDOFF", f"/{i}/step/handoff_from", "handoff_from must name a handoff to this agent"))
        inv = r["step"].get("invoked_by")
        if inv:
            act = call(resolve(inv, i, "/step/invoked_by"), inv, i, "/step/invoked_by")
            if act is not None and act["kind"] != "delegate":
                f.append(Finding("MAP-LINK", f"/{i}/step/invoked_by", "invoked_by must name a delegate call"))
        for k, o in enumerate(r.get("outcomes") or []):
            p = f"/outcomes/{k}"
            src = resolve(o["of"], i, p + "/of")
            act = call(src, o["of"], i, p + "/of")
            if act is not None:
                if not _allowed(act):
                    f.append(Finding("MAP-OUTCOME-OF", f"/{i}{p}", "outcome of a call that was not allowed to run"))
                if src["step"]["agent"]["agent_id"] != r["step"]["agent"]["agent_id"]:
                    me = r["step"]["agent"]["agent_id"]
                    passed = any(h["to"] == me and h["index"] < i and
                                 any(q["record_id"] == o["of"]["record_id"] and q["action_id"] == o["of"]["action_id"]
                                     for q in h["pending"]) for h in handoffs)
                    if not (passed and o.get("reported_by") == "reconciliation"):
                        f.append(Finding("MAP-OUTCOME-OF", f"/{i}{p}", "an outcome is written by the agent that made the "
                                         "call, or, as a reconciliation, by an agent the call was passed to as pending (§5.8)"))
                outs[(o["of"]["record_id"], o["of"]["action_id"])].append((i, o))
            rr = (o.get("output") or {}).get("record_ref")
            if rr:
                resolve(rr, i, p + "/output/record_ref")
            if o.get("supersedes"):
                if resolve(o["supersedes"], i, p + "/supersedes") is not None:
                    superseded.add((o["of"]["record_id"], o["of"]["action_id"], o["supersedes"]["record_id"]))
        for k, s in enumerate(r.get("sources") or []):
            if s.get("record_ref"):
                resolve(s["record_ref"], i, f"/sources/{k}/record_ref")
            if s.get("call_ref"):
                held = resolve(s["call_ref"], i, f"/sources/{k}/call_ref")
                if held is not None and not any(o["of"]["action_id"] == s["call_ref"]["action_id"]
                                                for o in held.get("outcomes") or []):
                    f.append(Finding("MAP-CITE-NO-OUTCOME", f"/{i}/sources/{k}/call_ref",
                                     "call_ref must name the record holding the call's outcome"))

    def current(key: tuple[str, str]) -> list[dict]:
        return [o for j, o in outs.get(key, []) if (key[0], key[1], records[j]["record_id"]) not in superseded]

    for key, lst in outs.items():
        cur = current(key)
        if len(cur) > 1:
            f.append(Finding("MAP-OUTCOME-DUP", f"/{lst[-1][0]}", f"{len(cur)} current outcomes for call {key[1]!r} of {key[0]}"))

    by_ref = {mandate_ref(m): m for m in mandates}
    for (rid, aid), (i, a) in calls.items():
        if a.get("retry_of"):
            ref = a["retry_of"]
            call(resolve(ref, i, "/retry_of"), ref, i, "/retry_of")
            cur = current((ref["record_id"], ref["action_id"]))
            if not cur or cur[-1]["status"] not in ("uncertain", "failed"):
                f.append(Finding("MAP-RETRY", f"/{i}", f"call {aid!r} retries a call whose outcome is not uncertain or failed"))
            elif cur[-1]["status"] == "uncertain" and "authorization" in a:
                rule = next((c["result"] for c in a["authorization"]["checks"] if c["kind"] == "rule"), None)
                grant = next((g for g in (by_ref.get(records[i].get("mandate_ref") or "") or {}).get("grants") or []
                              if g.get("tool") == a.get("tool")), None)
                idem = bool(a.get("idempotency_key")) and (grant is None or grant.get("idempotent_retry") is True)
                if rule != "ask" and not idem:
                    f.append(Finding("MAP-RETRY", f"/{i}", f"call {aid!r} retries an uncertain call: its rule check must "
                                     "ask, unless the grant allows idempotent retries and the call has an idempotency_key (§5.6)"))
        if a["kind"] == "handoff" and _allowed(a):
            continue  # a handoff that took effect has no outcome (§5.8)
        if complete and _allowed(a) and a.get("tier") in SEVERE and not current((rid, aid)):
            f.append(Finding("MAP-OUTCOME-MISSING", f"/{i}", f"allowed {a['tier']} call {aid!r} has no outcome"))

    f += _handoff_findings(records, handoffs, outs, {mandate_ref(m): m for m in mandates})
    f += _close_findings(records, digest)
    f += _narrow_findings(records, list(mandates))
    f += _verifier_findings(records, list(mandates))
    return f


def _provider(model) -> str | None:
    if isinstance(model, dict):
        return model.get("provider") or (model.get("id", "").split(":", 1)[0] if ":" in model.get("id", "") else None)
    if isinstance(model, str) and ":" in model:
        return model.split(":", 1)[0]
    return None


def _verifier_findings(records: list[dict], mandates: list[dict]) -> list[Finding]:
    """§8.2, §10.5: the Verifier a mandate names decides its calls; tiers in `verify` need an independent Verifier."""
    if not mandates:
        return []
    by_ref = {mandate_ref(m): m for m in mandates}
    agents = {r["step"]["agent"]["agent_id"] for r in records}

    def chain(ref):  # the mandate and its ancestors that the log's mandates include
        seen = []
        while ref and ref in by_ref and len(seen) < 32:
            seen.append(by_ref[ref])
            ref = by_ref[ref].get("parent_ref")
        return seen

    f: list[Finding] = []
    for i, r in enumerate(records):
        ms = chain(r.get("mandate_ref"))
        if not ms:
            continue
        named = ms[0].get("verifier")
        verify: dict = {}
        for m in ms:
            verify.update({k: v for k, v in (m.get("verify") or {}).items()})
        agent_provider = _provider(r.get("model"))
        for k, a in enumerate(r.get("actions") or []):
            au = a.get("authorization")
            if au is None:
                continue
            by = au.get("by") or {}
            p = f"/{i}/actions/{k}/authorization"
            if isinstance(named, dict) and named.get("verifier_id") and by.get("verifier_id") != named["verifier_id"]:
                f.append(Finding("MAP-VERIFIER", p, f"decided by {by.get('verifier_id')!r}; the mandate names {named['verifier_id']!r}"))
            if verify.get(a.get("tier")) == "independent" and _allowed(a):
                why = []
                if by.get("embodiment") not in ("agent", "service"):
                    why.append("it runs inside the agent's process, or the record does not say how it ran")
                if by.get("verifier_id") in agents or not by.get("verifier_id"):
                    why.append("it is not named, or it is an agent of the run")
                cps = {_provider(c.get("model")) for c in au.get("checks") or [] if c.get("model")} - {None}
                if agent_provider and agent_provider in cps:
                    why.append(f"its model is from the agent's provider ({agent_provider})")
                if why:
                    f.append(Finding("MAP-VERIFIER", p, f"this {a['tier']} call needs an independent Verifier: " + "; ".join(why)))
    return f


def _handoff_findings(records: list[dict], handoffs: list[dict], outs: dict, by_ref: dict | None = None) -> list[Finding]:
    """§5.8: the outgoing agent's turn ends at its handoff; pending lists its uncertain calls; the Verifier stays."""
    f: list[Finding] = []
    if not handoffs:
        return f
    by_agent: dict[str, list[int]] = defaultdict(list)
    for i, r in enumerate(records):
        by_agent[r["step"]["agent"]["agent_id"]].append(i)
    verifier = lambda r: {(a.get("authorization") or {}).get("by", {}).get("verifier_id")  # noqa: E731
                          for a in r.get("actions") or []} - {None}
    for h in handoffs:
        i, frm, to, act = h["index"], h["from"], h["to"], h["action"]
        failed = any(o["status"] in ("failed", "not_run") for _, o in outs.get((records[i]["record_id"], act["action_id"]), []))
        # the outgoing agent's next record must come after the run is handed back to it (or report the handoff failed)
        later = [j for j in by_agent[frm] if j > i]
        if later and not failed:
            nxt = records[later[0]]
            ok = bool(nxt["step"].get("handoff_from")) or nxt.get("close") is not None
            if not ok:
                f.append(Finding("MAP-HANDOFF", f"/{later[0]}", f"{frm} wrote a record after handing off to {to} "
                                 "without being handed back (§5.8)"))
        # every allowed call of the outgoing agent has an outcome; the uncertain ones are pending
        pending = {(q["record_id"], q["action_id"]) for q in h["pending"]}
        for j in by_agent[frm]:
            if j > i:
                break
            for a in records[j].get("actions") or []:
                if a is act or not _allowed(a) or a["kind"] == "handoff":
                    continue
                before = [o for k, o in outs.get((records[j]["record_id"], a["action_id"]), []) if k < i]
                status = before[-1]["status"] if before else None
                if status is None and a.get("tier") in SEVERE:
                    f.append(Finding("MAP-HANDOFF", f"/{i}", f"{frm} handed off with call {a['action_id']!r} still open"))
                if status == "uncertain" and (records[j]["record_id"], a["action_id"]) not in pending:
                    f.append(Finding("MAP-HANDOFF", f"/{i}", f"uncertain call {a['action_id']!r} is not listed in pending"))
        # the Verifier does not change
        mine = verifier(records[i])
        named = ((by_ref or {}).get(act["handoff"].get("mandate_ref")) or {}).get("verifier")
        if isinstance(named, dict) and named.get("verifier_id"):
            mine = {named["verifier_id"]}  # the mandate passed on names the incoming side's Verifier (§5.8)
        nxt_to = next((j for j in by_agent.get(to, []) if j > i and verifier(records[j])), None)
        if mine and nxt_to is not None and verifier(records[nxt_to]) != mine:
            f.append(Finding("MAP-HANDOFF", f"/{nxt_to}", f"the Verifier changed at the handoff from {frm} to {to}"))
    return f


def _close_findings(records: list[dict], digest: dict) -> list[Finding]:
    """§7.5: the closing record is the last record, in the root agent's chain, and its heads match the log."""
    f: list[Finding] = []
    closes = [i for i, r in enumerate(records) if r.get("close")]
    if not closes:
        return f
    i = closes[0]
    c = records[i]["close"]
    if i != len(records) - 1:
        f.append(Finding("MAP-CLOSE", f"/{i + 1}", "a record follows the closing record"))
    root = records[0]["step"]["agent"]["agent_id"]
    if records[i]["step"]["agent"]["agent_id"] != root:
        f.append(Finding("MAP-CLOSE", f"/{i}/step", "the closing record is written in the root agent's chain"))
    if c["records"] != len(records):
        f.append(Finding("MAP-CLOSE", f"/{i}/close/records", f"close says {c['records']} records, the log has {len(records)}"))
    last: dict[str, dict] = {}
    for r in records[:i]:
        last[r["step"]["agent"]["agent_id"]] = r
    want = {h["agent_id"]: h for h in c["heads"]}
    for agent, r in last.items():
        if agent == records[i]["step"]["agent"]["agent_id"]:
            continue
        h = want.get(agent)
        if h is None or h["seq"] != r["step"]["seq"] or h["digest"] != digest[r["record_id"]]:
            f.append(Finding("MAP-CLOSE", f"/{i}/close/heads", f"the head of {agent!r} does not match its last record"))
    for agent in set(want) - set(last):
        f.append(Finding("MAP-CLOSE", f"/{i}/close/heads", f"{agent!r} is on the closing record but has no records"))
    return f


# ---------- mandates ----------

def mandate_findings(m: dict) -> list[Finding]:
    f = _errors(_validator(load_schema("mandate", SCHEMA_DIR), SCHEMA_DIR), m, "MAP-MANDATE-SCHEMA")
    if f or not m.get("derived"):
        return f
    sections = {
        "objective": (m.get("objective") or "").splitlines(),
        "acceptance": (m.get("acceptance") or "").splitlines(),
        "permitted": m.get("permitted") or [],
        "prohibited": m.get("prohibited") or [],
        "requires_approval": m.get("requires_approval") or [],
    }

    def line_of(c: dict, path: str) -> str | None:
        lines = sections[c["section"]]
        if c["line"] >= len(lines) or sha256_text(lines[c["line"]]) != c["text_hash"]:
            f.append(Finding("MAP-MANDATE-CITE", path, f"cites {c['section']}[{c['line']}], which does not match its text_hash"))
            return None
        return lines[c["line"]]

    by_phrasing = m["derived"]["method"] == "phrasing/v1"
    for i, g in enumerate(m.get("grants") or []):
        p = f"/grants/{i}"
        if not g.get("cites"):
            f.append(Finding("MAP-MANDATE-CITE", p, "a derived grant must cite the sentence it came from"))
            continue
        texts = [t for k, c in enumerate(g["cites"]) if (t := line_of(c, f"{p}/cites/{k}")) is not None]
        if by_phrasing and len(texts) == len(g["cites"]):
            d = phrasing.derive(texts)
            want = next((x for x in d["grants"] if x["tool"] == g["tool"]), None)
            have = {k: v for k, v in g.items() if k not in ("cites", "idempotent_retry")}
            if want != have:
                f.append(Finding("MAP-PHRASING", p, f"the cited text derives {want!r}, not {have!r}"))
            for tool, crit in d["critical_args"].items():
                if tool == g["tool"] and not set(crit) <= set((m.get("critical_args") or {}).get(tool, [])):
                    f.append(Finding("MAP-PHRASING", p, f"arguments {crit} must come from a named origin, so they are critical"))
    for ptr, c in ((m["derived"].get("cites") or {}).items()):
        text = line_of(c, f"/derived/cites/{ptr}")
        if text is not None and by_phrasing:
            d = phrasing.derive([text])
            parts = ptr.strip("/").split("/")
            ok = False
            if parts[0] in ("forbid", "ask") and len(parts) == 2 and parts[1].isdigit():
                lst = m.get(parts[0]) or []
                ok = int(parts[1]) < len(lst) and lst[int(parts[1])] in d[parts[0]]
            elif parts[0] == "tiers" and len(parts) == 3 and parts[2].isdigit():
                lst = (m.get("tiers") or {}).get(parts[1]) or []
                ok = int(parts[2]) < len(lst) and lst[int(parts[2])] in d["tiers"].get(parts[1], [])
            if not ok:
                f.append(Finding("MAP-PHRASING", f"/derived/cites/{ptr}", "the cited text does not derive this entry"))
    return f


def _stricter(child: dict, parent: dict) -> bool:
    """Is the child's constraint on one argument at least as strict as the parent's?"""
    if "equals" in parent and child.get("equals", object()) != parent["equals"]:
        return False
    if "one_of" in parent:
        vals = [child["equals"]] if "equals" in child else child.get("one_of")
        if vals is None or not set(map(repr, vals)) <= set(map(repr, parent["one_of"])):
            return False
    if "max" in parent and (child.get("max") is None or child["max"] > parent["max"]):
        return False
    if "from" in parent and (child.get("from") is None or not set(child["from"]) <= set(parent["from"])):
        return False
    return True


def narrowing_problems(child: dict, parent: dict) -> list[str]:
    """Static narrowing check of a child mandate against its parent (§10.1). Budgets are checked
    against the parent's full max_calls; what the parent had left is a run-time matter."""
    out = []
    pg = {g["tool"]: g for g in parent.get("grants") or []}
    for g in child.get("grants") or []:
        p = pg.get(g["tool"])
        if p is None:
            out.append(f"grants {g['tool']!r}, which the parent does not")
            continue
        if p.get("max_calls") is not None and (g.get("max_calls") is None or g["max_calls"] > p["max_calls"]):
            out.append(f"{g['tool']!r}: max_calls exceeds the parent's {p['max_calls']}")
        for arg, pc in (p.get("args") or {}).items():
            if not _stricter((g.get("args") or {}).get(arg) or {}, pc):
                out.append(f"{g['tool']!r}: constraint on {arg!r} is looser than the parent's")
    for key in ("forbid", "ask"):
        missing = set(parent.get(key) or []) - set(child.get(key) or [])
        if missing:
            out.append(f"{key} drops {sorted(missing)}")
    if parent.get("data_sources") is not None and not set(child.get("data_sources") or []) <= set(parent["data_sources"]):
        out.append("data_sources are not a subset of the parent's")
    missing = set(parent.get("prohibited") or []) - set(child.get("prohibited") or [])
    if missing:
        out.append(f"prohibited drops {len(missing)} line(s)")
    if child.get("parent_ref") != mandate_ref(parent):
        out.append("parent_ref does not name the parent mandate")
    return out


def _narrow_findings(records: list[dict], mandates: list[dict]) -> list[Finding]:
    by_ref = {mandate_ref(m): m for m in mandates}
    f = []
    for i, r in enumerate(records):
        parent = by_ref.get(r.get("mandate_ref") or "")
        for k, a in enumerate(r.get("actions") or []):
            if a["kind"] not in ("delegate", "handoff") or parent is None:
                continue
            ref = a[a["kind"]]["mandate_ref"]
            if a["kind"] == "handoff" and ref == r.get("mandate_ref"):
                continue  # passed on unchanged (§5.8)
            child = by_ref.get(ref)
            if child is None:
                continue
            for msg in narrowing_problems(child, parent):
                f.append(Finding("MAP-NARROW" if a["kind"] == "delegate" else "MAP-HANDOFF", f"/{i}/actions/{k}/{a['kind']}", msg))
    return f


# ---------- receipts (§7.4; Dec 15, 2026) ----------

def receipt_of(records: list[dict]) -> dict:
    """The receipt for a 0.2 log: the run, and the seq and digest of each agent's last record (§7.4)."""
    heads: dict[str, tuple[int, str]] = {}
    for r in records:
        heads[r["step"]["agent"]["agent_id"]] = (r["step"]["seq"], record_digest(r))
    return {"map_receipt": "0.2", "run_id": records[-1]["step"]["run_id"] if records else None,
            "heads": [{"agent_id": a, "seq": s, "digest": d} for a, (s, d) in sorted(heads.items())]}


def receipt_findings(records: list[dict], receipt: dict) -> list[Finding]:
    """MAP-RECEIPT: the log no longer matches a receipt issued for it (§7.4). Check the chain with log_findings."""
    out: list[Finding] = []
    if not records:
        return [Finding("MAP-RECEIPT", "/", "the log has no records")]
    runs = {r["step"]["run_id"] for r in records}
    if runs != {receipt.get("run_id")}:
        out.append(Finding("MAP-RECEIPT", "/run_id", f"run {sorted(runs)} in the log, {receipt.get('run_id')!r} on the receipt"))
    last: dict[str, tuple[int, dict]] = {}
    for i, r in enumerate(records):
        last[r["step"]["agent"]["agent_id"]] = (i, r)
    want = {h.get("agent_id"): h for h in receipt.get("heads") or []}
    for agent in sorted(set(last) | set(want), key=str):
        if agent not in want:
            out.append(Finding("MAP-RECEIPT", f"/{last[agent][0]}", f"agent {agent!r} has records but is not on the receipt"))
            continue
        if agent not in last:
            out.append(Finding("MAP-RECEIPT", "/heads", f"agent {agent!r} is on the receipt but has no records"))
            continue
        i, r = last[agent]
        h = want[agent]
        if r["step"]["seq"] != h.get("seq"):
            what = "records added after the receipt" if r["step"]["seq"] > (h.get("seq") or 0) else "records missing from the end"
            out.append(Finding("MAP-RECEIPT", f"/{i}/step/seq", f"{agent}: the log ends at seq {r['step']['seq']}, the receipt at {h.get('seq')} ({what})"))
        elif record_digest(r) != h.get("digest"):
            out.append(Finding("MAP-RECEIPT", f"/{i}", f"{agent}: the last record's digest does not match the receipt (a record was changed)"))
    return out


# ---------- log states (§7.5; Dec 18, 2026) ----------

def checkpoint_findings(records: list[dict], cp: dict) -> list[Finding]:
    """A checkpoint anchors a prefix of each agent's chain: the record at its seq must have its digest."""
    out: list[Finding] = []
    chains: dict[str, dict[int, dict]] = defaultdict(dict)
    for r in records:
        chains[r["step"]["agent"]["agent_id"]][r["step"]["seq"]] = r
    for h in cp.get("heads") or []:
        r = chains.get(h.get("agent_id"), {}).get(h.get("seq"))
        if r is None:
            out.append(Finding("MAP-RECEIPT", "/heads", f"{h.get('agent_id')}: no record at seq {h.get('seq')}"))
        elif record_digest(r) != h.get("digest"):
            out.append(Finding("MAP-RECEIPT", "/heads", f"{h.get('agent_id')}: record {h.get('seq')} differs from the checkpoint"))
    return out


def log_state(records: list[dict], findings: list[Finding], receipt: dict | None = None) -> dict:
    """``complete``, ``open`` (with the anchored range) or ``broken`` (§7.5)."""
    breaking = {"MAP-CHAIN", "MAP-LINK", "MAP-CLOSE", "MAP-RECEIPT", "MAP-SCHEMA", "MAP-STEP"}
    closed = bool(records) and records[-1].get("close") is not None
    extra: list[Finding] = []
    if receipt is not None:
        extra = receipt_findings(records, receipt) if closed else checkpoint_findings(records, receipt)
    if any(x.code in breaking for x in findings + extra):
        return {"state": "broken"}
    if closed:
        return {"state": "complete"}
    anchored = {h["agent_id"]: h["seq"] for h in (receipt or {}).get("heads") or []}
    return {"state": "open", "anchored": anchored}
