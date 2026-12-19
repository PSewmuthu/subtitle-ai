from typing import Final

# Supported subtitle formats mapping file extensions to their respective format names.
SUPPORTED_SUBTITLE_FORMATS: Final[dict[str, str]] = {
    ".srt": "srt",
    ".vtt": "vtt",
    ".ass": "ass",
    ".ssa": "ass"
}

# LLM providers and their corresponding base URLs.
LLM_PROVIDERS: Final[dict[str, str]] = {
    "openai": "https://api.openai.com/v1",
    "openrouter": "https://openrouter.ai/api/v1",
    "anthropic": "https://api.anthropic.com/v1/",
    "cohere": "https://api.cohere.ai/compatibility/v1",
    "gemini": "https://generativelanguage.googleapis.com/v1beta/openai/",
    "groq": "https://api.groq.com/openai/v1"
}

# Retryable HTTP status codes for LLM requests.
RETRYABLE_STATUS_CODES = {408, 409, 425, 429, 500, 502, 503, 504}

# Maximum number of batch jobs that can be stored in memory at any given time.
MAX_STORED_BATCH_JOBS = 20
