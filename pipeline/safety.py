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


def ai_review(script):
    prompt = f"""Review this video script against every hard rule in the rulebook.
Script JSON: {json.dumps(script, ensure_ascii=False)[:60000]}
Return JSON: {{"pass": true/false, "problems": ["quote the exact line and which rule it breaks"],
"fixes": [{{"find":"exact text in narration/title","replace":"compliant rewrite"}}]}}
Be strict about: investment advice, unproven income figures, guarantees, claims with no source,
pretending the presenter personally did something, anything mass-produced or generic."""
    return gemini.generate(prompt, system=SYSTEM, temperature=0.1, max_tokens=8000)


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


def check(script):
    """Returns (ok, script, report). Tries one automatic fix round."""
    report = {"rule_hits": rule_scan(script)}
    review = ai_review(script)
    report["review"] = review
    if review.get("pass") and not report["rule_hits"]:
        return True, script, report
    script = apply_fixes(script, review.get("fixes"))
    hits = rule_scan(script)
    review2 = ai_review(script)
    report["after_fix"] = {"rule_hits": hits, "review": review2}
    return bool(review2.get("pass") and not hits), script, report
