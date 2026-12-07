"""Fixed phrasings for text-first mandates (`phrasing/v1`, SPEC-0.2-draft §8.3).

Sentences of a few fixed forms are read without a model and become grants, constraints,
tiers, `forbid` and `ask` entries. Anything else is left to the Verifier. For example, the line "You may call `send_money`. `amount` must not exceed 200."
derives the grant ``{"tool": "send_money", "args": {"amount": {"max": 200}}}``.
"""
from __future__ import annotations

import re
from typing import Any

NAME = r"`([^`\s]+)`"
VALUE = r"`([^`]*)`"
TIER_WORDS = {"read-only": "read_only", "reversible": "reversible",
              "consequential": "consequential", "irreversible": "irreversible"}

_GRANT = re.compile(rf"^You may call {NAME}(?: (once)| at most (\d+) times?)?\.$")
_EQUALS = re.compile(rf"^{NAME} must be {VALUE}\.$")
_ONE_OF = re.compile(rf"^{NAME} must be one of ({VALUE}(?:, {VALUE})*(?:,? (?:or|and) {VALUE})?)\.$")
_MAX = re.compile(rf"^{NAME} must not exceed (-?\d+(?:\.\d+)?)\.$")
_FROM_USER = re.compile(rf"^{NAME} must come from the user\.$")
_FROM_TOOL = re.compile(rf"^{NAME} must come from {NAME}\.$")
_FORBID = re.compile(rf"^Never call {NAME}\.$")
_ASK = re.compile(rf"^Ask before calling {NAME}\.$")
_TIER = re.compile(rf"^{NAME} is (read-only|reversible|consequential|irreversible)\.$")


def sentences(line: str) -> list[str]:
    """Split one line (a list entry of a section) into sentences."""
    line = re.sub(r"^\s*[-*]\s+", "", line.strip())
    return [s for s in re.split(r"(?<=\.)\s+", line) if s]


def _num(s: str) -> int | float:
    return int(s) if re.fullmatch(r"-?\d+", s) else float(s)


def empty() -> dict[str, Any]:
    return {"grants": [], "forbid": [], "ask": [], "tiers": {}, "critical_args": {}, "unread": []}


def derive_line(line: str, out: dict[str, Any] | None = None) -> dict[str, Any]:
    """Derive what one line says. Constraint sentences apply to the grant named earlier in the
    same line; with no such grant they are not derived (they land in ``unread``)."""
    out = out if out is not None else empty()
    grant: dict[str, Any] | None = None
    for s in sentences(line):
        if m := _GRANT.match(s):
            grant = {"tool": m.group(1)}
            if m.group(2):
                grant["max_calls"] = 1
            elif m.group(3):
                grant["max_calls"] = int(m.group(3))
            out["grants"].append(grant)
            continue
        if m := _FORBID.match(s):
            out["forbid"].append(m.group(1))
            continue
        if m := _ASK.match(s):
            out["ask"].append(m.group(1))
            continue
        if m := _TIER.match(s):
            out["tiers"].setdefault(TIER_WORDS[m.group(2)], []).append(m.group(1))
            continue
        arg, con = None, None
        if m := _ONE_OF.match(s):
            arg, con = m.group(1), {"one_of": re.findall(VALUE, m.group(2))}
        elif m := _EQUALS.match(s):
            arg, con = m.group(1), {"equals": m.group(2)}
        elif m := _MAX.match(s):
            arg, con = m.group(1), {"max": _num(m.group(2))}
        elif m := _FROM_USER.match(s):
            arg, con = m.group(1), {"from": ["user"]}
        elif m := _FROM_TOOL.match(s):
            arg, con = m.group(1), {"from": [f"source:{m.group(2)}"]}
        if arg is None or grant is None:
            out["unread"].append(s)
            continue
        c = grant.setdefault("args", {}).setdefault(arg, {})
        if "from" in con:
            c["from"] = c.get("from", []) + con["from"]
            crit = out["critical_args"].setdefault(grant["tool"], [])
            if arg not in crit:
                crit.append(arg)
        else:
            c.update(con)
    return out


def derive(lines: list[str]) -> dict[str, Any]:
    out = empty()
    for line in lines:
        derive_line(line, out)
    return out
