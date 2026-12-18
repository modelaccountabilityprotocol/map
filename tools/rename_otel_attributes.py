"""Rewrite stored OpenTelemetry data from the pre-0.2 MAP names (act_ai.gate.*, act_ai.verifier.*) to the
0.2 names (act_ai.authorization.*, act_ai.check.*). See otel/README.md for the table.

Works on OTLP JSON (one document, or JSON Lines with one document or span per line) and on flat
attribute dicts: it renames attribute keys ({"key": ...} entries and plain dict keys), event and
metric names, and the gen_ai.evaluation.name values MAP emitted. Everything else is left as it is.

    python tools/rename_otel_attributes.py IN [OUT]     # OUT defaults to stdout
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ATTRIBUTES = {
    "act_ai.gate.decision": "act_ai.authorization.decision",
    "act_ai.gate.rule": "act_ai.authorization.rule",
    "act_ai.gate.resolution": "act_ai.authorization.resolution",
    "act_ai.gate.resolved_by": "act_ai.authorization.resolved_by",
    "act_ai.verifier.verdict": "act_ai.check.result",
    "act_ai.verifier.model": "act_ai.check.model",
    "act_ai.verifier.provider.name": "act_ai.check.provider.name",
    "act_ai.verifier.mpid": "act_ai.check.mpid",
}
NAMES = {  # events and metrics
    "act_ai.gate.decision": "act_ai.authorization.decision",
    "act_ai.gate.resolved": "act_ai.authorization.resolved",
    "act_ai.gate.decisions": "act_ai.authorization.decisions",
    "act_ai.verifier.verdicts": "act_ai.check.results",
}
EVALUATION_NAMES = {"act_ai.verifier": "act_ai.check.text", "act_ai.verifier.validation": "act_ai.check.validation"}
# act_ai.verifier.verdict held the text check's result; the new act_ai.check.result needs its kind beside it
KIND_FOR = {"act_ai.verifier.verdict": "text"}


def _kv_list(items: list) -> list:
    out, keys = [], {i.get("key") for i in items if isinstance(i, dict)}
    for i in items:
        old = i.get("key")
        if old in ATTRIBUTES:
            i = {**i, "key": ATTRIBUTES[old]}
            if old in KIND_FOR and "act_ai.check.kind" not in keys:
                out.append({"key": "act_ai.check.kind", "value": {"stringValue": KIND_FOR[old]}})
        if i.get("key") == "gen_ai.evaluation.name":
            v = (i.get("value") or {}).get("stringValue")
            if v in EVALUATION_NAMES:
                i = {**i, "value": {"stringValue": EVALUATION_NAMES[v]}}
        out.append(rename(i))
    return out


def rename(x):
    """Return a renamed copy of any JSON value."""
    if isinstance(x, list):
        if x and all(isinstance(i, dict) and "key" in i for i in x):
            return _kv_list(x)
        return [rename(i) for i in x]
    if not isinstance(x, dict):
        return x
    out = {}
    for k, v in x.items():
        if k in ATTRIBUTES:  # a flat attribute dict
            out[ATTRIBUTES[k]] = rename(v)
            if k in KIND_FOR and "act_ai.check.kind" not in x:
                out["act_ai.check.kind"] = KIND_FOR[k]
        elif k == "name" and isinstance(v, str) and v in NAMES:
            out[k] = NAMES[v]
        elif k == "gen_ai.evaluation.name" and v in EVALUATION_NAMES:
            out[k] = EVALUATION_NAMES[v]
        else:
            out[k] = rename(v)
    return out


def convert_text(text: str) -> str:
    try:
        return json.dumps(rename(json.loads(text)), ensure_ascii=False, indent=1) + "\n"
    except json.JSONDecodeError:  # JSON Lines
        return "".join(json.dumps(rename(json.loads(line)), ensure_ascii=False) + "\n" for line in text.splitlines() if line.strip())


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 0 if argv else 2
    out = convert_text(Path(argv[0]).read_text(encoding="utf-8"))
    if len(argv) > 1:
        Path(argv[1]).write_text(out, encoding="utf-8")
    else:
        sys.stdout.write(out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
