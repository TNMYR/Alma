"""
Точка входа FastAPI-приложения AI Process Architect.

Запуск:
    uvicorn backend.main:app --reload --port 8000

Эндпоинты, которые ожидает фронтенд:
    POST /api/process/validate  -> { ok: bool, errors?: list[str] }
    POST /api/process/analyze   -> AnalysisResult
    POST /api/process/compare   -> ComparisonResult

Пока роутеры могут быть заглушками; main.py не зависит от их внутренней
реализации — только от того, что они экспортируют APIRouter.
"""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

# --- Роутеры (могут быть заглушками на старте) ---
# Если модули ещё не созданы, импорт упадёт — это ожидаемо.
# Создай их с минимальным содержимым (см. блок "Заглушки" ниже).
from backend.api import analysis, processes, scenarios

logger = logging.getLogger("ai_process_architect")
logging.basicConfig(level=logging.INFO)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Хук жизненного цикла: здесь можно грузить rules.json и т.п."""
    logger.info("AI Process Architect: старт приложения")
    # Пример: app.state.rules = load_rules("backend/config/rules.json")
    yield
    logger.info("AI Process Architect: остановка приложения")


app = FastAPI(
    title="AI Process Architect",
    description=(
        "Прототип ИИ-архитектора бизнес-процессов: импорт JSON, "
        "As-Is, объяснимый анализ, To-Be и детерминированный расчёт эффекта."
    ),
    version="0.1.0",
    lifespan=lifespan,
)

# CORS: фронт на Vite по умолчанию на 5173
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# --- Глобальные обработчики ошибок ---
# Важно для T06: некорректный JSON/связь -> понятное сообщение, а не 500.
@app.exception_handler(ValueError)
async def value_error_handler(request: Request, exc: ValueError) -> JSONResponse:
    logger.warning("ValueError на %s: %s", request.url.path, exc)
    return JSONResponse(
        status_code=422,
        content={"ok": False, "errors": [str(exc)]},
    )


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    logger.exception("Необработанная ошибка на %s", request.url.path)
    return JSONResponse(
        status_code=500,
        content={"ok": False, "errors": ["Внутренняя ошибка сервера"]},
    )


# --- Подключение роутеров ---
# Префикс /api задаём здесь, чтобы в роутерах пути были короткими.
app.include_router(processes.router, prefix="/api/process", tags=["process"])
app.include_router(analysis.router, prefix="/api/process", tags=["analysis"])
app.include_router(scenarios.router, prefix="/api/process", tags=["scenarios"])


# --- Служебные эндпоинты ---
@app.get("/health", tags=["system"])
async def health() -> dict[str, Any]:
    return {"status": "ok", "service": "ai-process-architect"}


@app.get("/api/health", tags=["system"])
async def api_health() -> dict[str, Any]:
    return {"ok": True}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("backend.main:app", host="0.0.0.0", port=8000, reload=True)