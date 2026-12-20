from pydantic import BaseModel
from typing import Literal


class SubtitleCue(BaseModel):
    id: int
    text: str
    start_ms: int
    end_ms: int


class BatchSubtitleFile(BaseModel):
    id: str
    filename: str
    format: Literal["srt", "vtt", "ass"]
    cues: list[SubtitleCue]
