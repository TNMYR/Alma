"""Общие фикстуры: поиск данных кейса и HTTP-клиент к FastAPI-приложению."""
from __future__ import annotations

import copy
import json
import os
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

SKIP_DIRS = {"node_modules", ".venv", "venv", ".git", "__pycache__", "dist"}


def _find(*names: str) -> Path:
    """Ищет файл данных: PUBLIC_DATA_DIR, затем весь репозиторий."""
    env = os.environ.get("PUBLIC_DATA_DIR")
    roots = ([Path(env)] if env else []) + [ROOT]
    for base in roots:
        for name in names:
            for p in base.rglob(name):
                if not SKIP_DIRS & set(p.parts):
                    return p
    pytest.skip(f"Не найден файл данных: {names}. Положите его в репозиторий или задайте PUBLIC_DATA_DIR.")


def _load(*names: str):
    return json.loads(_find(*names).read_text(encoding="utf-8"))


@pytest.fixture(scope="session")
def client():
    from fastapi.testclient import TestClient
    from main import app

    # 500 должны превращаться в падение проверки, а не в исключение
    return TestClient(app, raise_server_exceptions=False)


@pytest.fixture
def p001():
    return _load("P001.json")


@pytest.fixture
def p002():
    return _load("P002.json")


@pytest.fixture
def p003():
    return _load("P003.json")


@pytest.fixture
def scenario():
    return _load("scenario_P001_to_be.json")


@pytest.fixture(scope="session")
def expected():
    return _load("expected_public_metrics.json")


@pytest.fixture
def schema_path():
    return lambda *names: _find(*names)


@pytest.fixture
def clone():
    return copy.deepcopy
