from lingua import LanguageDetectorBuilder

_DETECTOR = LanguageDetectorBuilder.from_all_languages(
).with_preloaded_language_models().build()


def detect_language(text: str) -> tuple[str, float]:
    """
    Detects the language of the given text and returns the language code and confidence score.

    Args:
        text (str): The text to detect the language for.

    Returns:
        tuple[str, float]: A tuple containing the language code and confidence score.
    """
    sample = "\n".join(part.strip()
                       for part in text.splitlines() if part.strip())
    if len(sample) < 12:
        return "unknown", 0.0

    values = _DETECTOR.compute_language_confidence_values(sample)
    if not values:
        return "unknown", 0.0

    top = values[0]

    return top.language.name.replace("_", " ").title(), round(float(top.value), 3)
