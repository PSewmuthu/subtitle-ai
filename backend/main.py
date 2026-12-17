from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import settings
from app.routers import router as api_router

_VERSION = "1.0.0"

app = FastAPI(
    title="Subtitle AI",
    version=_VERSION,
    description="Context-aware subtitle localization into natural languages."
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allow_origins,
    allow_credentials=settings.cors_credentials,
    allow_methods=settings.allow_methods,
    allow_headers=settings.allow_headers
)


@app.get("/")
async def root():
    return {"message": f"Subtitle AI API v{_VERSION} is running. Visit /docs for API documentation."}

app.include_router(api_router)
