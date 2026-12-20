from fastapi import APIRouter
from app.core.config import settings

router = APIRouter()


@router.get("/health")
async def health_check():
    return {"status": "ok", "provider": settings.llm_provider,
            "model": settings.llm_model_name, "api_key_set": bool(settings.llm_api_key)}
