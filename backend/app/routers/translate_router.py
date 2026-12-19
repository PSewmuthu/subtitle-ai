from fastapi import APIRouter, HTTPException
from app.services.translate_services import translate_request
from app.schemas.translate_schemas import TranslateResponse, TranslateRequest

router = APIRouter(prefix="/translate")


@router.post("/", response_model=TranslateResponse)
async def translate(request: TranslateRequest):
    try:
        return await translate_request(request)
    except Exception as e:
        raise HTTPException(status_code=502, detail=str(e))
