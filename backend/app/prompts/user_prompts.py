import json


def make_subtitle_user_prompt(batch, previous, following, source_language, options):
    """
    Constructs a user prompt for subtitle translation.

    Args:
        batch (list): A list of subtitle cues to be translated.
        previous (list): A list of previous subtitle cues for context.
        following (list): A list of following subtitle cues for context.
        source_language (str): The source language of the subtitles.
        options (dict): Additional options for translation.

    Returns:
        json: The constructed user prompt.
    """
    payload = {
        "task": "Translate subtitle dialogue into natural Sri Lankan Sinhala.",
        "source_language": source_language,
        "target_language": "Sinhala (Sri Lanka)",
        "style": options.style,
        "preserve_natural_english_code_switching": options.preserve_english,
        "profanity_policy": options.profanity,
        "character_notes": options.character_notes,
        "glossary": options.glossary,
        "previous_context_read_only": [{"id": c.id, "text": c.text} for c in previous],
        "translate_these_cues": [{"id": c.id, "text": c.text} for c in batch],
        "following_context_read_only": [{"id": c.id, "text": c.text} for c in following],
        "required_output_schema": {"translations": [{"id": "integer", "translated_text": "string"}]}
    }

    return json.dumps(payload, ensure_ascii=False)
