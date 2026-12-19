from fastapi import APIRouter
from app.routers.info_router import router as info_router
from app.routers.subtitle_router import router as subtitle_router
from app.routers.translate_router import router as translate_router
from app.routers.batch_router import router as batch_router

router = APIRouter(prefix="/api")

router.include_router(info_router, tags=["Info"])
router.include_router(subtitle_router, tags=["Subtitle"])
router.include_router(translate_router, tags=["Translate"])
router.include_router(batch_router, tags=["Batch"])
