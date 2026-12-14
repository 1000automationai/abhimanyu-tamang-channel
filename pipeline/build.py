"""Turn a checked script into Remotion props: voice per scene, timings, screenshots."""
import os

from . import config, screens, tts

FPS = 30
GAP = 8  # silent frames after each scene


def _scene_list(script):
    out = []
    for s in script.get("hook", []):
        out.append((-1, s))
    for i, c in enumerate(script.get("chapters", [])):
        for s in c.get("scenes", []):
            out.append((i, s))
    n = len(script.get("chapters", []))
    for s in script.get("outro", []):
        out.append((n, s))
    return out


def _voice_and_time(scenes, prefix):
    audio_dir = os.path.join(config.PUBLIC_DIR, "audio")
    os.makedirs(audio_dir, exist_ok=True)
    frame, built = 0, []
    for idx, (chap, s) in enumerate(scenes):
        text = (s.get("narration") or "").strip()
        if not text:
            continue
        rel = f"audio/{prefix}_{idx:03d}.mp3"
        dur, words = tts.speak(text, os.path.join(config.PUBLIC_DIR, rel), s.get("mood"))
        frames = int(dur * FPS) + GAP
        built.append({
            "from": frame,
            "durationInFrames": frames,
            "audio": rel,
            "chapterIndex": chap,
            "visual": s.get("visual") or {"type": "title", "heading": ""},
            "words": [{"text": w["text"], "s": int(w["start"] * FPS), "e": int(w["end"] * FPS)} for w in words],
        })
        frame += frames
    return built, frame


def _attach_screens(scenes):
    urls = sorted({sc["visual"].get("url") for sc in scenes
                   if sc["visual"].get("type") == "screen" and str(sc["visual"].get("url", "")).startswith("http")})
    shots = screens.capture(urls)
    for sc in scenes:
        v = sc["visual"]
        if v.get("type") == "screen":
            if v.get("url") in shots:
                v["image"] = shots[v["url"]]
            else:  # page did not load -> fall back to a title card
                sc["visual"] = {"type": "title", "heading": v.get("heading", ""), "sub": v.get("url", "")}


def long_props(script):
    scenes, total = _voice_and_time(_scene_list(script), "long")
    _attach_screens(scenes)
    names = [c.get("name", f"Part {i + 1}") for i, c in enumerate(script.get("chapters", []))]
    chapters = []
    for i, name in enumerate(names):
        own = [s for s in scenes if s["chapterIndex"] == i]
        if own:
            chapters.append({"name": name, "start": own[0]["from"], "end": own[-1]["from"] + own[-1]["durationInFrames"]})
    return {
        "fps": FPS, "totalFrames": total, "channel": config.CHANNEL_NAME, "handle": config.HANDLE,
        "disclosure": config.DISCLOSURE, "chapters": chapters, "scenes": scenes,
        "presenter": None,  # becomes the lip-synced presenter clip once the owner's video is ready
    }


def reel_props(reel, i):
    scenes, total = _voice_and_time([(0, s) for s in reel.get("scenes", [])], f"reel{i}")
    _attach_screens(scenes)
    return {
        "fps": FPS, "totalFrames": total, "channel": config.CHANNEL_NAME, "handle": config.HANDLE,
        "disclosure": config.DISCLOSURE, "title": reel.get("title", ""), "chapters": [], "scenes": scenes,
        "presenter": None,
    }


def thumb_props(script):
    return {"text": script.get("thumbnail_text", ""), "title": script.get("title", ""), "channel": config.CHANNEL_NAME}


def chapter_timestamps(props):
    lines = []
    for c in props["chapters"]:
        sec = c["start"] // FPS
        lines.append(f"{sec // 60:02d}:{sec % 60:02d} {c['name']}")
    if lines and not lines[0].startswith("00:00"):
        lines.insert(0, "00:00 Intro")
    return lines
