from pydantic import BaseModel, Field
from typing import Literal
from app.core.config import settings


class TranslateOptions(BaseModel):
    style: Literal["natural", "casual", "formal", "cinematic"] = "natural"
    preserve_english: bool = True
    profanity: Literal["contextual", "soften", "censor"] = "contextual"

    # fast     = bigger parallel batches, no extra calls
    # balanced = + one "story bible" call (names, genders, register) shared by every batch
    # best     = balanced + a review pass that polishes every batch
    quality: Literal["fast", "balanced", "best"] = "balanced"

    batch_size: int = Field(default_factory=lambda: settings.llm_batch_size, ge=1, le=60)
    context_cues: int = Field(default_factory=lambda: settings.llm_context_cues, ge=0, le=12)
    source_language: str | None = None
    glossary: dict[str, str] = Field(default_factory=dict)
    character_notes: str = ""


class TranslationItem(BaseModel):
    id: int
    translated_text: str
