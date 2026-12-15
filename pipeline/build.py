"""Turn a checked script into Remotion props: voice per scene, short visual 'beats', screenshots, sound kit."""
import os
import re

from . import config, screens, sfx, tts

FPS = 30
GAP = 8  # silent frames after each scene
BEAT_MIN, BEAT_MAX = int(3.0 * FPS), int(6.0 * FPS)  # a new picture every 3-6 seconds keeps viewers watching

# simple keyword -> emoji map for the pop-up reaction badges
EMOJI = [
    (r"free|\$0|no cost|save money|cheap", "💸"), (r"money|earn|income|revenue|profit|paid", "💰"),
    (r"warning|risk|danger|careful|mistake|avoid|scam|unsafe|leak", "⚠️"), (r"secur|privacy|password|lock", "🔒"),
    (r"fast|speed|quick|seconds|instant", "⚡"), (r"time|hours|minutes|schedule", "⏱️"),
    (r"agent|robot|automat|bot", "🤖"), (r"voice|speak|talk|say", "🎙️"), (r"video|youtube|film|clip", "🎬"),
    (r"idea|tip|trick|secret|hack", "💡"), (r"step|setup|install|configure|click", "🛠️"),
    (r"search|research|find|browse|web", "🔎"), (r"email|inbox|message", "📧"), (r"data|sheet|spreadsheet|chart|numbers", "📊"),
    (r"launch|new|release|announce", "🚀"), (r"google|gemini", "✨"), (r"win|best|top|great|powerful", "🏆"),
    (r"question|why|how|what if|\?", "🤔"), (r"compare|versus|vs", "⚖️"), (r"phone|mobile|app|widget", "📱"),
]
STOP = set("the a an and or but to of in on for with is are was were be been it this that these those you your we our "
           "they their i me my at by from as so if then than just can will would could should into about over more "
           "most very really also not no yes do does did have has had what which who how when where why there here "
           "its it's all any each one two let's lets get got make made like".split())


def emoji_for(text):
    low = (text or "").lower()
    for pat, e in EMOJI:
        if re.search(pat, low):
            return e
    return "👉"


def keywords(text, n=3):
    """Words worth highlighting: numbers/prices first, then the longest meaningful words."""
    words = [w.strip(".,!?;:'\"()") for w in (text or "").split()]
    nums = [w for w in words if re.search(r"\d", w)]
    rest = sorted({w for w in words if w.lower() not in STOP and len(w) > 4 and not re.search(r"\d", w)},
                  key=len, reverse=True)
    return (nums + rest)[:n]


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


def _beats(words, frames):
    """Split a scene into beats of 3-6 s, cutting at punctuation when possible."""
    if not words:
        return [{"from": 0, "dur": frames, "text": ""}]
    beats, start, text = [], 0, []
    for i, w in enumerate(words):
        text.append(w["text"])
        length = w["e"] - start
        end_ok = w["text"][-1:] in ".,!?;:" and length >= BEAT_MIN
        if end_ok or length >= BEAT_MAX:
            nxt = words[i + 1]["s"] if i + 1 < len(words) else frames
            beats.append({"from": start, "dur": max(1, nxt - start), "text": " ".join(text)})
            start, text = nxt, []
    if text:
        if beats and frames - start < BEAT_MIN:  # tiny tail: merge into the previous beat
            beats[-1]["dur"] = frames - beats[-1]["from"]
            beats[-1]["text"] += " " + " ".join(text)
        else:
            beats.append({"from": start, "dur": max(1, frames - start), "text": " ".join(text)})
    beats[-1]["dur"] = frames - beats[-1]["from"]
    return beats


def _beat_visual(base, beat, k, scene_text):
    """Beat 0 shows the scene's own visual; later beats alternate a punchy 'kinetic' card and a fresh look
    at the main visual (zoomed screenshot, next bullet highlighted, counting number...)."""
    v = dict(base)
    t = v.get("type", "title")
    if k == 0:
        v["emoji"] = v.get("emoji") or emoji_for(scene_text)
        return v
    if k % 2 == 1 or t in ("title", "quote"):
        return {"type": "kinetic", "text": beat["text"], "marks": keywords(beat["text"]), "emoji": emoji_for(beat["text"]),
                "style": ["center", "split", "stack"][k % 3]}
    v["focus"] = k  # same visual, new camera angle / highlight
    return v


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
        w = [{"text": x["text"], "s": int(x["start"] * FPS), "e": int(x["end"] * FPS)} for x in words]
        built.append({
            "from": frame,
            "durationInFrames": frames,
            "audio": rel,
            "chapterIndex": chap,
            "mood": s.get("mood") or "serious",
            "text": text,
            "visual": s.get("visual") or {"type": "title", "heading": ""},
            "words": w,
            "beats": _beats(w, frames),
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
                v["image"], v["imgW"], v["imgH"] = shots[v["url"]]
            else:  # page did not load -> fall back to a title card
                sc["visual"] = {"type": "title", "heading": v.get("heading", ""), "sub": ""}
    for sc in scenes:  # beats are made after screenshots are known
        sc["beats"] = [dict(b, visual=_beat_visual(sc["visual"], b, k, sc["text"])) for k, b in enumerate(sc["beats"])]
    return shots


def long_props(script):
    kit = sfx.build()
    scenes, total = _voice_and_time(_scene_list(script), "long")
    shots = _attach_screens(scenes)
    names = [c.get("name", f"Part {i + 1}") for i, c in enumerate(script.get("chapters", []))]
    chapters = []
    for i, name in enumerate(names):
        own = [s for s in scenes if s["chapterIndex"] == i]
        if own:
            chapters.append({"name": name, "start": own[0]["from"], "end": own[-1]["from"] + own[-1]["durationInFrames"]})
    first_shot = next(iter(shots.values()), None)
    return {
        "fps": FPS, "totalFrames": total, "channel": config.CHANNEL_NAME, "handle": config.HANDLE,
        "disclosure": config.DISCLOSURE, "chapters": chapters, "scenes": scenes, "sfx": kit,
        "presenter": None,  # becomes the lip-synced presenter clip once the owner's video is ready
        "heroImage": first_shot[0] if first_shot else None,
    }


def reel_props(reel, i):
    kit = sfx.build()
    scenes, total = _voice_and_time([(0, s) for s in reel.get("scenes", [])], f"reel{i}")
    _attach_screens(scenes)
    return {
        "fps": FPS, "totalFrames": total, "channel": config.CHANNEL_NAME, "handle": config.HANDLE,
        "disclosure": config.DISCLOSURE, "title": reel.get("title", ""), "chapters": [], "scenes": scenes,
        "presenter": None, "sfx": kit,
    }


def thumb_props(script, long_props_=None):
    return {"text": script.get("thumbnail_text", ""), "title": script.get("title", ""), "channel": config.CHANNEL_NAME,
            "image": (long_props_ or {}).get("heroImage"), "emoji": emoji_for(script.get("title", ""))}


def chapter_timestamps(props):
    lines = []
    for c in props["chapters"]:
        sec = c["start"] // FPS
        lines.append(f"{sec // 60:02d}:{sec % 60:02d} {c['name']}")
    if lines and not lines[0].startswith("00:00"):
        lines.insert(0, "00:00 Intro")
    return lines
