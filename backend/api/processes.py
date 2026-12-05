from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter()


class ValidateResponse(BaseModel):
    ok: bool
    errors: list[str] | None = None


@router.post("/validate", response_model=ValidateResponse)
async def validate_process(payload: dict) -> ValidateResponse:
    # TODO: подключить core.validator
    if "steps" not in payload:
        return ValidateResponse(ok=False, errors=["Отсутствует поле steps"])
    return ValidateResponse(ok=True)