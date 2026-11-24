"""SHA-256 helpers in the CT 1.0 form, plus a JCS (RFC 8785) serializer.

The JCS implementation covers what MAP records contain (objects, arrays,
strings, booleans, null, integers, finite floats). Keys are sorted by UTF-16
code units as RFC 8785 requires.
"""
from __future__ import annotations

import hashlib
import json
import math
from typing import Any


def sha256_text(text: str) -> str:
    return "sha256:" + hashlib.sha256(text.encode("utf-8")).hexdigest()


def _num(x: float | int) -> str:
    if isinstance(x, bool):
        raise TypeError
    if isinstance(x, int):
        return str(x)
    if not math.isfinite(x):
        raise ValueError("JCS forbids NaN/Infinity")
    if x == 0:
        return "0"
    if x.is_integer() and abs(x) < 1e21:
        return str(int(x))
    s = repr(x)
    if "e" in s:  # ES6 style: 1e-7, 1.5e+21
        mant, exp = s.split("e")
        sign = "-" if exp.startswith("-") else "+"
        s = f"{mant}e{sign}{int(exp.lstrip('+-'))}"
    return s


def jcs(value: Any) -> str:
    if value is None:
        return "null"
    if value is True:
        return "true"
    if value is False:
        return "false"
    if isinstance(value, (int, float)):
        return _num(value)
    if isinstance(value, str):
        return json.dumps(value, ensure_ascii=False)
    if isinstance(value, list):
        return "[" + ",".join(jcs(v) for v in value) + "]"
    if isinstance(value, dict):
        keys = sorted(value, key=lambda k: k.encode("utf-16-be"))
        return "{" + ",".join(json.dumps(k, ensure_ascii=False) + ":" + jcs(value[k]) for k in keys) + "}"
    raise TypeError(f"unsupported type {type(value).__name__}")


def record_digest(record: dict) -> str:
    """Digest used in a CT data.evidence entry (SPEC §6.2)."""
    return "sha256:" + hashlib.sha256(jcs(record).encode("utf-8")).hexdigest()
