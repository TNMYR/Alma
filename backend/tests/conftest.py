"""Общие фикстуры: пути к данным Alma и загрузка процессов."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

DATA = ROOT / "data"
PROCESSES = DATA / "processes"
EXPECTED = DATA / "tests" / "expected_public_metrics.json"


def load_process(process_id: str) -> dict[str, Any]:
    return json.loads((PROCESSES / f"{process_id}.json").read_text(encoding="utf-8"))


@pytest.fixture()
def expected() -> dict[str, Any]:
    return json.loads(EXPECTED.read_text(encoding="utf-8"))
