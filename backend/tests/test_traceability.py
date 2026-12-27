"""The matrix must match the SRS and the real tests."""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRS = (ROOT / "Documents/RSwitch_SRS_v1.2.md").read_text(encoding="utf-8")
MATRIX = (ROOT / "Documents/Traceability_Matrix.md").read_text(encoding="utf-8")
REQUIREMENT_ROW = re.compile(r"^\| (REQ-[A-Z0-9]+-\d{3}) \|", re.M)


def test_every_requirement_is_traced_once():
    required, traced = REQUIREMENT_ROW.findall(SRS), REQUIREMENT_ROW.findall(MATRIX)
    assert len(required) > 50 and sorted(required) == sorted(traced) and len(set(traced)) == len(traced)


def test_every_named_test_exists():
    named = re.findall(r"`(test_\w+\.py)::(test_\w+)`", MATRIX)
    assert named
    for module, name in named:
        assert re.search(rf"^def {name}\(", (ROOT / "backend/tests" / module).read_text(encoding="utf-8"), re.M), f"{module}::{name}"
    assert all((ROOT / path).exists() for path in re.findall(r"`((?:e2e|benchmarks)/[\w.]+)`", MATRIX))
