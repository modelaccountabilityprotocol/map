import json
from pathlib import Path

import pytest

from map_validate import validate
from map_validate.cli import main
from map_validate.digest import jcs, record_digest

FIX = Path(__file__).resolve().parents[1] / "fixtures" / "0.1"
VALID = sorted((FIX / "valid").glob("*.json"))
EXPECTED = json.loads((FIX / "invalid" / "expected.json").read_text())


def load(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


@pytest.mark.parametrize("path", VALID, ids=lambda p: p.name)
def test_valid(path):
    assert validate(load(path)) == []


@pytest.mark.parametrize("name,code", sorted(EXPECTED.items()))
def test_invalid(name, code):
    codes = {f.code for f in validate(load(FIX / "invalid" / name))}
    assert code in codes, codes


def test_every_invalid_fixture_has_expectation():
    files = {p.name for p in (FIX / "invalid").glob("*.json")} - {"expected.json"}
    assert files == set(EXPECTED)


def test_ct_evidence_digest_matches_record():
    entry = load(FIX / "valid" / "ct-evidence-entry.json")
    assert entry["digest"] == record_digest(load(FIX / "valid" / "sentence-level.json"))


def test_jcs_basics():
    assert jcs({"b": 1.0, "a": [True, None, 0.5, 1e-7]}) == '{"a":[true,null,0.5,1e-7],"b":1}'
    # ECMAScript number layout (RFC 8785 §3.2.2.3), fixed Dec 2, 2026
    for v, t in [(1e-5, "0.00001"), (1e-6, "0.000001"), (1e16, "10000000000000000"), (1e21, "1e+21"),
                 (1e30, "1e+30"), (333333333.33333329, "333333333.3333333"), (2e-3, "0.002")]:
        assert jcs(v) == t


def test_cli_exit_codes(capsys):
    assert main([str(FIX / "valid" / "sentence-level.json")]) == 0
    assert main([str(FIX / "invalid" / "rollup-wrong.json")]) == 1
    assert main(["digest", str(FIX / "valid" / "sentence-level.json")]) == 0
    assert capsys.readouterr().out.strip().endswith(
        record_digest(load(FIX / "valid" / "sentence-level.json")))
