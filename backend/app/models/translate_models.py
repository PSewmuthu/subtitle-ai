from pydantic import BaseModel, Field
from typing import Literal


class TranslateOptions(BaseModel):
    style: Literal["natural", "casual", "formal", "cinematic"] = "natural"
    preserve_english: bool = True
    profanity: Literal["contextual", "soften", "censor"] = "contextual"
    batch_size: int = Field(default=8, ge=1, le=60)
    context_cues: int = Field(default=5, ge=0, le=12)
    source_language: str | None = None
    glossary: dict[str, str] = Field(default_factory=dict)
    character_notes: str = ""


class TranslationItem(BaseModel):
    id: int
    translated_text: str
