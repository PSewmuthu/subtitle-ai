import re
import pysubs2
from pathlib import Path
from app.models.file_models import SubtitleCue
from app.core.constants import SUPPORTED_SUBTITLE_FORMATS


def parse_subtitle(data: bytes, filename: str, max_cues: int) -> tuple[list[SubtitleCue], str]:
    """
    Parses subtitle data and returns a list of SubtitleCue objects.

    Args:
        data (bytes): The subtitle file data.
        filename (str): The name of the subtitle file.
        max_cues (int): The maximum number of cues to return.

    Returns:
        tuple[list[SubtitleCue], str]: A tuple containing a list of SubtitleCue objects and the subtitle format.
    """
    ext = Path(filename).suffix.lower()
    if ext not in SUPPORTED_SUBTITLE_FORMATS:
        raise ValueError(
            f"Unsupported subtitle format. Upload .srt, .vtt, .ass, or .ssa files only.")

    try:
        content = data.decode("utf-8-sig")
    except UnicodeDecodeError:
        content = data.decode("utf-8", errors="replace")

    subs = pysubs2.SSAFile.from_string(
        content, format_=SUPPORTED_SUBTITLE_FORMATS[ext])
    cues = []

    for index, line in enumerate(subs, start=1):
        text = line.text.replace(r"\N", "\n").replace(r"\n", "\n").strip()
        cues.append(SubtitleCue(id=index, text=text,
                    start_ms=int(line.start), end_ms=int(line.end)))

    if not cues:
        raise ValueError("No valid subtitle cues found in the uploaded file.")

    if len(cues) > max_cues:
        raise ValueError(
            f"Subtitle file exceeds the maximum allowed cues of {max_cues}.")

    return cues, SUPPORTED_SUBTITLE_FORMATS[ext]


def render_subtitle(cues: list[SubtitleCue], translations: dict[int, str], format: str) -> str:
    """
    Renders a list of SubtitleCue objects into a subtitle file format.

    Args:
        cues (list[SubtitleCue]): A list of SubtitleCue objects.
        translations (dict[int, str]): A dictionary mapping cue IDs to translated text.
        format (str): The subtitle format to render (e.g., "srt", "vtt", "ass", "ssa").

    Returns:
        str: The rendered subtitle content as a string.
    """
    subs = pysubs2.SSAFile()

    for cue in cues:
        translated_text = translations.get(
            cue.id, cue.text).replace("\n", r"\N")
        subs.events.append(pysubs2.SSAEvent(
            start=cue.start_ms, end=cue.end_ms, text=translated_text))

    return subs.to_string(format=format)


def safe_filename(filename: str) -> str:
    """
    Sanitizes a filename by removing potentially unsafe characters.

    Args:
        filename (str): The original filename.

    Returns:
        str: The sanitized filename.
    """
    base = Path(filename or "subtitle.srt").name
    base = re.sub(r"[^\w.() -]", "_", base).strip(" .")

    return base or "subtitle.srt"
