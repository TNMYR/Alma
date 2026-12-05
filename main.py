from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import logging

from backend.api.routes import router

logger = logging.getLogger("ai_process_architect")
logging.basicConfig(level=logging.INFO)

app = FastAPI(title="AI Process Architect", version="0.1.0")

# CORS для фронта
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Обработчики ошибок (чтобы фронт получал красивые JSON, а не 500)
@app.exception_handler(ValueError)
async def value_error_handler(request: Request, exc: ValueError):
    logger.warning(f"ValueError на {request.url.path}: {exc}")
    return JSONResponse(status_code=422, content={"ok": False, "errors": [str(exc)]})




app.include_router(router)

@app.get("/health")
def health():
    return {"ok": True}

