"""SHA-256 helpers (``sha256:`` plus lowercase hex), plus a JCS (RFC 8785) serializer.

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
    """ECMAScript Number::toString layout (RFC 8785 §3.2.2.3): plain decimal from 1e-6 to 1e21.

    Fixed Dec 2, 2026: the earlier version used Python's repr thresholds (1e-05, 1e+16), which differ.
    Kept in step with ``mactp.shared.jcs``.
    """
    if isinstance(x, bool):
        raise TypeError
    if isinstance(x, int):
        return str(x)
    if not math.isfinite(x):
        raise ValueError("JCS forbids NaN/Infinity")
    if x == 0:
        return "0"
    sign = "-" if x < 0 else ""
    mant, _, exp = repr(abs(x)).partition("e")
    int_part, _, frac = mant.partition(".")
    alld = int_part + frac
    digits = alld.lstrip("0")
    n = len(int_part) + (int(exp) if exp else 0) - (len(alld) - len(digits))
    digits = digits.rstrip("0") or "0"
    k = len(digits)
    if k <= n <= 21:
        s = digits + "0" * (n - k)
    elif 0 < n <= 21:
        s = digits[:n] + "." + digits[n:]
    elif -6 < n <= 0:
        s = "0." + "0" * (-n) + digits
    else:
        e = n - 1
        s = digits[0] + ("." + digits[1:] if k > 1 else "") + "e" + ("+" if e > 0 else "-") + str(abs(e))
    return sign + s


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
    """SHA-256 of a whole document's JCS form (the MAP 0.1 record digest; MP-0001 samples use it). For 0.2
    records use ``v02.record_digest``, which leaves out ``attestation.signature``."""
    return "sha256:" + hashlib.sha256(jcs(record).encode("utf-8")).hexdigest()
