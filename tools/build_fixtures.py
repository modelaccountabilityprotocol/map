"""Regenerate fixtures/0.1 from the scenarios below.

Golden records are built from real text so every hash, offset and rollup is
computed, not typed by hand. Invalid fixtures are single mutations of a golden
record, each paired with the finding code it must produce
(fixtures/0.1/invalid/expected.json).

    python tools/build_fixtures.py
"""
from __future__ import annotations

import copy
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from map_validate import alloc, spur  # noqa: E402
from map_validate.digest import record_digest, sha256_text  # noqa: E402

OUT = ROOT / "fixtures" / "0.1"
ISSUED = "2026-10-14T18:04:11Z"
RETRIEVED = "2026-10-14T18:04:07Z"


def build(output: str, sentences: list[str], claims: list[dict], sources: list[dict],
          chunks: list[dict], evidence: list[dict], *, record_id: str,
          granularity: str = "sentence", context: dict | None = None, **extra) -> dict:
    """sentences: substrings of output, in order. claims: {id, sentence (index), text, type}."""
    segs, pos = [], 0
    for i, s in enumerate(sentences):
        start = output.index(s, pos)
        end = start + len(s)
        pos = end
        segs.append({"segment_id": f"s{i + 1}", "output_element_id": "msg_1.p1",
                     "start": start, "end": end, "excerpt_hash": sha256_text(s),
                     "claim_ids": [c["id"] for c in claims if c["sentence"] == i],
                     "support": 0, "unsupported_fraction": 0, "contested_fraction": 0})
    cl = []
    for c in claims:
        seg = segs[c["sentence"]]
        cl.append({"claim_id": c["id"], "type": c.get("type", "factual"), "text": c["text"],
                   "claim_hash": sha256_text(c["text"]),
                   "anchors": [{"segment_id": seg["segment_id"], "start": seg["start"], "end": seg["end"]}],
                   "support": 0, "unattributed": 1, "contested": False})
    ch = [{"chunk_id": c["id"], "source_id": c["source"], "content_hash": sha256_text(c["text"]),
           "locator": {"start_char": c["at"], "end_char": c["at"] + len(c["text"])},
           "chars": len(c["text"]), "text": c["text"]} for c in chunks]
    ev = [{"claim_id": e[0], "chunk_id": e[1], "stance": e[2], "entailment": e[3],
           "contribution": 0, "method": "baseline-nli/0.1", **(e[4] if len(e) > 4 else {})}
          for e in evidence]
    rec = {
        "map_version": "0.1", "record_id": record_id, "issued_at": ISSUED,
        "granularity": granularity, "allocation_method": alloc.METHOD,
        "model": {"provider": "anthropic", "id": "claude-sonnet-4-5-20250929",
                  "id_scheme": "provider", "mpid": None},
        **({"context": context} if context else {}),
        "output": {"output_ref": "resp_7f3a#content[0]", "content_hash": sha256_text(output),
                   "chars": len(output)},
        "segments": segs, "claims": cl, "sources": sources, "chunks": ch, "evidence": ev,
        "rollup": {}, "trust_refs": [],
        "attestation": {"issuer": "self", "scorer": {"name": "map-baseline", "version": "0.1.0"}},
        **extra,
    }
    return alloc.compute(rec)


def src(sid, url, publisher, title, license_=None):
    s = {"source_id": sid, "content_url": url, "title": title, "retrieved_at": RETRIEVED,
         "tier": "retrieved", "rights": {"publisher": publisher},
         "locators": [{"type": "url_citation", "url": url, "title": title}]}
    if license_:
        s["rights"]["license"] = license_
    return s


CTX = {"session_id": "sess_01JB8X0001", "turn_id": "turn_0007", "output_id": "out_0007"}
SRC2_URL = "https://wire.example.org/acme/gewinn-übersicht"  # an IRI: the SPUR view must encode it

# --- 1. sentence-level, all stances the baseline emits -----------------------
OUT1 = ("Here is what the filings say. Acme's third-quarter revenue grew 14% year over year. "
        "The growth was driven mainly by enterprise renewals. "
        "Acme also plans to open a second factory in Ohio next year.")
S1 = ["Here is what the filings say.",
      "Acme's third-quarter revenue grew 14% year over year.",
      "The growth was driven mainly by enterprise renewals.",
      "Acme also plans to open a second factory in Ohio next year."]
CH1 = [
    {"id": "ch1", "source": "src1", "at": 1200,
     "text": "Revenue for the third quarter rose 14 percent from a year earlier on a constant-currency basis."},
    {"id": "ch2", "source": "src2", "at": 310,
     "text": "Acme reported quarterly revenue up 14% versus the prior-year period."},
    {"id": "ch3", "source": "src2", "at": 902,
     "text": "Executives attributed most of the gain to new consumer subscriptions rather than enterprise contracts."},
    {"id": "ch4", "source": "src1", "at": 2210,
     "text": "The company did not comment on manufacturing capacity."},
]
sentence = build(
    OUT1, S1,
    claims=[{"id": "c1", "sentence": 1, "type": "numeric",
             "text": "Acme's third-quarter revenue grew 14% year over year."},
            {"id": "c2", "sentence": 2, "type": "causal",
             "text": "The growth was driven mainly by enterprise renewals."},
            {"id": "c3", "sentence": 3, "type": "factual",
             "text": "Acme also plans to open a second factory in Ohio next year."}],
    sources=[{**src("src1", "https://news.example.com/acme-q3", "Example News", "Acme Q3 results",
                    "LicenseRef-example-news-ai-terms"),
              "bindings": {"ct": {"content_telemetry_id": "6f1c2a9e-3b7d-4e21-9c55-2d8f0a4b7e13"}}},
             src("src2", SRC2_URL, "Example Wire", "Acme earnings call")],
    chunks=CH1,
    evidence=[("c1", "ch1", "qualifies", 0.88, {"usage": "paraphrase", "citation_ref": "evt_cited_0001",
               "note": "source states constant-currency growth; the claim omits the qualifier"}),
              ("c1", "ch2", "supports", 0.93, {"usage": "paraphrase", "citation_ref": "evt_cited_0002"}),
              ("c2", "ch3", "refutes", 0.81, {"citation_ref": "evt_cited_0003"}),
              ("c2", "ch1", "insufficient", 0.12),
              ("c3", "ch4", "insufficient", 0.20)],
    record_id="01JB8XQF3K7R9N2VYD4M5TZC8W", context=CTX, bindings={"ct": {"privacy_level": "full"}})

# --- 2. response-level ------------------------------------------------------
OUT2 = "The Eiffel Tower is about 330 metres tall."
response = build(
    OUT2, [OUT2],
    claims=[{"id": "c1", "sentence": 0, "type": "numeric", "text": OUT2}],
    sources=[src("src1", "https://encyclopedia.example.net/eiffel", "Example Encyclopedia",
                 "Eiffel Tower", "CC-BY-SA-4.0")],
    chunks=[{"id": "ch1", "source": "src1", "at": 0,
             "text": "The tower is 330 metres (1,083 ft) tall, about the same height as an 81-storey building."}],
    evidence=[("c1", "ch1", "supports", 0.95)],
    record_id="01JB8XQF3K7R9N2VYD4M5TZC8X", granularity="response")

# --- 3. syndicated wire copy: same chunk hash from two publishers ------------
OUT3 = "The central bank held its policy rate at 4.25%. Analysts expect a cut in December."
WIRE = "The central bank left its benchmark rate unchanged at 4.25 percent on Tuesday."
syndicated = build(
    OUT3, ["The central bank held its policy rate at 4.25%.", "Analysts expect a cut in December."],
    claims=[{"id": "c1", "sentence": 0, "type": "numeric",
             "text": "The central bank held its policy rate at 4.25%."},
            {"id": "c2", "sentence": 1, "text": "Analysts expect a cut in December."}],
    sources=[src("src1", "https://wire.example.org/rates", "Example Wire", "Rates held"),
             src("src2", "https://daily.example.com/business/rates", "Example Daily", "Rates held (wire)"),
             src("src3", "https://markets.example.io/outlook", "Example Markets", "Rate outlook")],
    chunks=[{"id": "ch1", "source": "src1", "at": 0, "text": WIRE},
            {"id": "ch2", "source": "src2", "at": 512, "text": WIRE},
            {"id": "ch3", "source": "src3", "at": 80,
             "text": "Most economists surveyed now see the first cut coming at the December meeting."}],
    evidence=[("c1", "ch1", "supports", 0.94), ("c1", "ch2", "supports", 0.94),
              ("c2", "ch3", "supports", 0.86)],
    record_id="01JB8XQF3K7R9N2VYD4M5TZC8Y")

# --- 4. redacted form of #1 -------------------------------------------------
redacted = copy.deepcopy(sentence)
redacted["record_id"] = "01JB8XQF3K7R9N2VYD4M5TZC8Z"
redacted["redacted"] = True
redacted["bindings"] = {"ct": {"privacy_level": "minimal"}}
for c in redacted["claims"]:
    c.pop("text")
for c in redacted["chunks"]:
    c.pop("text")

VALID = {"sentence-level.json": sentence, "response-level.json": response,
         "syndicated-dedup.json": syndicated, "redacted.json": redacted}

seg2 = sentence["segments"][1]
CLAIM_REF = {"type": "map_claim_ref", "map_version": "0.1",
             "start_index": seg2["start"], "end_index": seg2["end"], "segment_id": seg2["segment_id"],
             "claim_ids": seg2["claim_ids"], "support": seg2["support"],
             "unsupported": seg2["unsupported_fraction"] > 0, "contested": seg2["contested_fraction"] > 0,
             "record_uri": f"https://records.example.com/r/{sentence['record_id']}"}
CT_EVIDENCE = {"scheme": spur.CT_EVIDENCE_SCHEME,
               "ref": f"https://records.example.com/r/{sentence['record_id']}",
               "digest": record_digest(sentence)}


# --- invalid: one mutation each ---------------------------------------------
def mut(fn):
    r = copy.deepcopy(sentence)
    fn(r)
    return r


def _set(path, value):
    def f(r):
        o = r
        for k in path[:-1]:
            o = o[k]
        o[path[-1]] = value
    return f


INVALID = {
    "schema-mpid-not-null.json": ("MAP-SCHEMA", mut(_set(["model", "mpid"], "mpid:1:0042:x"))),
    "schema-trust-refs-nonempty.json": ("MAP-SCHEMA", mut(_set(["trust_refs"], ["https://t.example/c/1"]))),
    "schema-bad-stance.json": ("MAP-SCHEMA", mut(_set(["evidence", 0, "stance"], "agrees"))),
    "schema-bad-hash-form.json": ("MAP-SCHEMA", mut(_set(["chunks", 0, "content_hash"], "9f2c"))),
    "schema-response-two-segments.json": ("MAP-SCHEMA", mut(_set(["granularity"], "response"))),
    "schema-redacted-with-text.json": ("MAP-SCHEMA", mut(_set(["redacted"], True))),
    "version-unknown.json": ("MAP-VERSION", mut(_set(["map_version"], "9.9"))),
    "dup-claim-id.json": ("MAP-ID-DUP", mut(lambda r: r["claims"].append(copy.deepcopy(r["claims"][0])))),
    "dangling-chunk.json": ("MAP-REF-DANGLING", mut(_set(["evidence", 0, "chunk_id"], "ch99"))),
    "offset-anchor-outside-segment.json": ("MAP-OFFSET", mut(_set(["claims", 0, "anchors", 0, "end"], 999))),
    "segment-claims-mismatch.json": ("MAP-SEGMENT-CLAIMS", mut(_set(["segments", 1, "claim_ids"], []))),
    "hash-chunk-mismatch.json": ("MAP-HASH", mut(_set(["chunks", 0, "text"], "Revenue rose 41 percent."))),
    "alloc-refutes-with-contribution.json": ("MAP-ALLOC-NONSUPPORT", mut(_set(["evidence", 2, "contribution"], 0.3))),
    "alloc-sum-over-one.json": ("MAP-ALLOC-SUM", mut(_set(["evidence", 1, "contribution"], 0.95))),
    "rollup-wrong.json": ("MAP-ROLLUP", mut(_set(["rollup", "support"], 0.99))),
    "schema-bad-usage.json": ("MAP-SCHEMA", mut(_set(["evidence", 0, "usage"], "verbatim"))),
    "schema-ct-field-in-core.json": ("MAP-SCHEMA", mut(_set(["sources", 0, "content_telemetry_id"],
                                                            "6f1c2a9e-3b7d-4e21-9c55-2d8f0a4b7e13"))),
    "binding-ct-bad-uuid.json": ("MAP-BINDING", mut(_set(["sources", 0, "bindings", "ct", "content_telemetry_id"],
                                                         "not-a-uuid"))),
    "ct-privacy-minimal-unredacted.json": ("MAP-CT-PRIVACY", mut(_set(["bindings", "ct", "privacy_level"], "minimal"))),
}


# --- events: the session behind the sentence-level record ---------------------
def ev(event_id, type_, ts, **kw):
    e = {"map_version": "0.1", "event_id": event_id, "type": type_,
         "timestamp": f"2026-10-14T18:04:{ts:02d}Z", "session_id": CTX["session_id"]}
    if type_ not in ("content_retrieved",) and "turn_id" not in kw:
        e["turn_id"] = CTX["turn_id"]
    e.update(kw)
    return e


def _seg(i):
    return sentence["segments"][i]


SRC1 = sentence["sources"][0]
SRC1_RIGHTS = {"license_ref": "lic_example_news_2026_q4", "terms_ref": "https://news.example.com/ai-terms/v3"}
ingest = []
for c in sentence["chunks"]:
    url = SRC1["content_url"] if c["source_id"] == "src1" else SRC2_URL
    ingest.append(ev(f"evt_ingest_{c['chunk_id']}", "content_ingested", 8, content_url=url,
                     **({"rights": SRC1_RIGHTS} if c["source_id"] == "src1" else {}),
                     data={"scope": "turn", "tier": "retrieved", "chunk_id": c["chunk_id"],
                           "content_hash": c["content_hash"], "chars": c["chars"], "cached": False,
                           "provenance": "agent_fetched", "media_type": "text"}))
EVENTS = [
    ev("evt_turn_start", "turn_started", 5,
       turn={"privacy_level": "full", "query_text": "How did Acme do in Q3, and what's next?",
             "query_intent": "question"}),
    ev("evt_retrieve_src1", "content_retrieved", 6, observer="agent", content_url=SRC1["content_url"],
       rights=SRC1_RIGHTS, bindings={"ct": {"content_telemetry_id": "6f1c2a9e-3b7d-4e21-9c55-2d8f0a4b7e13"}},
       data={"media_type": "text", "content_depth": "full"}),
    ev("evt_retrieve_src2", "content_retrieved", 7, observer="agent", content_url=SRC2_URL,
       data={"media_type": "text"}),
    *ingest,
    # user-uploaded notes: scored by MAP, but no content owner for CT to report to
    ev("evt_ingest_upload", "content_ingested", 8, content_id="upload:analyst-notes.txt",
       data={"scope": "turn", "tier": "user", "chars": 412}),
    ev("evt_cited_0001", "content_cited", 10, output_id=CTX["output_id"], output_element_id="msg_1.p1",
       content_url=SRC1["content_url"],
       data={"usage": "paraphrase", "position": "primary", "chunk_id": "ch1",
             "content_hash": sentence["chunks"][0]["content_hash"], "excerpt_hash": _seg(1)["excerpt_hash"],
             "excerpt_chars": _seg(1)["end"] - _seg(1)["start"]}),
    ev("evt_cited_0002", "content_cited", 10, output_id=CTX["output_id"], output_element_id="msg_1.p1",
       content_url=SRC2_URL,
       data={"usage": "quote", "position": "supporting", "chunk_id": "ch2",
             "content_hash": sentence["chunks"][1]["content_hash"], "excerpt_hash": _seg(1)["excerpt_hash"]}),
    ev("evt_cited_0003", "content_cited", 10, output_id=CTX["output_id"], output_element_id="msg_1.p1",
       content_url=SRC2_URL,
       data={"usage": "paraphrase", "position": "supporting", "chunk_id": "ch3",
             "content_hash": sentence["chunks"][2]["content_hash"], "excerpt_hash": _seg(2)["excerpt_hash"]}),
    ev("evt_turn_done", "turn_completed", 11, model=sentence["model"],
       turn={"privacy_level": "full", "response_text": OUT1, "response_tokens": 44,
             "response_mode": "standard"}),
    ev("evt_present_0001", "content_presented", 11, output_id=CTX["output_id"], content_url=SRC1["content_url"],
       citation_ref="evt_cited_0001", data={"presentation_kind": "source_reference", "presentation_type": "link"}),
    ev("evt_present_0002", "content_presented", 11, output_id=CTX["output_id"], content_url=SRC2_URL,
       citation_ref="evt_cited_0002", data={"presentation_kind": "source_reference", "presentation_type": "link"}),
    ev("evt_engage_0001", "content_engaged", 30, content_url=SRC1["content_url"],
       presentation_ref="evt_present_0001", data={"engagement_type": "link_click"}),
]


def emut(fn):
    es = copy.deepcopy(EVENTS)
    fn(es)
    return es


def _drop(i, key):
    return lambda es: es[i].pop(key)


INVALID_EVENTS = {
    "dangling-presentation-ref.jsonl": ("MAP-REF-DANGLING",
                                        emut(lambda es: es[-1].update(presentation_ref="evt_present_9999"))),
    "presentation-ref-wrong-type.jsonl": ("MAP-REF-DANGLING",
                                          emut(lambda es: es[-1].update(presentation_ref="evt_cited_0001"))),
    "dup-event-id.jsonl": ("MAP-ID-DUP", emut(lambda es: es.append(copy.deepcopy(es[1])))),
    "retrieved-no-observer.jsonl": ("MAP-SCHEMA", emut(_drop(1, "observer"))),
    "ingested-no-scope.jsonl": ("MAP-SCHEMA", emut(lambda es: es[3]["data"].pop("scope"))),
    "cited-no-content.jsonl": ("MAP-SCHEMA", emut(_drop(9, "content_url"))),
    "bad-usage.jsonl": ("MAP-SCHEMA", emut(lambda es: es[9]["data"].update(usage="direct_quote"))),
    "measurement-no-record.jsonl": ("MAP-SCHEMA", emut(lambda es: es.append(
        ev("evt_scored", "output_scored", 40, observer="scorer", output_id=CTX["output_id"],
           data={"granularity": "sentence", "allocation_method": alloc.METHOD, **sentence["rollup"]})))),
    "lifecycle-with-record.jsonl": ("MAP-SCHEMA", emut(lambda es: es[9].update(
        record={"record_id": sentence["record_id"], "ref": "https://records.example.com/r/x",
                "digest": record_digest(sentence)}))),
    "provenance-cached-mismatch.jsonl": ("MAP-SCHEMA", emut(lambda es: es[3]["data"].update(cached=True))),
    "presented-other-content.jsonl": ("MAP-REF-CONTENT", emut(lambda es: es[12].update(content_url=SRC2_URL))),
    "binding-ct-bad-uuid.jsonl": ("MAP-BINDING",
                                  emut(lambda es: es[1]["bindings"]["ct"].update(content_telemetry_id="abc"))),
}

VIEW_OPTS = spur.ViewOptions(agent_id="agent.example.com", record_base_url="https://records.example.com/r/")


def dump(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def dump_jsonl(path: Path, events) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(e, ensure_ascii=False) + "\n" for e in events), encoding="utf-8")


def main() -> None:
    for name, rec in VALID.items():
        dump(OUT / "valid" / name, rec)
    dump(OUT / "valid" / "claim-ref.json", CLAIM_REF)
    dump(OUT / "valid" / "ct-evidence-entry.json", CT_EVIDENCE)
    expected = {}
    for name, (code, rec) in INVALID.items():
        dump(OUT / "invalid" / name, rec)
        expected[name] = code
    dump(OUT / "invalid" / "expected.json", expected)

    dump_jsonl(OUT / "events" / "valid" / "session.jsonl", EVENTS)
    expected = {}
    for name, (code, es) in INVALID_EVENTS.items():
        dump_jsonl(OUT / "events" / "invalid" / name, es)
        expected[name] = code
    dump(OUT / "events" / "invalid" / "expected.json", expected)

    view = spur.build_view(EVENTS, [sentence], VIEW_OPTS)
    vdir = OUT / "spur-view"
    outputs = {vdir / "ct" / f"session-{sess['session_id']}.json": sess for sess in view.sessions}
    outputs |= {vdir / "records" / f"{rid}.json": rec for rid, rec in view.records.items()}
    outputs[vdir / "findings.json"] = view.findings()
    for old in set(vdir.rglob("*.json")) - set(outputs):  # stale golden output
        old.unlink()
    for path, obj in outputs.items():
        dump(path, obj)
    print(f"wrote {len(VALID) + 2} valid and {len(INVALID)} invalid records, "
          f"{len(EVENTS)} events, {len(INVALID_EVENTS)} invalid event streams and the SPUR view to {OUT}")


if __name__ == "__main__":
    main()
