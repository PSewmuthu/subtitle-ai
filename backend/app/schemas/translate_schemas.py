from app.models.file_models import SubtitleCue
from app.models.translate_models import TranslateOptions, TranslationItem
from pydantic import BaseModel, Field
from typing import Literal


class TranslateRequest(BaseModel):
    cues: list[SubtitleCue]
    options: TranslateOptions = Field(default_factory=TranslateOptions)
    format: Literal["srt", "vtt", "ass"] = "srt"


class TranslateResponse(BaseModel):
    source_language: str
    confidence: float
    translations: list[TranslationItem]
    warnings: list[str] = Field(default_factory=list)
