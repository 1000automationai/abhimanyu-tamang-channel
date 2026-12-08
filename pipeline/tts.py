"""Voice-over per scene with word timings for captions.

Until the owner's cloned voice (Chatterbox on Modal) is connected, a placeholder
voice is used for test renders only. Set VOICE_ENGINE=chatterbox later.
"""
import asyncio
import json
import os
import subprocess

from . import config


def duration_seconds(path):
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "json", path],
        capture_output=True, text=True, check=True,
    ).stdout
    return float(json.loads(out)["format"]["duration"])


async def _edge(text, path, voice):
    import edge_tts

    try:
        com = edge_tts.Communicate(text, voice, rate="+6%", boundary="WordBoundary")
    except TypeError:
        com = edge_tts.Communicate(text, voice, rate="+6%")
    words = []
    with open(path, "wb") as f:
        async for chunk in com.stream():
            if chunk["type"] == "audio":
                f.write(chunk["data"])
            elif chunk["type"] == "WordBoundary":
                start = chunk["offset"] / 1e7
                words.append({"text": chunk["text"], "start": start, "end": start + chunk["duration"] / 1e7})
    return words


def even_words(text, dur):
    toks = text.split()
    step = dur / max(1, len(toks))
    return [{"text": t, "start": i * step, "end": (i + 1) * step} for i, t in enumerate(toks)]


def speak(text, path):
    """Writes an mp3 at path; returns (seconds, words)."""
    engine = os.getenv("VOICE_ENGINE", "placeholder")
    if engine == "placeholder":
        words = asyncio.run(_edge(text, path, config.PLACEHOLDER_VOICE))
    else:
        raise NotImplementedError("Cloned voice engine is connected after the voice sample arrives")
    dur = duration_seconds(path)
    if not words:
        words = even_words(text, dur)
    return dur, words
