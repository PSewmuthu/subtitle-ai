from fastapi import APIRouter, UploadFile, File, HTTPException
from app.services.subtitle_services import parse_subtitle
from app.services.language_services import detect_language
from app.core.config import settings

router = APIRouter()


@router.post("/parse")
async def parse_subtitle_file(file: UploadFile = File(...)):
    data = await file.read()
    if len(data) > settings.max_upload_size_mb * 1024 * 1024:
        raise HTTPException(
            413, f"File size exceeds the maximum allowed size of {settings.max_upload_size_mb} MB.")

    try:
        cues, format = parse_subtitle(
            data, file.filename or "subtitle.srt", settings.max_cues)
    except Exception as e:
        raise HTTPException(400, str(e))

    sample = "\n".join(cue.text for cue in cues if cue.text.strip())
    language, confidence = detect_language(sample)

    return {"filename": file.filename, "format": format, "source_language": language,
            "confidence": confidence, "cue_count": len(cues), "cues": [cue.model_dump() for cue in cues]}
