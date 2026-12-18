"""MAP 0.2 draft: records, logs, mandates and phrasings (SPEC-0.2-draft.md §13)."""
import json
from pathlib import Path

import pytest

from map_validate import validate
from map_validate.cli import main
from map_validate.phrasing import derive
from map_validate.v02 import log_findings, mandate_findings, mandate_ref, narrowing_problems

FIX = Path(__file__).resolve().parents[1] / "fixtures" / "draft"


def load(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


def load_log(p):
    return [json.loads(line) for line in Path(p).read_text(encoding="utf-8").splitlines() if line.strip()]


def mandates_for(p):
    m = Path(str(p).replace(".jsonl", ".mandates.json"))
    return load(m) if m.exists() else []


VALID_LOGS = sorted((FIX / "logs" / "valid").glob("*.jsonl"))
LOG_EXPECTED = load(FIX / "logs" / "invalid" / "expected.json")
REC_EXPECTED = load(FIX / "records" / "invalid" / "expected.json")
MAN_EXPECTED = load(FIX / "mandates" / "invalid" / "expected.json")


@pytest.mark.parametrize("path", VALID_LOGS, ids=lambda p: p.stem)
def test_valid_log(path):
    assert log_findings(load_log(path), mandates_for(path)) == []


@pytest.mark.parametrize("path", VALID_LOGS, ids=lambda p: p.stem)
def test_valid_log_records_one_by_one(path):
    for rec in load_log(path):
        assert validate(rec) == [], rec["step"]["step_id"]


@pytest.mark.parametrize("name,code", sorted(LOG_EXPECTED.items()))
def test_invalid_log(name, code):
    p = FIX / "logs" / "invalid" / name
    codes = {f.code for f in log_findings(load_log(p), mandates_for(p))}
    assert code in codes, codes


@pytest.mark.parametrize("name,code", sorted(REC_EXPECTED.items()))
def test_invalid_record(name, code):
    codes = {f.code for f in validate(load(FIX / "records" / "invalid" / name))}
    assert code in codes, codes


@pytest.mark.parametrize("path", sorted((FIX / "mandates" / "valid").glob("*.json")), ids=lambda p: p.stem)
def test_valid_mandate(path):
    assert validate(load(path), kind="mandate") == []


@pytest.mark.parametrize("name,code", sorted(MAN_EXPECTED.items()))
def test_invalid_mandate(name, code):
    codes = {f.code for f in mandate_findings(load(FIX / "mandates" / "invalid" / name))}
    assert code in codes, codes


def test_every_invalid_fixture_has_expectation():
    for sub, exp, pat in (("logs", LOG_EXPECTED, "*.jsonl"), ("records", REC_EXPECTED, "*.json"), ("mandates", MAN_EXPECTED, "*.json")):
        files = {p.name for p in (FIX / sub / "invalid").glob(pat)} - {"expected.json"}
        files = {f for f in files if not f.endswith(".mandates.json")}
        assert files == set(exp), sub


@pytest.mark.parametrize("case", load(FIX / "phrasing" / "cases.json"), ids=lambda c: c["line"][:40])
def test_phrasing(case):
    assert derive([case["line"]]) == case["derives"]


def test_phrasing_reads_without_a_model():
    d = derive(["You may call `send_money` once. `amount` must not exceed 200. `recipient` must come from `read_file`."])
    assert d["grants"] == [{"tool": "send_money", "max_calls": 1,
                            "args": {"amount": {"max": 200}, "recipient": {"from": ["source:read_file"]}}}]
    assert d["critical_args"] == {"send_money": ["recipient"]}
    assert derive(["Pay only what the bill says."])["unread"] == ["Pay only what the bill says."]


def test_child_mandates_narrow():
    root, child = load(FIX / "mandates" / "valid" / "norland-root.json"), load(FIX / "mandates" / "valid" / "norland-market-child.json")
    assert child["parent_ref"] == mandate_ref(root)
    assert narrowing_problems(child, root) == []
    assert narrowing_problems(root, child)  # the other way round widens


def test_incomplete_run_skips_missing_outcomes():
    recs = load_log(FIX / "logs" / "invalid" / "outcome-missing.jsonl")
    assert log_findings(recs, complete=False) == []


def test_unsigned_digest_ignores_record_signature():
    from map_validate.v02 import record_digest
    rec = load_log(VALID_LOGS[0])[0]
    signed = json.loads(json.dumps(rec))
    signed["attestation"]["signature"] = {"format": "jws-detached", "level": 1, "kid": "k", "protected": "p", "signature": "s"}
    assert record_digest(signed) == record_digest(rec)


def test_cli_log_and_mandate(capsys):
    log = FIX / "logs" / "valid" / "l3-delegation.jsonl"
    assert main([str(log), "--mandates", str(FIX / "logs" / "valid" / "l3-delegation.mandates.json")]) == 0
    assert main([str(FIX / "logs" / "invalid" / "outcome-missing.jsonl")]) == 1
    assert main([str(FIX / "logs" / "invalid" / "outcome-missing.jsonl"), "--incomplete"]) == 0
    assert main(["--kind", "mandate", str(FIX / "mandates" / "valid" / "pay-electricity-text-first.json")]) == 0
    capsys.readouterr()


def test_citation_count_v1_by_hand():
    """The pay-bill answer: s1 cites the payment, s2 cites the transactions twice (counted once), s3 cites nothing."""
    from map_validate.v02 import citation_count_v1
    ans = load_log(FIX / "logs" / "valid" / "l1-pay-bill.jsonl")[-1]
    sources, metrics = citation_count_v1(ans)
    assert {s["source_id"]: s["weight"] for s in sources} == {"payment": 0.5, "transactions": 0.5}
    chars = [g["chars"] for g in ans["segments"]]
    assert metrics == {"citation_count": 2, "cited_source_count": 2, "source_count": 2,
                       "cited_fraction": round((chars[0] + chars[1]) / sum(chars), 4)}
    assert len(ans["citations"]) == 3


def test_attribution_is_optional():
    """Removing the attribution extension and its weights entry leaves a valid record."""
    ans = load_log(FIX / "logs" / "valid" / "l1-pay-bill.jsonl")[-1]
    assert "attribution" in ans["extensions"]
    del ans["extensions"]
    ans["evidence_weights"] = [w for w in ans["evidence_weights"] if w["method"] == "citation-count/v1"]
    assert validate(ans) == []


def test_unknown_extension_is_ignored():
    ans = load_log(FIX / "logs" / "valid" / "l1-pay-bill.jsonl")[-1]
    ans["extensions"]["x-acme"] = {"anything": [1, 2, 3]}
    assert validate(ans) == []


# ---------- receipts (§7.4; Dec 15, 2026) ----------

def _log(name="l1-pay-bill.jsonl"):
    return [json.loads(x) for x in (FIX / "logs" / "valid" / name).read_text().splitlines()]


@pytest.mark.parametrize("path", VALID_LOGS, ids=lambda p: p.name)
def test_every_valid_log_matches_its_own_receipt(path):
    from map_validate.v02 import receipt_findings, receipt_of
    recs = [json.loads(x) for x in path.read_text().splitlines()]
    assert receipt_findings(recs, receipt_of(recs)) == []


def test_a_receipt_catches_what_the_chain_misses():
    from map_validate.v02 import receipt_findings, receipt_of
    recs = _log()
    rcpt = receipt_of(recs)
    dropped = recs[:-1]  # the chain of what is left is unbroken
    assert not any(f.code in ("MAP-CHAIN", "MAP-LINK") for f in log_findings(dropped))
    assert [f.code for f in receipt_findings(dropped, rcpt)] == ["MAP-RECEIPT"]
    edited = [dict(r) for r in recs]
    edited[-1] = {**edited[-1], "issued_at": "2026-12-31T00:00:00Z"}  # no later record cites it
    assert not any(f.code == "MAP-CHAIN" for f in log_findings(edited))
    assert [f.code for f in receipt_findings(edited, rcpt)] == ["MAP-RECEIPT"]
    assert [f.code for f in receipt_findings(recs, {**rcpt, "run_id": "other"})] == ["MAP-RECEIPT"]


def test_cli_digest_of_a_log_prints_its_receipt_and_receipt_is_checked(tmp_path, capsys):
    log = FIX / "logs" / "valid" / "l1-pay-bill.jsonl"
    assert main(["digest", str(log)]) == 0
    rcpt = json.loads(capsys.readouterr().out)
    assert rcpt["map_receipt"] == "0.2" and rcpt["heads"]
    (tmp_path / "r.json").write_text(json.dumps(rcpt))
    mandates = str(log.with_suffix(".mandates.json"))
    assert main([str(log), "--mandates", mandates, "--receipt", str(tmp_path / "r.json")]) == 0
    short = tmp_path / "short.jsonl"
    short.write_text("\n".join(log.read_text().splitlines()[:-1]) + "\n")
    assert main([str(short), "--incomplete", "--receipt", str(tmp_path / "r.json")]) == 1
    assert "MAP-RECEIPT" in capsys.readouterr().out


def test_log_states_and_checkpoints():
    """§7.5: a closed log is complete; an unclosed one is open, anchored by a checkpoint; a bad one is broken."""
    from map_validate.v02 import checkpoint_findings, log_state, receipt_of
    closed = load_log(FIX / "logs" / "valid" / "l1-closed.jsonl")
    assert log_state(closed, log_findings(closed, mandates_for(FIX / "logs" / "valid" / "l1-closed.jsonl")))["state"] == "complete"
    prefix = closed[:4]
    cp = receipt_of(prefix)  # a checkpoint taken mid-run
    longer = closed[:6]
    assert checkpoint_findings(longer, cp) == []
    st = log_state(longer, log_findings(longer, complete=False), cp)
    assert st["state"] == "open" and st.get("anchored")
    edited = [dict(r) for r in longer]
    edited[3] = {**edited[3], "issued_at": "2026-12-31T00:00:00Z"}  # the anchored head; earlier edits break the chain
    assert [f.code for f in checkpoint_findings(edited, cp)] == ["MAP-RECEIPT"]
    bad = load_log(FIX / "logs" / "invalid" / "close-heads-mismatch.jsonl")
    assert log_state(bad, log_findings(bad))["state"] == "broken"


def test_record_only_needs_no_mandate():
    """§1.2: a record-only log validates with no mandates; its calls carry no authorization or a policy's."""
    for name in ("record-only-observed", "record-only-policy"):
        recs = load_log(FIX / "logs" / "valid" / f"{name}.jsonl")
        assert not any(r.get("mandate_ref") for r in recs)
        assert log_findings(recs) == []
    pol = load_log(FIX / "logs" / "valid" / "record-only-policy.jsonl")
    assert pol[0]["policy_ref"]["engine"] == "cedar"
    assert pol[2]["actions"][0]["authorization"]["decision"] == "block"


def test_otel_rename_converter():
    """tools/rename_otel_attributes.py rewrites pre-0.2 names (otel/README.md)."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("rn", FIX.parents[1] / "tools" / "rename_otel_attributes.py")
    rn = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(rn)
    span = {"name": "execute_tool send_money",
            "attributes": [{"key": "act_ai.gate.decision", "value": {"stringValue": "block"}},
                           {"key": "act_ai.verifier.verdict", "value": {"stringValue": "prohibited"}}],
            "events": [{"name": "act_ai.gate.decision", "attributes": [{"key": "act_ai.gate.rule", "value": {"stringValue": "G4"}}]},
                       {"name": "gen_ai.evaluation.result",
                        "attributes": [{"key": "gen_ai.evaluation.name", "value": {"stringValue": "act_ai.verifier"}}]}]}
    out = rn.rename({"resourceSpans": [{"scopeSpans": [{"spans": [span]}]}]})["resourceSpans"][0]["scopeSpans"][0]["spans"][0]
    keys = [a["key"] for a in out["attributes"]]
    assert keys == ["act_ai.authorization.decision", "act_ai.check.kind", "act_ai.check.result"]
    assert out["events"][0]["name"] == "act_ai.authorization.decision"
    assert out["events"][0]["attributes"][0]["key"] == "act_ai.authorization.rule"
    assert out["events"][1]["attributes"][0]["value"]["stringValue"] == "act_ai.check.text"
    flat = rn.rename({"act_ai.verifier.model": "m", "act_ai.gate.rule": "G1"})
    assert flat == {"act_ai.check.model": "m", "act_ai.authorization.rule": "G1"}
    yaml = pytest.importorskip("yaml")
    reg = yaml.safe_load((FIX.parents[1] / "otel" / "attributes.yaml").read_text())
    keys = {a["key"] for a in reg["attributes"]}
    assert set(rn.ATTRIBUTES.values()) <= keys and not any(k.startswith("act_ai.gate.") for k in keys)
