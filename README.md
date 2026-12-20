# Sinhala Subtitle AI

A context-aware subtitle localization app that translates SRT, VTT, ASS and SSA subtitles into natural Sri Lankan Sinhala. The backend uses the OpenAI Python SDK with supported OpenAI-compatible LLM provider APIs and streams live progress to the React frontend using Server-Sent Events (SSE).

## Features

- Subtitle upload, parsing and source-language detection.
- Context-aware translation in sequential batches through a configurable LLM provider.
- Sinhala-English code-switching, dialogue style, glossary and character notes.
- Exponential-backoff retries and optional fallback model for transient provider errors.
- Multiple subtitle files per batch, with independent per-file progress and one overall progress bar.
- Each completed file becomes downloadable immediately, without waiting for the remaining files.
- Download individual files, selected files as a ZIP, or all completed files as a ZIP.
- Retry messages and per-file failure reporting; failed files do not block the rest of the batch.

## Configure an LLM provider

1. Copy `backend/.env.example` to `backend/.env`.
2. Set `LLM_PROVIDER`, `LLM_MODEL_NAME`, and `LLM_API_KEY` for the provider and model you want to use.
3. Supported providers are `openai`, `openrouter`, `anthropic`, `cohere`, `gemini`, and `groq`. Use `custom` for another provider and set `LLM_BASE_URL`.
4. The integration uses the OpenAI Chat Completions interface. The built-in providers are configured with their OpenAI-compatible API endpoints; custom providers must expose a compatible `/chat/completions` endpoint. Set `LLM_BASE_URL` to override a built-in endpoint when required.
5. Use the exact model name required by your provider. `LLM_FALLBACK_MODEL_NAME` is optional and uses the same provider and API key.

The example selects OpenRouter with `google/gemma-4-26b-a4b-it:free`. Models and availability vary by provider. Keep API keys private and do not commit `backend/.env`.

Other environment settings in `backend/.env.example` control upload limits, batching, retries, timeouts, and CORS. Change or remove them to use the application defaults.

## Run locally

### Backend

```bash
cd backend
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

### Frontend

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:5173. The frontend uses `http://localhost:8000/api` by default. Set `VITE_API_BASE_URL` in the relevant Vite environment file if your backend is hosted elsewhere.

## Production with Docker Compose

Configure `backend/.env` as described above, then build and start the production services:

```bash
docker compose up --build -d
```

Open http://localhost. The frontend is served as a static site by unprivileged Nginx, which proxies `/api` requests (including streamed translation updates) to the backend service. `frontend/.env.production` is applied at image build time; its `VITE_API_BASE_URL` is public client configuration, not a place for secrets.

Stop the services with `docker compose down`.

## Batch translation and downloads

The frontend parses each selected file with `POST /api/parse`, then sends the parsed files together to `POST /api/batch/translate/stream`. The SSE stream reports file-level and overall progress. Files are translated sequentially to respect provider rate limits.

As soon as a file completes, it is stored temporarily by the backend and can be downloaded using `GET /api/batch/{job_id}/files/{file_id}/download`. Selected or all completed files can be packaged with `POST /api/batch/{job_id}/download-zip` using `{"file_ids": ["..."]}`.

The older `POST /api/translate/stream`, `POST /api/translate`, and `POST /api/export` endpoints remain available for compatibility.

## Notes

- Per-file percentage is calculated from completed translation batches followed by validation; the overall percentage is weighted by subtitle cue count, not an LLM-generated estimate.
- Completed outputs are held in backend memory for up to the most recent 20 batch jobs. Restarting the backend clears these temporary results; download completed files before restarting.
- Providers and models are subject to their own capacity, rate limits, API compatibility, and model-specific constraints. Retries reduce transient failures but cannot guarantee uninterrupted availability.
