"""The MP-0001 worked samples (proposals/mp-0001/samples/) must stay internally consistent."""
import sys
from pathlib import Path

import pytest

pytest.importorskip("cryptography")

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import build_samples  # noqa: E402

FOLDERS = sorted(p for p in (HERE / "samples").iterdir() if p.is_dir())


@pytest.mark.parametrize("folder", FOLDERS, ids=lambda p: p.name)
def test_sample_is_consistent(folder):
    count, failures = build_samples.check(folder)
    assert count > 0
    assert not failures
