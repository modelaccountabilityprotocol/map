"""MAP 0.1 event streams (SPEC-0.1.md §11). The Content Telemetry (SPUR) view and its tests moved to
mactp.integrations.content_telemetry in python-sdk on Dec 8, 2026."""
import json
from pathlib import Path

import pytest

from map_validate import validate_stream

FIX = Path(__file__).resolve().parents[1] / "fixtures" / "0.1"
EXPECTED_EVENTS = json.loads((FIX / "events" / "invalid" / "expected.json").read_text())


def load_events(path):
    return [json.loads(line) for line in Path(path).read_text("utf-8").splitlines() if line.strip()]


EVENTS = load_events(FIX / "events" / "valid" / "session.jsonl")


# --- events -------------------------------------------------------------------

def test_valid_event_stream():
    assert validate_stream(EVENTS) == []


@pytest.mark.parametrize("name,code", sorted(EXPECTED_EVENTS.items()))
def test_invalid_event_streams(name, code):
    codes = {f.code for f in validate_stream(load_events(str(FIX / "events" / "invalid" / name)))}
    assert code in codes, codes


def test_every_invalid_stream_has_expectation():
    files = {p.name for p in (FIX / "events" / "invalid").glob("*.jsonl")}
    assert files == set(EXPECTED_EVENTS)
