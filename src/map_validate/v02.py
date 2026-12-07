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
from .checks import Finding, _errors, _validator, load_schema
from .digest import jcs, sha256_text

VERSION = "0.2"
SCHEMA_DIR = "draft"  # schemas/draft/ until 0.2 is released
SEVERE = ("consequential", "irreversible")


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


# ---------- helpers ----------

def _allowed(action: dict) -> bool:
    """May this call run? Its decision is allow, or an ask/escalate was resolved as allow."""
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

    if actions and not rec.get("mandate_ref"):
        f.append(Finding("MAP-ACTION-MANDATE", "/mandate_ref", "a record with calls must name its mandate"))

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
        f += _decision_findings(act, p)
        if (act["authorization"].get("decision") == "allow"):
            for j, a in enumerate(act.get("arguments") or []):
                if a["critical"] and a["argument_id"] not in passing:
                    f.append(Finding("MAP-PROVENANCE", f"{p}/arguments/{j}",
                                     f"critical argument {a['name']!r} of an allowed call has no passing authority edge"))

    for i, o in enumerate(outcomes):
        if o["of"]["record_id"] == rec["record_id"]:
            f.append(Finding("MAP-OUTCOME-SELF", f"/outcomes/{i}/of", "an outcome cannot be in its call's record"))
    return f


def _decision_findings(act: dict, p: str) -> list[Finding]:
    a = act["authorization"]
    gate, dec = a["gate"]["decision"], a["decision"]
    verdict = (a.get("verifier") or {}).get("verdict")
    out = []

    def bad(msg: str) -> None:
        out.append(Finding("MAP-DECISION", f"{p}/authorization", msg))

    if dec != "block":
        if gate == "block":
            bad("the gate blocked, so the decision must be block")
        if verdict == "prohibited":
            bad("the Verifier found the call prohibited, so the decision must be block")
        if not a["mandate_authenticated"] and act["tier"] in SEVERE:
            bad(f"an unauthenticated mandate cannot allow this {act['tier']} call")
    if dec == "allow" and gate in ("ask", "escalate"):
        bad(f"the gate said {gate}; the call waits for a resolution")
    if dec == "allow" and act["tier"] in SEVERE and gate != "allow":
        bad(f"this {act['tier']} call needs the gate's allow")
    if "resolution" in a and dec not in ("ask", "escalate"):
        bad("only an ask or escalate is resolved")
    return out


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

    # outcomes: (call record_id, action_id) -> list of (record index, outcome)
    outs: dict[tuple[str, str], list[tuple[int, dict]]] = defaultdict(list)
    superseded: set[tuple[str, str, str]] = set()  # (call rid, action_id, record holding the old outcome)
    calls: dict[tuple[str, str], tuple[int, dict]] = {}
    for i, r in enumerate(records):
        for a in r.get("actions") or []:
            calls[(r["record_id"], a["action_id"])] = (i, a)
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
                    f.append(Finding("MAP-OUTCOME-OF", f"/{i}{p}", "an outcome is written by the agent that made the call"))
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

    for (rid, aid), (i, a) in calls.items():
        if a.get("retry_of"):
            ref = a["retry_of"]
            call(resolve(ref, i, "/retry_of"), ref, i, "/retry_of")
            cur = current((ref["record_id"], ref["action_id"]))
            if not cur or cur[-1]["status"] not in ("uncertain", "failed"):
                f.append(Finding("MAP-RETRY", f"/{i}", f"call {aid!r} retries a call whose outcome is not uncertain or failed"))
        if complete and _allowed(a) and a["tier"] in SEVERE and not current((rid, aid)):
            f.append(Finding("MAP-OUTCOME-MISSING", f"/{i}", f"allowed {a['tier']} call {aid!r} has no outcome"))

    f += _narrow_findings(records, list(mandates))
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
            if a["kind"] != "delegate" or parent is None:
                continue
            child = by_ref.get(a["delegate"]["mandate_ref"])
            if child is None:
                continue
            for msg in narrowing_problems(child, parent):
                f.append(Finding("MAP-NARROW", f"/{i}/actions/{k}/delegate", msg))
    return f
