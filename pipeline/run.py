"""Daily run: research -> topic -> script -> safety -> voice -> graphics -> render -> reels -> upload."""
import argparse
import datetime as dt
import json
import os
import shutil
import subprocess
import sys

from . import build, config, ideas, research, safety, script_writer, youtube


def load_history():
    if os.path.exists(config.STATE_FILE):
        return json.load(open(config.STATE_FILE, encoding="utf-8"))
    return []


def save_history(h):
    os.makedirs(os.path.dirname(config.STATE_FILE), exist_ok=True)
    json.dump(h, open(config.STATE_FILE, "w", encoding="utf-8"), indent=2, ensure_ascii=False)


def remotion(args):
    cmd = ["npx", "remotion"] + args
    print("[render]", " ".join(cmd))
    subprocess.run(cmd, cwd=config.VIDEO_DIR, check=True)


def write_json(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    json.dump(data, open(path, "w", encoding="utf-8"), ensure_ascii=False)
    return path


def description(script, props):
    lines = [
        "Official links for every tool in this video are listed under SOURCES below.",
        "",
        script.get("description_summary", ""),
        "",
        "CHAPTERS",
        *build.chapter_timestamps(props),
        "",
        "SOURCES",
        *[f"- {s.get('claim', '')}: {s.get('url', '')}" for s in {x.get('url'): x for x in script.get("sources", []) if x.get('url')}.values()][:15],
        "",
        "DISCLOSURE",
        f"{config.DISCLOSURE}. Script, voice and visuals are made with AI tools and checked by an automated review.",
        "Prices and availability of tools change; always check official sites.",
        "Educational content only. Not financial, legal or investment advice. Results vary.",
        "",
        " ".join(script.get("hashtags", [])[:3]),
    ]
    return "\n".join(lines)


def render_all(script, a):
    """Voice + visuals + render for the long video, thumbnail and reels. Returns file paths and props."""
    # Long video
    props = build.long_props(script)
    pfile = write_json(os.path.join(config.VIDEO_DIR, "props", "long.json"), props)
    video = os.path.join(config.OUT_DIR, "long.mp4")
    remotion(["render", "src/index.ts", "Main", video, f"--props={pfile}", "--concurrency=100%"])
    thumb = os.path.join(config.OUT_DIR, "thumbnail.png")
    tfile = write_json(os.path.join(config.VIDEO_DIR, "props", "thumb.json"), build.thumb_props(script, props))
    remotion(["still", "src/index.ts", "Thumb", thumb, f"--props={tfile}"])

    # Reels
    reel_files = []
    for i, reel in enumerate(script.get("reels", [])[: a.reels]):
        rp = build.reel_props(reel, i)
        rfile = write_json(os.path.join(config.VIDEO_DIR, "props", f"reel{i}.json"), rp)
        out = os.path.join(config.OUT_DIR, f"reel{i + 1}.mp4")
        remotion(["render", "src/index.ts", "Reel", out, f"--props={rfile}", "--concurrency=100%"])
        reel_files.append((out, reel))

    desc = description(script, props)
    open(os.path.join(config.OUT_DIR, "description.txt"), "w", encoding="utf-8").write(desc)

    return video, thumb, reel_files, props, desc


def render_only(a):
    """Re-render a saved script (no AI writing, no upload) - used to test new visuals."""
    script = json.load(open(a.script, encoding="utf-8"))
    if a.preview:  # keep the hook + first N scenes so a test renders in minutes
        left = a.preview
        for c in script.get("chapters", []):
            c["scenes"] = c.get("scenes", [])[:max(0, left)]
            left -= len(c["scenes"])
        script["chapters"] = [c for c in script.get("chapters", []) if c["scenes"]]
        script["outro"] = script.get("outro", [])[:1]
    write_json(os.path.join(config.OUT_DIR, "script.json"), script)
    render_all(script, a)
    print("[run] re-render finished - files are in the run's artifacts")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--minutes", type=int, default=None, help="override target length (e.g. 2 for a test)")
    ap.add_argument("--reels", type=int, default=5)
    ap.add_argument("--no-upload", action="store_true")
    ap.add_argument("--topic", type=int, default=None, help="which of the evening's 5 topic options to make (1-5)")
    ap.add_argument("--script", default=None, help="re-render an already checked script.json (no AI writing)")
    ap.add_argument("--preview", type=int, default=0, help="test: keep only the first N scenes of the long video")
    a = ap.parse_args()
    if a.minutes:
        config.TARGET_MINUTES = a.minutes

    today = dt.date.today().isoformat()
    os.makedirs(config.OUT_DIR, exist_ok=True)
    shutil.rmtree(config.PUBLIC_DIR, ignore_errors=True)
    os.makedirs(config.PUBLIC_DIR, exist_ok=True)

    history = load_history()
    if a.script:
        render_only(a)
        return
    news = research.fetch_items()
    topic, pillar = ideas.chosen_topic(a.topic)
    if topic and not a.no_upload and any(h.get("ideas_date") == topic.get("_ideas_date") for h in history):
        print("[run] tonight's video was already made from this topic list - nothing to do")
        return
    if not topic:  # no evening list (e.g. first run) -> pick automatically
        pillar = script_writer.pick_pillar(history)
        topic = script_writer.choose_topic(pillar, news, history)
    print("[topic]", json.dumps(topic, ensure_ascii=False))

    safety.KNOWN_URLS[:] = [n.get("url") for n in news if "reddit.com" not in (n.get("url") or "")]
    safety.KNOWN_URLS += [u for u in (topic or {}).get("source_urls", []) if u]
    ok, script = False, None
    for attempt in range(2):
        script = script_writer.write_script(topic, pillar, news)
        print(f"[script] attempt {attempt + 1}: {script_writer.word_count(script)} words")
        script = script_writer.expand(script, topic, news)
        print(f"[script] after expanding chapters: {script_writer.word_count(script)} words")
        ok, script, report = safety.check(script)
        write_json(os.path.join(config.OUT_DIR, f"safety_report_{attempt + 1}.json"), report)
        final = report.get("after_fix", report)
        print("[safety] passed" if ok else "[safety] blocked:")
        for h in final.get("rule_hits", [])[:10]:
            print("   word filter:", h)
        for prob in (final.get("review") or {}).get("problems", [])[:10]:
            print("   reviewer (blocking):", str(prob)[:400])
        for prob in (final.get("review") or {}).get("soft", [])[:6]:
            print("   reviewer (note only):", str(prob)[:300])
        if ok:
            break
    write_json(os.path.join(config.OUT_DIR, "script.json"), script)
    if not ok:
        print("[safety] script failed the safety check twice - nothing is published today")
        sys.exit(2)

    video, thumb, reel_files, props, desc = render_all(script, a)

    entry = {"date": today, "ideas_date": (topic or {}).get("_ideas_date"), "pillar": pillar,
             "title": script.get("title"), "youtube": None, "reels": []}
    if not a.no_upload and youtube.ready():
        entry["youtube"] = youtube.upload(video, script["title"], desc, script.get("tags", []), thumb)
        for out, reel in reel_files:
            rdesc = f"{reel.get('title', '')}\n\nFull video on the channel {config.HANDLE}\n\n{config.DISCLOSURE}. Educational only.\n#Shorts #AI"
            entry["reels"].append(youtube.upload(out, f"{reel.get('title', '')} #Shorts", rdesc, script.get("tags", [])))
    else:
        print("[upload] skipped (test run or YouTube keys not set yet) - files are in the run's artifacts")
    if not a.no_upload:  # test runs don't count toward the topic rotation
        history.append(entry)
        save_history(history)


if __name__ == "__main__":
    main()
