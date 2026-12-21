import re
import json
import asyncio
from typing import Any
from app.core.config import settings
from app.core.constants import RETRYABLE_STATUS_CODES
from app.models.file_models import SubtitleCue
from app.models.translate_models import TranslateOptions, TranslationItem
from app.schemas.translate_schemas import TranslateRequest, TranslateResponse
from app.prompts.system_prompts import (
    SUBTITLE_SYSTEM_PROMPT, BIBLE_SYSTEM_PROMPT, REVIEW_SYSTEM_PROMPT)
from app.prompts.user_prompts import (
    make_subtitle_user_prompt, make_bible_user_prompt, make_review_user_prompt, char_budget)
from app.services.language_services import detect_language
from app.services.llm_services import TranslationError, ProgressCallback, LLM, RateGate

_SINHALA = re.compile(r"[\u0D80-\u0DFF]")
_LEADING_TAGS = re.compile(r"^(?:\s*\{[^}]*\})+")
_TAGS = re.compile(r"\{[^}]*\}|<[^>]+>")

# If more than this share of a file's cues could not be translated because the
# provider kept failing, the file is reported as failed instead of half-translated.
_MAX_FAILED_SHARE = 0.15


class FatalTranslationError(TranslationError):
    """Retrying cannot help (bad key, unknown model, daily quota used up...)."""


# Parsing helpers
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
        raise ValueError("Expected a JSON object from the model.")

    return parsed


def _parse_id_text_map(content: str) -> dict[int, str]:
    """
    Accepts the compact shape {"12": "text"} and, for robustness with weaker
    models, {"translations": [{"id": 12, "translated_text": "text"}]}.
    Never raises: unusable output simply yields an empty dict.
    """
    try:
        obj = _extract_json_object(content)
    except Exception:
        return {}

    for wrapper in ("translations", "fixes"):
        if wrapper in obj and isinstance(obj[wrapper], (dict, list)):
            obj = obj[wrapper]
            break

    pairs: list[tuple[Any, Any]] = []
    if isinstance(obj, dict):
        pairs = list(obj.items())
    elif isinstance(obj, list):
        for row in obj:
            if isinstance(row, dict) and "id" in row:
                pairs.append(
                    (row["id"], row.get("translated_text", row.get("text"))))

    out: dict[int, str] = {}
    for key, value in pairs:
        try:
            cue_id = int(str(key).strip())
        except ValueError:
            continue
        if isinstance(value, dict):
            value = value.get("translated_text", value.get("text"))
        if isinstance(value, (str, int, float)):
            out[cue_id] = str(value).strip()

    return out


def _letters(text: str) -> int:
    return sum(1 for ch in text if ch.isalpha())


def _needs_translation(text: str) -> bool:
    """Empty cues, music notes and pure numbers are copied through unchanged."""
    return _letters(text) > 0


def _looks_untranslated(source: str, output: str, source_language: str) -> bool:
    if source_language.lower().startswith("sinhala"):
        return False
    return _letters(source) >= 6 and not _SINHALA.search(output)


def _split_leading_tags(text: str) -> tuple[str, str]:
    """ASS override blocks such as {\\an8} are removed before translation and put back after."""
    match = _LEADING_TAGS.match(text)
    if not match:
        return "", text
    return match.group(0), text[match.end():].lstrip()


# Batching
def _make_batches(cues: list[SubtitleCue], size: int, max_chars: int) -> list[list[SubtitleCue]]:
    """Groups consecutive cues, capped by count and by total source characters."""
    batches: list[list[SubtitleCue]] = []
    current: list[SubtitleCue] = []
    chars = 0

    for cue in cues:
        if current and (len(current) >= size or chars + len(cue.text) > max_chars):
            batches.append(current)
            current, chars = [], 0
        current.append(cue)
        chars += len(cue.text)

    if current:
        batches.append(current)

    return batches


# LLM calls
def _is_fatal(error: Exception) -> bool:
    if isinstance(error, FatalTranslationError) or (
            isinstance(error, TranslationError) and "DAILY" in str(error)):
        return True
    status = getattr(error, "status_code", None)
    return status is not None and status not in RETRYABLE_STATUS_CODES


async def _call_models(
    llm: LLM, prompt: str, system_prompt: str, max_tokens: int | None,
    progress: ProgressCallback | None, batch_number: int, total_batches: int,
    use_fallback: bool = True,
) -> str:
    """Primary model with retries, then the optional fallback model."""
    models = [(settings.llm_model_name, settings.llm_retry_attempts)]
    if use_fallback and settings.llm_fallback_model_name and settings.llm_fallback_model_name != settings.llm_model_name:
        models.append((settings.llm_fallback_model_name,
                       settings.llm_fallback_retry_attempts))

    errors: list[Exception] = []
    for model, attempts in models:
        try:
            return await llm.generate_with_retry(
                model, prompt, attempts, progress, batch_number, total_batches,
                system_prompt=system_prompt, max_tokens=max_tokens)
        except Exception as e:
            errors.append(e)

    message = ("LLM could not answer after retry attempts. The free model can still be "
               "rate-limited or temporarily unavailable. " + " | ".join(str(e) for e in errors))
    if all(_is_fatal(e) for e in errors):
        raise FatalTranslationError(message)
    raise TranslationError(message)


async def _build_bible(
    llm: LLM, cues: list[SubtitleCue], source_language: str, options: TranslateOptions,
) -> dict | None:
    """
    One extra request that reads the whole script (sampled if long) and fixes names,
    genders, address forms and recurring terms up front. Every batch then gets the same
    bible, so consistency no longer depends on batches being translated in order.
    """
    lines = [c.text.replace("\n", " ") for c in cues if _needs_translation(c.text)]
    budget = settings.llm_bible_max_chars
    if sum(len(x) + 1 for x in lines) <= budget:
        excerpt = "\n".join(lines)
    else:
        windows = 8
        per_window = budget // windows
        step = len(lines) / windows
        parts = []
        for w in range(windows):
            start = int(w * step)
            taken, size = [], 0
            for line in lines[start:int(start + step)]:
                if size + len(line) > per_window:
                    break
                taken.append(line)
                size += len(line) + 1
            parts.append("\n".join(taken))
        excerpt = "\n---\n".join(parts)

    try:
        content = await _call_models(
            llm, make_bible_user_prompt(source_language, excerpt, options),
            BIBLE_SYSTEM_PROMPT, 3000, None, 0, 0)
        bible = _extract_json_object(content)
    except FatalTranslationError:
        raise
    except Exception:
        return None  # the bible is a bonus; translation works without it

    characters = bible.get("characters")
    if isinstance(characters, list):
        bible["characters"] = characters[:15]
    terms = bible.get("terms")
    if isinstance(terms, dict):
        # The user's own glossary always wins.
        bible["terms"] = {k: v for k, v in list(terms.items())[:25]
                          if k not in options.glossary}
    return bible


async def _translate_group(
    llm: LLM, group: list[SubtitleCue], previous: list[SubtitleCue], following: list[SubtitleCue],
    source_language: str, options: TranslateOptions, bible: dict | None,
    progress: ProgressCallback | None, batch_number: int, total_batches: int,
) -> tuple[dict[int, str], list[int]]:
    """
    Translates one batch. Missing / empty / untranslated cues are re-requested on their
    own (smaller request) instead of failing the whole file.
    Returns (translations, ids that could not be translated).
    """
    result: dict[int, str] = {}
    pending = [c for c in group if _needs_translation(c.text)]
    source = {c.id: c.text for c in group}

    for _ in range(1 + settings.llm_repair_rounds):
        if not pending:
            break

        prompt = make_subtitle_user_prompt(
            pending, previous, following, source_language, options, bible)
        try:
            content = await _call_models(
                llm, prompt, SUBTITLE_SYSTEM_PROMPT, None, progress, batch_number, total_batches)
        except FatalTranslationError:
            raise
        except TranslationError:
            break  # provider kept failing: leave these cues pending (reported by the caller)

        for cue_id, text in _parse_id_text_map(content).items():
            if (cue_id in source and text
                    and not _looks_untranslated(source[cue_id], text, source_language)):
                result[cue_id] = text

        pending = [c for c in pending if c.id not in result]

    return result, [c.id for c in pending]


async def _review_group(
    llm: LLM, group: list[SubtitleCue], drafts: dict[int, str], source_language: str,
    options: TranslateOptions, bible: dict | None,
    progress: ProgressCallback | None, batch_number: int, total_batches: int,
) -> dict[int, str]:
    """Second opinion on one batch. Returns only the cues that were improved."""
    rows = [{"id": c.id, "source": c.text, "draft": drafts[c.id], "max_chars": char_budget(c)}
            for c in group if c.id in drafts]
    if not rows:
        return {}

    try:
        content = await _call_models(
            llm, make_review_user_prompt(rows, source_language, options, bible),
            REVIEW_SYSTEM_PROMPT, None, progress, batch_number, total_batches)
    except FatalTranslationError:
        raise
    except TranslationError:
        return {}  # keep the drafts; the review is a bonus

    source = {c.id: c.text for c in group}
    fixes = {}
    for cue_id, text in _parse_id_text_map(content).items():
        if (cue_id in drafts and text and text != drafts[cue_id]
                and not _looks_untranslated(source[cue_id], text, source_language)):
            fixes[cue_id] = text

    return fixes


# Orchestration
async def _translate_all(
    cues: list[SubtitleCue],
    source_language: str,
    options: TranslateOptions,
    progress: ProgressCallback | None = None,
    notes: list[str] | None = None,
) -> dict[int, str]:
    notes = notes if notes is not None else []
    gate = RateGate(settings.llm_requests_per_minute)
    llm = LLM(SUBTITLE_SYSTEM_PROMPT, gate=gate)

    # Work on tag-free text; the ASS override blocks are restored at the end.
    tags: dict[int, str] = {}
    work: list[SubtitleCue] = []
    for cue in cues:
        lead, body = _split_leading_tags(cue.text)
        if lead:
            tags[cue.id] = lead
        work.append(cue.model_copy(update={"text": body}))

    result: dict[int, str] = {}
    failed_ids: list[int] = []

    try:
        bible = None
        if options.quality != "fast" and len(work) >= 30:
            if progress:
                await progress({"stage": "analyzing", "status": "Reading the whole script to fix names and speaking styles...", "completed_cues": 0, "total_cues": len(cues), "percent": 2})
            bible = await _build_bible(llm, work, source_language, options)
            if bible is None:
                notes.append(
                    "Story bible could not be created, so names and tone were not pre-aligned across batches.")

        batches = _make_batches(
            work, options.batch_size, settings.llm_batch_max_chars)
        total_batches = len(batches)
        index_of = {c.id: i for i, c in enumerate(work)}
        semaphore = asyncio.Semaphore(max(1, settings.llm_concurrency))
        done_cues = 0
        done_batches = 0
        review_changes = 0

        async def run(batch_number: int, group: list[SubtitleCue]):
            nonlocal done_cues, done_batches, review_changes
            start = index_of[group[0].id]
            end = index_of[group[-1].id] + 1
            ctx = options.context_cues
            previous = work[max(0, start - ctx):start]
            following = work[end:min(len(work), end + ctx)]

            async with semaphore:
                translated, missing = await _translate_group(
                    llm, group, previous, following, source_language, options, bible,
                    progress, batch_number, total_batches)

                if options.quality == "best" and translated:
                    fixes = await _review_group(
                        llm, group, translated, source_language, options, bible,
                        progress, batch_number, total_batches)
                    translated.update(fixes)
                    review_changes += len(fixes)

            result.update(translated)
            failed_ids.extend(missing)
            done_cues += len(group)
            done_batches += 1
            if progress:
                await progress({"stage": "translating", "status": f"Translated {done_cues} of {len(cues)} subtitle lines", "batch": done_batches, "total_batches": total_batches, "completed_cues": done_cues, "total_cues": len(cues), "percent": round(5 + (done_cues / len(cues)) * 85)})

        if progress:
            await progress({"stage": "translating", "status": f"Translating {total_batches} batches in parallel...", "batch": 0, "total_batches": total_batches, "completed_cues": 0, "total_cues": len(cues), "percent": 5})

        tasks = [asyncio.create_task(run(n, g))
                 for n, g in enumerate(batches, start=1)]
        try:
            for finished in asyncio.as_completed(tasks):
                await finished
        except BaseException:
            for t in tasks:
                t.cancel()
            await asyncio.gather(*tasks, return_exceptions=True)
            raise

        if options.quality == "best":
            notes.append(f"Review pass improved {review_changes} lines.")
    finally:
        await llm.close()

    if failed_ids:
        share = len(failed_ids) / max(1, len(cues))
        if share > _MAX_FAILED_SHARE:
            raise TranslationError(
                f"{len(failed_ids)} of {len(cues)} subtitle lines could not be translated "
                "(the provider kept failing or returning unusable output). "
                "Try again later, lower LLM_CONCURRENCY, or use a different model.")
        ids = sorted(failed_ids)
        notes.append(
            f"{len(ids)} lines could not be translated and keep the original text. Cue IDs: {ids[:20]}.")

    # Restore tags; copy through cues that have nothing to translate.
    final: dict[int, str] = {}
    for cue in cues:
        body = result.get(cue.id)
        if body is None:
            final[cue.id] = cue.text
            continue
        lead = tags.get(cue.id, "")
        final[cue.id] = lead + body if lead and lead not in body else body

    return final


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

    def too_long(cue: SubtitleCue) -> bool:
        text = _TAGS.sub("", translations.get(cue.id, ""))
        lines = text.split("\n")
        return (len(lines) > 2 or max((len(x) for x in lines), default=0) > 60
                or len(text) > char_budget(cue) * 1.5)

    long = [cue.id for cue in cues if too_long(cue)]
    if long:
        warnings.append(
            f"{len(long)} translated cues are long and may need subtitle readability review: {long[:10]}."
        )

    changed = [cue.id for cue in cues
               if sorted(_TAGS.findall(cue.text)) != sorted(_TAGS.findall(translations.get(cue.id, "")))]
    if changed:
        warnings.append(
            f"Formatting tags (italics, positioning) differ from the source in {len(changed)} cues: {changed[:10]}.")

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
    notes: list[str] = []
    translated = await _translate_all(request.cues, source, request.options, progress, notes)
    if progress:
        await progress({"stage": "validating", "status": "Checking translated cue coverage and subtitle quality...", "completed_cues": len(request.cues), "total_cues": len(request.cues), "percent": 96})

    warnings = notes + _basic_quality_warnings(request.cues, translated)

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
