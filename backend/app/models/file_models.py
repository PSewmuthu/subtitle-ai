from pydantic import BaseModel


class SubtitleCue(BaseModel):
    id: int
    text: str
    start_ms: int
    end_ms: int
