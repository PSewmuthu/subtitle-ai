# Sinhala Subtitle AI Backend

The backend uses the OpenAI Python SDK with OpenAI-compatible Chat Completions APIs to translate subtitles into natural Sri Lankan Sinhala. Configure the provider, model, and API key through environment variables.

## Setup

1. Copy `.env.example` to `.env` in this `backend` directory.
2. Set `LLM_PROVIDER`, `LLM_MODEL_NAME`, and `LLM_API_KEY`.
3. Install dependencies and start the API:

```bash
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

## LLM providers

Supported provider names are `openai`, `openrouter`, `anthropic`, `cohere`, `gemini`, and `groq`. The backend configures each of these providers' OpenAI-compatible endpoints automatically. Set `LLM_BASE_URL` to override a provider endpoint or to specify a custom provider endpoint.

For another provider, set `LLM_PROVIDER=custom`, `LLM_MODEL_NAME`, `LLM_API_KEY`, and `LLM_BASE_URL`. Custom endpoints must implement the OpenAI Chat Completions API, including `/chat/completions`; native provider APIs that use a different request/response format are not supported by this client.

The example `.env` configuration uses OpenRouter and `google/gemma-4-26b-a4b-it:free`. Choose a model name supported by your provider. `LLM_FALLBACK_MODEL_NAME` is optional and is tried using the same provider and API key.

## Configuration

See `.env.example` for the available environment variables. Provider/model settings are `LLM_PROVIDER`, `LLM_MODEL_NAME`, `LLM_API_KEY`, optional `LLM_BASE_URL`, and optional `LLM_FALLBACK_MODEL_NAME`. Upload limits, batch size, context cues, output tokens, retry attempts and delays, request timeout, and CORS origins can also be adjusted there.

The default batch size and delay help avoid request bursts, but provider rate limits and availability vary. Retries cannot guarantee uninterrupted access. If a long file fails partway through, submit smaller sections until persistent per-batch resume support is added.

## API

- `POST /api/parse` - parse one uploaded subtitle file.
- `POST /api/batch/translate/stream` - translate multiple parsed files and stream per-file plus overall progress.
- `GET /api/batch/{job_id}/files/{file_id}/download` - download one completed subtitle immediately.
- `POST /api/batch/{job_id}/download-zip` - package selected completed files into one ZIP (`{"file_ids": ["file-id-1"]}`).

The legacy single-file endpoints (`POST /api/translate`, `POST /api/translate/stream`, and `POST /api/export`) remain available. Completed batch outputs are stored in memory, so restarting the backend clears download results.
