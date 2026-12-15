"""Pick today's topic and write the full video script as structured JSON."""
import datetime as dt
import json
import os

from . import config, gemini

RULES = open(os.path.join(config.ROOT, "SCRIPT-RULEBOOK.md"), encoding="utf-8").read()
INSIGHTS = open(os.path.join(config.ROOT, "INSIGHTS.md"), encoding="utf-8").read()

SYSTEM = f"""You are the head writer for the YouTube channel "{config.CHANNEL_NAME}".
Audience: {config.AUDIENCE}. Style reference: Vaibhav Sisinty - dark minimal motion graphics,
fast payoff, clear chapters, real demos, practical and energetic.
Follow this rulebook exactly. Breaking a hard rule means the script is thrown away:

{RULES}

INSIGHTS.md (the ONLY personal facts about the owner you may use):
{INSIGHTS}
"""

VISUAL_TYPES = """Each scene has ONE visual. Allowed visual types and fields:
- "title":   {"type":"title","heading":"<=8 words","sub":"<=12 words"}
- "bullets": {"type":"bullets","heading":"<=8 words","items":["<=7 words", ... 2-4 items]}
- "stat":    {"type":"stat","value":"e.g. $0 or 10x or 3 hours","label":"<=10 words","source":"url or ''"}
- "screen":  {"type":"screen","url":"a real public https page of the tool being shown","heading":"<=8 words","highlight":["1-3 short words to highlight"]}
- "compare": {"type":"compare","left":"<=4 words","right":"<=4 words","left_items":["..."],"right_items":["..."]}
- "quote":   {"type":"quote","text":"<=20 words","by":"who said it"}
Use "screen" whenever a real tool or website is discussed (at least one per chapter)."""


def pick_pillar(history):
    n = len(history)
    if dt.date.today().weekday() == 6:  # Sunday = weekly news roundup
        return "news"
    return config.ROTATION[n % len(config.ROTATION)]


def choose_topic(pillar, news, history):
    done = [h["title"] for h in history[-60:]]
    prompt = f"""Pick ONE video topic for today.
Pillar: {pillar} - {config.PILLARS[pillar]}
Fresh headlines (use them for timeliness; prefer real, testable tools):
{json.dumps(news, ensure_ascii=False)[:9000]}
Already published (do not repeat): {json.dumps(done)}
Return JSON: {{"topic":"...", "angle":"why viewers click", "working_title":"<=70 chars using a title formula from the rulebook",
"source_urls":["urls from the headlines that back the topic"]}}"""
    return gemini.generate(prompt, system=SYSTEM, temperature=0.9, max_tokens=2000)


def write_script(topic, pillar, news):
    words = config.TARGET_MINUTES * config.WORDS_PER_MINUTE
    prompt = f"""Write the complete script for today's long video.
Topic: {json.dumps(topic, ensure_ascii=False)}
Pillar: {pillar} - {config.PILLARS[pillar]}
Reference headlines: {json.dumps(news, ensure_ascii=False)[:6000]}

Length: about {words} spoken words in total ({config.TARGET_MINUTES} minutes). Narration is spoken by the
presenter in first person, friendly and energetic, short sentences, no stage directions, no emojis.
Structure: hook scene (payoff in first 10 seconds), then 4-6 chapters of 2-4 minutes, then outro
(recap + "free resources in the newsletter, link in the description" + one watch-next line).
Each scene's narration is 20-70 words. Give every scene a "mood" that matches what is being said:
"excited" (big reveal, great free tool), "curious" (question, mystery), "warning" (risk, catch, mistake to avoid),
"serious" (facts, numbers, explanations), "calm" (recap, outro). Vary moods so the voice is never monotone.
Voice rules: never say "I tested", "I use", "I saved", "I made" or describe personal results (the presenter is
an AI version of the owner and has not personally done these things). Say "let's look at", "here's how", "you can".
Only state prices, numbers or features that appear in the reference headlines or on the tool's own site, and list
each one in "sources". Only feature tools whose official website URL you are sure of; never guess what a tool does
from its name. Every "stat" visual needs a real source URL; if you have none, use a "title" visual instead. Do not mention other creators' channels or incidents reported on forums or social media (Reddit, X, Quora):
use only official sites, documentation and established news outlets as sources. {VISUAL_TYPES}

Also write 5 vertical reels (30-60 s each, 70-140 words narration total per reel, hook in first sentence,
last line points to the full video on the channel), each with 2-4 scenes in the same scene format.

Return JSON exactly in this shape:
{{"title":"<=70 chars","thumbnail_text":"2-4 punchy words","description_summary":"2-3 sentences for search",
"tags":["..."],"hashtags":["#AI","...3 total"],
"hook":[{{"narration":"...","mood":"excited","visual":{{...}}}}],
"chapters":[{{"name":"<=4 words","scenes":[{{"narration":"...","mood":"serious","visual":{{...}}}}]}}],
"outro":[{{"narration":"...","visual":{{...}}}}],
"reels":[{{"title":"<=60 chars","scenes":[{{"narration":"...","visual":{{...}}}}]}}],
"sources":[{{"claim":"...","url":"..."}}],
"owner_insight":"the one line drawn from the owner's ecommerce finance and operations experience"}}"""
    return gemini.generate(prompt, system=SYSTEM, temperature=0.8, max_tokens=30000)


def expand(script, topic, news):
    """The one-shot script usually comes out at half length. Rewrite each chapter to its share of the target."""
    target = config.TARGET_MINUTES * config.WORDS_PER_MINUTE
    have = word_count(script)
    chapters = script.get("chapters", [])
    if not chapters or have >= target * 0.85:
        return script
    hook_outro = sum(len(s.get("narration", "").split()) for s in script.get("hook", []) + script.get("outro", []))
    per = max(250, int((target - hook_outro) / len(chapters)))
    for i, ch in enumerate(chapters):
        now = sum(len(s.get("narration", "").split()) for s in ch.get("scenes", []))
        if now >= per * 0.85:
            continue
        prompt = f"""Expand chapter {i + 1} of {len(chapters)} of this video script to about {per} spoken words
(it has {now} now). Video topic: {json.dumps(topic, ensure_ascii=False)}
Whole script for context (do not repeat what other chapters say):
{json.dumps({"title": script.get("title"), "chapters": [c.get("name") for c in chapters]}, ensure_ascii=False)}
Chapter to expand: {json.dumps(ch, ensure_ascii=False)}
Sources you may use: {json.dumps(script.get("sources", []), ensure_ascii=False)}
Reference headlines: {json.dumps(news, ensure_ascii=False)[:4000]}

Add depth, not padding: concrete step-by-step how-to (where to click, what to type, what to expect), simple
examples, common mistakes and who each option suits. Keep every fact backed by the sources above; do not add new
prices, numbers or features that are not in them. Keep the same voice rules (never "I tested/I use"). Each scene's
narration 20-70 words with a "mood" and a "visual" as before. {VISUAL_TYPES}
Return JSON: {{"name":"{ch.get('name', '')}","scenes":[{{"narration":"...","mood":"...","visual":{{...}}}}],
"new_sources":[{{"claim":"...","url":"..."}}]}}"""
        try:
            r = gemini.generate(prompt, system=SYSTEM, temperature=0.7, max_tokens=12000)
            if r.get("scenes"):
                chapters[i] = {"name": r.get("name") or ch.get("name"), "scenes": r["scenes"]}
                script.setdefault("sources", []).extend(r.get("new_sources") or [])
        except Exception as e:  # keep the shorter chapter rather than lose the day
            print(f"[script] could not expand chapter {i + 1}: {e}")
    return script


def word_count(script):
    scenes = script.get("hook", []) + script.get("outro", [])
    for c in script.get("chapters", []):
        scenes += c.get("scenes", [])
    return sum(len(s.get("narration", "").split()) for s in scenes)
