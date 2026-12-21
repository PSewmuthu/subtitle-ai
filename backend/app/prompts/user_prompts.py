import json

STYLE_INSTRUCTIONS = {
    "natural": "Natural spoken Sinhala, as in a well-localized modern Sri Lankan film or TV drama.",
    "casual": "Relaxed, colloquial and informal. Short, snappy phrasing; everyday slang is welcome.",
    "formal": "Polite and respectful. Use formal address (ඔබ-level) and careful verb forms where speakers are formal, but stay readable, never archaic.",
    "cinematic": "Dramatic and emotionally rich while still spoken Sinhala. Keep the punch and rhythm of each line.",
}

PROFANITY_INSTRUCTIONS = {
    "contextual": "Do not censor. Give a natural Sinhala equivalent of the same force; do not intensify or soften.",
    "soften": "Replace strong profanity with milder natural Sinhala that keeps the emotion (frustration, anger).",
    "censor": "Do not output profane words. Use a mild expression or mask the word (e.g. first letter + ***) while keeping the meaning.",
}

# Reading-speed budget used as a soft cap. Sinhala code points include vowel signs,
# so this is intentionally generous.
_CHARS_PER_SECOND = 14
_MIN_CHARS, _MAX_CHARS = 24, 84


def char_budget(cue) -> int:
    seconds = max(0.0, (cue.end_ms - cue.start_ms) / 1000)
    return max(_MIN_CHARS, min(_MAX_CHARS, round(seconds * _CHARS_PER_SECOND)))


def _cue_row(cue, with_budget: bool = False) -> dict:
    row = {"id": cue.id, "text": cue.text}
    if with_budget:
        row["max_chars"] = char_budget(cue)
    return row


def make_subtitle_user_prompt(batch, previous, following, source_language, options, bible=None):
    """
    Builds the user message for one batch.

    Order matters for speed: everything that is identical for every batch of a job
    (instructions, bible, glossary) comes first so providers with prompt caching can
    reuse it; the part that changes per batch comes last.
    """
    payload = {
        "task": "Translate the cues in translate_these_cues into natural Sri Lankan Sinhala.",
        "source_language": source_language,
        "target_language": "Sinhala (Sri Lanka)",
        "style_instruction": STYLE_INSTRUCTIONS.get(options.style, STYLE_INSTRUCTIONS["natural"]),
        "profanity_instruction": PROFANITY_INSTRUCTIONS.get(options.profanity, PROFANITY_INSTRUCTIONS["contextual"]),
        "preserve_natural_english_code_switching": options.preserve_english,
        "character_notes": options.character_notes,
        "glossary": options.glossary,
        "story_bible": bible or {},
        "previous_context_read_only": [_cue_row(c) for c in previous],
        "following_context_read_only": [_cue_row(c) for c in following],
        "translate_these_cues": [_cue_row(c, with_budget=True) for c in batch],
        "required_output": 'JSON object {"<id>": "<Sinhala text>"} with exactly the ids of translate_these_cues',
    }

    return json.dumps(payload, ensure_ascii=False)


def make_bible_user_prompt(source_language, excerpt: str, options) -> str:
    return json.dumps({
        "source_language": source_language,
        "character_notes_from_user": options.character_notes,
        "glossary_from_user": options.glossary,
        "dialogue_excerpts": excerpt,
    }, ensure_ascii=False)


def make_review_user_prompt(rows: list[dict], source_language, options, bible=None) -> str:
    """rows: [{"id", "source", "draft", "max_chars"}]"""
    return json.dumps({
        "source_language": source_language,
        "style_instruction": STYLE_INSTRUCTIONS.get(options.style, STYLE_INSTRUCTIONS["natural"]),
        "profanity_instruction": PROFANITY_INSTRUCTIONS.get(options.profanity, PROFANITY_INSTRUCTIONS["contextual"]),
        "preserve_natural_english_code_switching": options.preserve_english,
        "character_notes": options.character_notes,
        "glossary": options.glossary,
        "story_bible": bible or {},
        "cues_to_review": rows,
        "required_output": 'JSON object {"<id>": "<corrected Sinhala text>"} containing only cues that need changes; {} if none',
    }, ensure_ascii=False)
