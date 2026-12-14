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


_cb_model = None


def _chatterbox_model():
    """Owner's cloned voice: Chatterbox (MIT licence), runs on the free CPU runner."""
    global _cb_model
    if _cb_model is None:
        import torch
        from chatterbox.tts import ChatterboxTTS

        torch.set_num_threads(os.cpu_count() or 4)
        try:
            _cb_model = ChatterboxTTS.from_pretrained(device="cpu")
        except RuntimeError:
            orig = torch.load
            torch.load = lambda *a, **k: orig(*a, **{**k, "map_location": "cpu"})
            _cb_model = ChatterboxTTS.from_pretrained(device="cpu")
            torch.load = orig
        print("[tts] Chatterbox loaded (owner's voice)")
    return _cb_model


def _chunks(text, limit=260):
    """Split into sentence groups Chatterbox reads well (it drifts on very long inputs)."""
    import re

    sents = re.split(r"(?<=[.!?])\s+", text.strip())
    out, cur = [], ""
    for s in sents:
        if cur and len(cur) + len(s) + 1 > limit:
            out.append(cur)
            cur = s
        else:
            cur = (cur + " " + s).strip()
    if cur:
        out.append(cur)
    return out


def _chatterbox(text, path):
    import numpy as np
    import soundfile as sf

    model = _chatterbox_model()
    ref = os.environ["VOICE_REF"]
    sr = model.sr
    gap = np.zeros(int(sr * 0.18), dtype=np.float32)
    parts, words, t = [], [], 0.0
    for chunk in _chunks(text):
        wav = model.generate(chunk, audio_prompt_path=ref,
                             exaggeration=float(os.getenv("VOICE_EXAGGERATION", "0.55")),
                             cfg_weight=float(os.getenv("VOICE_CFG", "0.5")))
        a = wav.squeeze().cpu().numpy().astype(np.float32)
        dur = len(a) / sr
        toks = chunk.split()
        weights = [len(w) + 2 for w in toks]
        total = sum(weights) or 1
        pos = t
        for w, wt in zip(toks, weights):
            d = dur * wt / total
            words.append({"text": w, "start": pos, "end": pos + d})
            pos += d
        parts += [a, gap]
        t += dur + len(gap) / sr
    tmp = path + ".wav"
    sf.write(tmp, np.concatenate(parts), sr)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", tmp, "-af", "loudnorm=I=-16:TP=-1.5",
                    "-ar", "44100", "-b:a", "160k", path], check=True)
    os.remove(tmp)
    return words


def speak(text, path):
    """Writes an mp3 at path; returns (seconds, words)."""
    engine = os.getenv("VOICE_ENGINE", "placeholder")
    if engine == "chatterbox" and os.getenv("VOICE_REF"):
        words = _chatterbox(text, path)
    else:
        words = asyncio.run(_edge(text, path, config.PLACEHOLDER_VOICE))
    dur = duration_seconds(path)
    if not words:
        words = even_words(text, dur)
    return dur, words
