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


# expression per mood: (exaggeration, cfg_weight). Lower cfg = slower, calmer pacing.
MOODS = {
    "excited": (0.85, 0.30),
    "curious": (0.65, 0.32),
    "warning": (0.70, 0.35),
    "serious": (0.50, 0.38),
    "calm": (0.40, 0.40),
}
TEMPO = float(os.getenv("VOICE_TEMPO", "0.92"))  # 0.92 = 8% slower, pitch unchanged
PAUSE = float(os.getenv("VOICE_PAUSE", "0.32"))  # seconds between sentence groups


def _chatterbox(text, path, mood=None):
    import numpy as np
    import soundfile as sf

    model = _chatterbox_model()
    ref = os.environ["VOICE_REF"]
    sr = model.sr
    gap = np.zeros(int(sr * PAUSE), dtype=np.float32)
    exag, cfg = MOODS.get((mood or "").lower(), (0.6, 0.35))
    parts, words, t = [], [], 0.0
    for chunk in _chunks(text):
        wav = model.generate(chunk, audio_prompt_path=ref, exaggeration=exag, cfg_weight=cfg)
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
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", tmp, "-af", f"atempo={TEMPO},loudnorm=I=-16:TP=-1.5",
                    "-ar", "44100", "-b:a", "160k", path], check=True)
    os.remove(tmp)
    for w in words:  # captions follow the slowed-down audio
        w["start"] /= TEMPO
        w["end"] /= TEMPO
    return words


_kokoro = {}

# Kokoro (Apache-2.0): small, realistic, fast on CPU. Voice ids e.g. am_michael, bm_george, af_heart.
# Owner wants a deeper, steady voice: small speed changes per mood, pitch lowered a little (tempo kept).
KOKORO_SPEED = {"excited": 1.0, "curious": 0.97, "warning": 0.95, "serious": 0.95, "calm": 0.93}
PITCH = float(os.getenv("VOICE_PITCH", "0.93"))  # 1.0 = natural; 0.93 = about 1.3 semitones deeper


def _kokoro_say(text, path, mood=None, voice=None):
    import numpy as np
    import soundfile as sf
    from kokoro import KPipeline

    voice = voice or os.getenv("VOICE_NAME", "am_michael")
    lang = "b" if voice.startswith("b") else "a"
    if lang not in _kokoro:
        _kokoro[lang] = KPipeline(lang_code=lang)
    base = float(os.getenv("VOICE_SPEED", "0.95"))
    speed = base * KOKORO_SPEED.get((mood or "").lower(), 1.0) / 0.95
    sr = 24000
    gap = np.zeros(int(sr * PAUSE), dtype=np.float32)
    parts, words, t = [], [], 0.0
    for chunk in _chunks(text, limit=300):
        for res in _kokoro[lang](chunk, voice=voice, speed=speed):
            audio = res.audio if hasattr(res, "audio") else res[2]
            a = np.asarray(audio.cpu().numpy() if hasattr(audio, "cpu") else audio, dtype=np.float32)
            toks = getattr(res, "tokens", None) or []
            timed = [tk for tk in toks if getattr(tk, "start_ts", None) is not None and tk.text.strip()]
            if timed:
                for tk in timed:
                    words.append({"text": tk.text, "start": t + tk.start_ts, "end": t + (tk.end_ts or tk.start_ts + 0.2)})
            else:
                dur = len(a) / sr
                ws = (res.graphemes if hasattr(res, "graphemes") else chunk).split()
                tot = sum(len(w) + 2 for w in ws) or 1
                pos = t
                for w in ws:
                    d = dur * (len(w) + 2) / tot
                    words.append({"text": w, "start": pos, "end": pos + d})
                    pos += d
            parts += [a]
            t += len(a) / sr
        parts.append(gap)
        t += len(gap) / sr
    tmp = path + ".wav"
    sf.write(tmp, np.concatenate(parts), sr)
    deepen = f"asetrate={sr}*{PITCH},aresample={sr},atempo={1 / PITCH:.5f}," if PITCH != 1.0 else ""
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", tmp, "-af", deepen + "bass=g=2:f=120,loudnorm=I=-16:TP=-1.5",
                    "-ar", "44100", "-b:a", "160k", path], check=True)
    os.remove(tmp)
    # join punctuation-only tokens onto the previous word for cleaner captions
    clean = []
    for w in words:
        if clean and all(ch in ".,!?;:'\")-" for ch in w["text"]):
            clean[-1]["text"] += w["text"]
            clean[-1]["end"] = w["end"]
        else:
            clean.append(w)
    return clean


def speak(text, path, mood=None):
    """Writes an mp3 at path; returns (seconds, words)."""
    engine = os.getenv("VOICE_ENGINE", "kokoro")
    if engine == "kokoro":
        words = _kokoro_say(text, path, mood)
    elif engine == "chatterbox" and os.getenv("VOICE_REF"):
        words = _chatterbox(text, path, mood)
    else:
        words = asyncio.run(_edge(text, path, config.PLACEHOLDER_VOICE))
    dur = duration_seconds(path)
    if not words:
        words = even_words(text, dur)
    return dur, words
