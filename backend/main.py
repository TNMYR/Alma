"""Экспертная система Alma: анализ As-Is → проблемы → технологии → эффект.

Запуск: ``uvicorn backend.main:app --reload`` (из корня Alma).
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from fastapi import Body, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import ValidationError

from backend.expert_system import ProcessIn, all_thresholds, analyze, analyze_json

DATA_DIR = Path(__file__).resolve().parent.parent / "data" / "processes"
STATIC_DIR = Path(__file__).resolve().parent / "static"

app = FastAPI(title="Alma: экспертная система процесса", version="1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)
if STATIC_DIR.is_dir():
    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

DEMO_PAGE = """<!doctype html><meta charset="utf-8">
<h1>Alma — экспертная система процесса</h1>
<p>API готов. Начните с <code>/docs</code>.</p>
<ul>
  <li><a href="/api/thresholds">GET /api/thresholds</a> — раскрытые пороги</li>
  <li><a href="/api/processes">GET /api/processes</a> — список процессов</li>
  <li><a href="/api/analyze/P001">GET /api/analyze/P001</a> — разбор As-Is</li>
</ul>"""


@app.get("/", response_class=HTMLResponse)
def index() -> HTMLResponse:
    return HTMLResponse(DEMO_PAGE)


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/api/thresholds")
def thresholds() -> dict[str, float]:
    """Раскрытые пороги методики — требование правил хакатона."""
    return all_thresholds()


def _load_process(process_id: str) -> dict[str, Any]:
    # Guard против выхода за пределы каталога данных.
    if not process_id.replace("-", "").replace("_", "").isalnum():
        raise HTTPException(status_code=400, detail="Недопустимый process_id")
    path = DATA_DIR / f"{process_id}.json"
    if not path.is_file():
        raise HTTPException(status_code=404, detail=f"Процесс {process_id} не найден")
    return json.loads(path.read_text(encoding="utf-8"))


@app.get("/api/processes")
def list_processes() -> list[dict[str, str]]:
    out: list[dict[str, str]] = []
    if DATA_DIR.is_dir():
        for path in sorted(DATA_DIR.glob("*.json")):
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                continue
            out.append({"process_id": path.stem, "name": str(data.get("name", ""))})
    return out


@app.get("/api/processes/{process_id}")
def get_process(process_id: str) -> dict[str, Any]:
    return _load_process(process_id)


@app.get("/api/analyze/{process_id}")
def analyze_by_id(process_id: str) -> dict[str, Any]:
    data = _load_process(process_id)
    _validate(ProcessIn, data)
    return analyze(data)


@app.post("/api/analyze")
def analyze_process_endpoint(process: dict[str, Any] = Body(...)) -> dict[str, Any]:
    _validate(ProcessIn, process)
    return analyze(process)


@app.post("/api/analyze-json")
def analyze_raw(json_text: str = Body(..., media_type="text/plain")) -> dict[str, Any]:
    """Вход — тело запроса как JSON-строка (без вложенной обёртки)."""
    try:
        data = json.loads(json_text)
    except json.JSONDecodeError as exc:
        raise HTTPException(status_code=400, detail=f"Некорректный JSON: {exc}") from exc
    _validate(ProcessIn, data)
    return analyze_json(json_text)


def _validate(model: type, data: Any) -> None:
    try:
        model.model_validate(data)
    except ValidationError as exc:
        raise HTTPException(
            status_code=422,
            detail={
                "message": "Процесс не соответствует process.schema.json",
                "errors": [
                    {"field": ".".join(str(p) for p in e["loc"]), "reason": e["msg"]}
                    for e in exc.errors()
                ],
            },
        ) from exc
