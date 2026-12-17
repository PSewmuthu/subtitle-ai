from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import settings
from app.routers import router as api_router

app = FastAPI(
    title="Subtitle AI",
    version="1.0.0",
    description="Context-aware subtitle localization into natural languages."
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allow_origins,
    allow_credentials=settings.cors_credentials,
    allow_methods=settings.allow_methods,
    allow_headers=settings.allow_headers
)

app.include_router(api_router)
