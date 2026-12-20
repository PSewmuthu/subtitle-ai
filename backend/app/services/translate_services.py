import re
import json
import asyncio
from typing import Any
from app.core.config import settings
from app.core.constants import RETRYABLE_STATUS_CODES
from app.models.file_models import SubtitleCue
from app.models.translate_models import TranslateOptions, TranslationItem
from app.schemas.translate_schemas import TranslateRequest, TranslateResponse
from app.prompts.system_prompts import SUBTITLE_SYSTEM_PROMPT
from app.prompts.user_prompts import make_subtitle_user_prompt
from app.services.language_services import detect_language
from app.services.llm_services import TranslationError, ProgressCallback, LLM


def _extract_json_object(content: str) -> dict[str, Any]:
    text = content.strip()
    text = re.sub(r"^```(?:json)?\s*", "", text, flags=re.IGNORECASE)
    text = re.sub(r"\s*```$", "", text)

    try:
        parsed = json.loads(text)
    except json.JSONDecodeError:
        start, end = text.find("{"), text.rfind("}")
        if start < 0 or end <= start:
            raise

        parsed = json.loads(text[start:end + 1])

    if not isinstance(parsed, dict):
        raise ValueError("Extracted a JSON object from the model.")

    return parsed


async def _translate_batch(
    llm: LLM,
    batch: list[SubtitleCue],
    previous: list[SubtitleCue],
    following: list[SubtitleCue],
    source_language: str,
    options: TranslateOptions,
    progress: ProgressCallback | None = None,
    batch_number: int = 0,
    total_batches: int = 0
) -> dict[int, str]:
    user_prompt = make_subtitle_user_prompt(
        batch, previous, following, source_language, options)
    models = [(settings.llm_model_name, settings.llm_retry_attempts)]

    if (settings.llm_fallback_model_name and settings.llm_fallback_model_name != settings.llm_model_name):
        models.append((settings.llm_fallback_model_name,
                      settings.llm_fallback_retry_attempts))

    content: str | None = None
    errors: list[str] = []
    for model, attempts in models:
        try:
            content = await llm.generate_with_retry(model, user_prompt, attempts, progress, batch_number, total_batches)
            break
        except Exception as e:
            errors.append(f"{model}: {str(e)}")
            status = getattr(e, "status_code", None)

            # Do not try a second model for authentication, invalid request, or other non-transient failures.
            if status is not None and status not in RETRYABLE_STATUS_CODES:
                break

    if content is None:
        raise TranslationError(
            "LLM could not translate this batch after retry attempts. "
            "The free model can still be rate-limited or temporarily unavailable. "
            + " | ".join(errors)
        )

    try:
        parsed = _extract_json_object(content)
        rows = parsed.get("translations", [])
        if not isinstance(rows, list):
            raise ValueError("'translations' must be a JSON array.")

        result = {
            int(row["id"]): str(row["translated_text"]).strip()
            for row in rows
            if isinstance(row, dict) and "id" in row and "translated_text" in row
        }
    except Exception as e:
        raise TranslationError(
            f"LLM returned an invalid translation JSON response: {str(e)}."
        )

    expected = {cue.id for cue in batch}
    if set(result) != expected or any(not result.get(cue_id) for cue_id in expected):
        raise TranslationError(
            "LLM returned missing, duplicate, or unexpected cue IDs. Retry this batch."
        )

    return result


async def _translate_all(
    cues: list[SubtitleCue],
    source_language: str,
    options: TranslateOptions,
    progress: ProgressCallback | None = None
) -> dict[int, str]:
    llm = LLM(SUBTITLE_SYSTEM_PROMPT)
    size = options.batch_size
    results: dict[int, str] = {}

    try:
        # Sequential requests and a delay help avoid exhusting shared free-tier limits.
        total_batches = (len(cues) + size - 1) // size
        for batch_number, start in enumerate(range(0, len(cues), size), start=1):
            end = min(start + size, len(cues))
            batch = cues[start:end]
            context_size = options.context_cues
            previous = cues[max(0, start - context_size):start]
            following = cues[end:min(len(cues), end + context_size)]

            if progress:
                await progress({"stage": "translating", "status": f"Translating batch {batch_number} of {total_batches}…", "batch": batch_number, "total_batches": total_batches, "completed_cues": start, "total_cues": len(cues), "percent": round((start / len(cues)) * 90)})

            batch_result = await _translate_batch(
                llm, batch, previous, following, source_language, options, progress, batch_number, total_batches
            )
            results.update(batch_result)

            if progress:
                await progress({"stage": "translating", "status": f"Translated {end} of {len(cues)} subtitle lines", "batch": batch_number, "total_batches": total_batches, "completed_cues": end, "total_cues": len(cues), "percent": round((end / len(cues)) * 90)})

            if end < len(cues) and settings.llm_batch_delay > 0:
                await asyncio.sleep(settings.llm_batch_delay)
    finally:
        await llm.close()

    return results


def _basic_quality_warnings(cues: list[SubtitleCue], translations: dict[int, str]) -> list[str]:
    """
    Performs basic quality checks on the translated subtitles.

    Args:
        cues (list[SubtitleCue]): A list of original subtitle cues.
        translations (dict[int, str]): A dictionary mapping cue IDs to their translated text.

    Returns:
        list[str]: A list of warning messages for any quality issues found.
    """
    warnings = []

    if len(translations) != len(cues):
        warnings.append("Translation count does not match source cues count.")

    missing = [cue.id for cue in cues if not translations.get(
        cue.id, "").strip()]
    if missing:
        warnings.append(
            f"Empty translations found for cue IDs: {missing[:10]}.")

    long = [cue.id for cue in cues if len(translations.get(cue.id, "")) > 120]
    if long:
        warnings.append(
            f"Some translated cues are long and may need subtitle readability review: {long[:10]}."
        )

    return warnings


async def translate_request(request: TranslateRequest, progress: ProgressCallback | None = None) -> TranslateResponse:
    """
    Translates subtitle cues based on the provided request.

    Args:
        request (TranslateRequest): The translation request containing cues, options, and format.
        progress (ProgressCallback | None): Optional callback for reporting progress.

    Returns:
        TranslateResponse: The response containing source language, confidence, translations, and warnings.
    """
    if not request.cues:
        raise TranslationError("No subtitle cues provided for translation.")

    if len(request.cues) > settings.max_cues:
        raise TranslationError(
            f"Number of subtitle cues exceeds the maximum allowed ({settings.max_cues}).")

    sample = "\n".join(c.text for c in request.cues if c.text.strip())
    detected, confidence = detect_language(sample)
    source = request.options.source_language or detected
    translated = await _translate_all(request.cues, source, request.options, progress)
    if progress:
        await progress({"stage": "validating", "status": "Checking translated cue coverage and subtitle quality...", "completed_cues": len(request.cues), "total_cues": len(request.cues), "percent": 96})

    warnings = _basic_quality_warnings(request.cues, translated)

    return TranslateResponse(
        source_language=source,
        confidence=confidence,
        translations=[TranslationItem(
            id=cue.id, translated_text=translated[cue.id]) for cue in request.cues],
        warnings=warnings
    )


async def event_stream(request: TranslateRequest):
    queue: asyncio.Queue = asyncio.Queue()

    async def publish(event: dict):
        await queue.put(event)

    async def worker():
        try:
            result = await translate_request(request, publish)
            await queue.put({"type": "complete", "stage": "complete", "status": "Translation completed successfully", "percent": 100, "completed_cues": len(request.cues), "total_cues": len(request.cues), "source_language": result.source_language, "confidence": result.confidence, "translations": [item.model_dump() for item in result.translations], "warnings": result.warnings})
        except Exception as e:
            await queue.put({"type": "error", "stage": "error", "status": str(e), "percent": 0})
        finally:
            await queue.put(None)

    task = asyncio.create_task(worker())

    try:
        yield f"data: {json.dumps({'type': 'status', 'stage': 'starting', 'status': 'Preparing translation...', 'percent': 0, 'total_cues': len(request.cues)}, ensure_ascii=False)}\n\n"

        while True:
            item = await queue.get()
            if item is None:
                break

            item.setdefault("type", "progress")
            yield f"data: {json.dumps(item, ensure_ascii=False)}\n\n"
    finally:
        if not task.done():
            task.cancel()
