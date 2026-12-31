"""map-validate: check MAP documents against the spec.

    map-validate FILE...               validate MAP 0.2 records; a .jsonl file is a 0.2 log (one run)
    map-validate --kind mandate F      validate a mandate
    map-validate --json FILE...        machine-readable output
    map-validate digest FILE           print the digest of a record, or the receipt of a log (.jsonl)

MAP 0.1 documents: map-validate 0.1 (tag validator-v0.1.0).

Exit status: 0 all valid, 1 at least one invalid, 2 usage or I/O error.
"""
from __future__ import annotations

import argparse
import json
import sys

from . import __version__
from .checks import KINDS, Finding, validate


def _load(path: str):
    with (sys.stdin if path == "-" else open(path, encoding="utf-8")) as fh:
        return json.load(fh)


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if argv[:1] == ["digest"]:
        if len(argv) != 2:
            print("usage: map-validate digest FILE", file=sys.stderr)
            return 2
        if argv[1].endswith(".jsonl"):  # a 0.2 log: print its receipt (§7.4), the head of each agent's chain
            from .v02 import receipt_of
            with open(argv[1], encoding="utf-8") as fh:
                recs = [json.loads(l) for l in fh if l.strip()]
            if not recs or recs[0].get("map_version") != "0.2":
                print("map-validate digest: a .jsonl file must be a MAP 0.2 log", file=sys.stderr)
                return 2
            print(json.dumps(receipt_of(recs), indent=1))
            return 0
        doc = _load(argv[1])
        if not (isinstance(doc, dict) and doc.get("map_version") == "0.2"):
            print("map-validate digest: not a MAP 0.2 record", file=sys.stderr)
            return 2
        from .v02 import record_digest as digest_02
        print(digest_02(doc))  # without attestation.signature
        return 0

    ap = argparse.ArgumentParser(prog="map-validate", description="Validate MAP documents.",
                                 epilog="map-validate digest FILE: the digest of a record, or the receipt of a 0.2 log (.jsonl)")
    ap.add_argument("files", nargs="+", help="JSON files ('-' for stdin)")
    ap.add_argument("--kind", choices=sorted(KINDS), help="document kind (default: auto-detect)")
    ap.add_argument("--json", action="store_true", help="emit JSON results")
    ap.add_argument("--mandates", help="0.2 logs: JSON list of structured mandates, for MAP-NARROW")
    ap.add_argument("--incomplete", action="store_true",
                    help="0.2 logs: the run is still in progress (skip MAP-OUTCOME-MISSING)")
    ap.add_argument("--receipt", help="0.2 logs: the run's receipt (JSON, §7.4); the log must still match it (MAP-RECEIPT)")
    ap.add_argument("--version", action="version", version=f"map-validate {__version__}")
    args = ap.parse_args(argv)

    results, bad = [], 0
    state = None
    for path in args.files:
        state = None
        try:
            if path.endswith(".jsonl"):
                with open(path, encoding="utf-8") as fh:
                    docs = [json.loads(l) for l in fh if l.strip()]
                if docs and docs[0].get("map_version") == "0.2":  # a 0.2 log: one run's records
                    from .v02 import log_findings
                    mandates = _load(args.mandates) if args.mandates else []
                    findings = log_findings(docs, mandates, complete=not args.incomplete)
                    from .v02 import checkpoint_findings, log_state, receipt_findings
                    receipt = _load(args.receipt) if args.receipt else None
                    if receipt is not None:  # a closed log must match a receipt; an open one, a checkpoint's prefix
                        closed = bool(docs) and docs[-1].get("close") is not None
                        findings = findings + (receipt_findings if closed else checkpoint_findings)(docs, receipt)
                    state = log_state(docs, findings, receipt)
                else:
                    findings = [Finding("MAP-VERSION", "/0/map_version", "a .jsonl file must be a MAP 0.2 log")]
            else:
                findings = validate(_load(path), args.kind)
        except (OSError, json.JSONDecodeError) as exc:
            print(f"{path}: cannot read: {exc}", file=sys.stderr)
            return 2
        bad += bool(findings)
        results.append({"file": path, "valid": not findings,
                        "findings": [f.__dict__ for f in findings], **({"log_state": state} if state else {})})
        if not args.json:
            print(f"{'ok  ' if not findings else 'FAIL'} {path}" + (f"  (log {state['state']}"
                  + (f", anchored up to {state['anchored']}" if state.get("anchored") else "") + ")" if state else ""))
            for x in findings:
                print(f"     {x}")
    if args.json:
        print(json.dumps(results, indent=2))
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
