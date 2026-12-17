from fastapi import APIRouter
from app.routers.info_router import router as info_router
from app.routers.subtitle_router import router as subtitle_router

router = APIRouter(prefix="/api")

router.include_router(info_router, tags=["Info"])
router.include_router(subtitle_router, tags=["Subtitle"])
