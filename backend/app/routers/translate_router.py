from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from app.core.config import settings
from app.services.translate_services import translate_request, event_stream
from app.schemas.translate_schemas import TranslateResponse, TranslateRequest

router = APIRouter(prefix="/translate")


@router.post("/", response_model=TranslateResponse)
async def translate(request: TranslateRequest):
    try:
        return await translate_request(request)
    except Exception as e:
        raise HTTPException(status_code=502, detail=str(e))


@router.post("/stream")
async def translate_stream(request: TranslateRequest):
    if not request.cues:
        raise HTTPException(400, "No subtitle cues provided for translation.")

    if len(request.cues) > settings.max_cues:
        raise HTTPException(
            413, f"Number of subtitle cues exceeds the maximum allowed ({settings.max_cues}).")

    return StreamingResponse(event_stream(request), media_type="text/event-stream", headers={"Cache-Control": "no-cache", "Connection": "keep-alive", "X-Accel-Buffering": "no"})
