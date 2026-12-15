"""Automatic safety check: hard-rule scanner + a second AI review."""
import json
import re

from . import gemini
from .script_writer import SYSTEM

BANNED = [
    r"\b(buy|sell|hold) (this|these|the|that) (stock|share|coin|crypto)", r"\byou should (buy|sell|invest)",
    r"\binvest (in|into) (this|these|that) (stock|share|coin|crypto|fund)", r"\bstock picks?\b", r"\bcrypto picks?\b",
    r"\bguaranteed?\b(?! to change)", r"\brisk[- ]free\b", r"\bget rich\b", r"\bpassive income\b",
    r"\byou will (earn|make)\b", r"\byou'?ll (earn|make) \$", r"\byour portfolio\b", r"\breturns? of \d+ ?%",
    r"\bmake \$[\d,.]+k? (a|per) (day|week|month)", r"\bI (made|earned) \$", r"\bdouble your money\b",
]
# phrases that are disclaimers, not advice
ALLOWED = [r"not (financial|investment) advice", r"isn'?t (financial|investment) advice"]


def all_text(script):
    parts = [script.get("title", ""), script.get("description_summary", ""), script.get("thumbnail_text", "")]
    scenes = script.get("hook", []) + script.get("outro", [])
    for c in script.get("chapters", []):
        scenes += c.get("scenes", [])
    for r in script.get("reels", []):
        parts.append(r.get("title", ""))
        scenes += r.get("scenes", [])
    for s in scenes:
        parts.append(s.get("narration", ""))
        parts.append(json.dumps(s.get("visual", {}), ensure_ascii=False))
    return "\n".join(parts)


BLOCKED_SOURCES = ("reddit.com", "quora.com", "x.com/", "twitter.com", "facebook.com", "tiktok.com", "discord")


def rule_scan(script):
    text = all_text(script)
    for ok in ALLOWED:
        text = re.sub(ok, "", text, flags=re.I)
    hits = []
    for src in script.get("sources", []):
        url = str(src.get("url", "")).lower()
        if any(b in url for b in BLOCKED_SOURCES):
            hits.append(f"forum/social source not allowed as evidence: {url[:80]}")
    for pat in BANNED:
        for m in re.finditer(pat, text, re.I):
            start = max(0, m.start() - 60)
            hits.append(text[start:m.end() + 60].replace("\n", " "))
    return hits


KNOWN_URLS = []  # links fetched live from news feeds today (set by run.py)


def ai_review(script):
    import datetime as dt
    today = dt.date.today().isoformat()
    prompt = f"""Review this video script against the rulebook.
TODAY'S DATE IS {today}. Your own training knowledge is older than today, so tools, models and launches you have
never heard of can be real. Never call a tool, feature or URL invented, fabricated or "future-dated" just because
you don't know it or because its date is recent; dates up to {today} are in the past. These links were fetched
live from established news outlets today and are real: {json.dumps(KNOWN_URLS[:80])}
A claim counts as backed when a related URL from that list or an official site appears in "sources".
Script JSON: {json.dumps(script, ensure_ascii=False)[:60000]}
Sort every issue into one of two lists:
- "hard": would mislead viewers or break the law/platform rules. ONLY these: investment/financial advice;
  income promises or invented earnings; a specific number, price, statistic or feature that is not backed by a
  URL in "sources"; a claim that is false or that a tool's own website does not support; the presenter claiming
  personal experience not in INSIGHTS.md; forum/social-media posts used as evidence.
- "soft": everything else (structure, missing demo in a chapter, length, style, weak hook, generic wording).
Return JSON: {{"hard": ["quote the exact line + rule"], "soft": ["..."],
"fixes": [{{"find":"exact text in narration/title","replace":"compliant rewrite"}}]}}"""
    r = gemini.generate(prompt, system=SYSTEM, temperature=0.1, max_tokens=8000)
    r["pass"] = not r.get("hard")
    r["problems"] = r.get("hard", [])
    return r


def apply_fixes(script, fixes):
    raw = json.dumps(script, ensure_ascii=False)
    for f in fixes or []:
        find, rep = f.get("find"), f.get("replace")
        if not find or rep is None:
            continue
        esc_find = json.dumps(find, ensure_ascii=False)[1:-1]
        if esc_find in raw:
            raw = raw.replace(esc_find, json.dumps(rep, ensure_ascii=False)[1:-1])
    return json.loads(raw)


def preclean(script):
    """Cheap fixes before review: number cards without a source become plain title cards."""
    def walk(scenes):
        for sc in scenes or []:
            v = sc.get("visual") or {}
            if v.get("type") == "stat" and not str(v.get("source", "")).startswith("http"):
                sc["visual"] = {"type": "title", "heading": v.get("label", "") or str(v.get("value", "")), "sub": ""}
    walk(script.get("hook"))
    walk(script.get("outro"))
    for c in script.get("chapters", []):
        walk(c.get("scenes"))
    for r in script.get("reels", []):
        walk(r.get("scenes"))
    return script


def repair(script, problems):
    """Ask the writer to fix exactly the listed problems, cutting anything it cannot support."""
    prompt = f"""This video script failed review. Fix EVERY problem listed. Where a claim, tool, feature, number or
story cannot be supported by a listed official source, delete it or replace it with something you can support.
Do not add new facts. Keep the same JSON shape. Copy every scene that has no listed problem word for word;
change only the lines named, so the script keeps its full length.
Problems: {json.dumps(problems, ensure_ascii=False)}
Script JSON: {json.dumps(script, ensure_ascii=False)}
Return the full corrected script JSON only."""
    fixed = gemini.generate(prompt, system=SYSTEM, temperature=0.3, max_tokens=30000)
    return fixed if isinstance(fixed, dict) and fixed.get("chapters") else script


def check(script):
    """Returns (ok, script, report). Review -> automatic repair -> review again."""
    script = preclean(script)
    hits = rule_scan(script)
    review = ai_review(script)
    report = {"rule_hits": hits, "review": review}
    if review.get("pass") and not hits:
        return True, script, report
    problems = list(review.get("problems") or []) + [f"word filter: {h}" for h in hits]
    script = preclean(repair(apply_fixes(script, review.get("fixes")), problems))
    hits2 = rule_scan(script)
    review2 = ai_review(script)
    report["after_fix"] = {"rule_hits": hits2, "review": review2}
    return bool(review2.get("pass") and not hits2), script, report
