"""Shared pieces of the validator: findings, schema loading, and ``validate`` for one MAP 0.2 document.

Each finding has a stable ``code`` (SPEC.md §13) so that invalid fixtures can assert *why* they fail, not just that
they fail. The checks themselves are in ``v02``. MAP 0.1 is checked by map-validate 0.1, at the
``validator-v0.1.0`` tag.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from importlib import resources
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker
from referencing import Registry, Resource

SUPPORTED_VERSIONS = ("0.2",)
KINDS = {"record": "record.schema.json", "mandate": "mandate.schema.json"}


@dataclass
class Finding:
    code: str
    path: str
    message: str

    def __str__(self) -> str:
        return f"{self.code} at {self.path or '/'}: {self.message}"


def _schema_dir(version: str) -> Path:
    try:
        p = resources.files("map_validate") / "schemas" / version
        if p.is_dir():
            return Path(str(p))
    except (ModuleNotFoundError, FileNotFoundError):
        pass
    return Path(__file__).resolve().parents[2] / "schemas" / version


def load_schema(kind: str, version: str = "0.2") -> dict:
    return json.loads((_schema_dir(version) / KINDS[kind]).read_text("utf-8"))


_REGISTRIES: dict[str, Registry] = {}


def registry(version: str = "0.2") -> Registry:
    """All schemas of a version, so cross-file $refs resolve."""
    if version not in _REGISTRIES:
        reg = Registry()
        for path in sorted(_schema_dir(version).rglob("*.schema.json")):
            schema = json.loads(path.read_text("utf-8"))
            reg = reg.with_resource(schema["$id"], Resource.from_contents(schema))
        _REGISTRIES[version] = reg
    return _REGISTRIES[version]


def _validator(schema: dict, version: str) -> Draft202012Validator:
    return Draft202012Validator(schema, registry=registry(version), format_checker=FormatChecker())


def _errors(v: Draft202012Validator, doc, code: str, prefix: str = "") -> list[Finding]:
    out = []
    for err in sorted(v.iter_errors(doc), key=lambda e: list(e.absolute_path)):
        path = prefix + "/" + "/".join(str(p) for p in err.absolute_path)
        out.append(Finding(code, path.rstrip("/") or "/", err.message[:300]))
    return out


def validate(doc: dict, kind: str | None = None) -> list[Finding]:
    """Check one MAP 0.2 record (default) or mandate (``kind="mandate"``)."""
    from . import v02

    if kind == "mandate":
        return v02.mandate_findings(doc)
    version = doc.get("map_version") if isinstance(doc, dict) else None
    if version not in SUPPORTED_VERSIONS:
        return [Finding("MAP-VERSION", "/map_version", f"unsupported map_version {version!r}; this validator checks "
                        f"{', '.join(SUPPORTED_VERSIONS)} (0.1: map-validate 0.1, tag validator-v0.1.0)")]
    return v02.record_findings(doc)
