"""Evening step: research the day's news and save 5 ranked topic options for the owner to choose from."""
import datetime as dt
import json
import os

from . import config, gemini, research, script_writer

IDEAS_DIR = os.path.join(config.ROOT, "state", "ideas")


def today_file(day=None):
    day = day or dt.date.today().isoformat()
    return os.path.join(IDEAS_DIR, f"{day}.json")


def make_ideas():
    history = []
    if os.path.exists(config.STATE_FILE):
        history = json.load(open(config.STATE_FILE, encoding="utf-8"))
    news = research.fetch_items(max_age_days=4)
    pillar_today = script_writer.pick_pillar(history)
    done = [h["title"] for h in history[-60:]]
    prompt = f"""Propose the 5 best video topics for TODAY's long video, ranked best first.
Today's scheduled pillar is "{pillar_today}" ({config.PILLARS[pillar_today]}); at least 3 of the 5 must fit it,
the others may come from any pillar: {json.dumps(config.PILLARS)}
Pick topics with the highest chance of views from US/UK viewers this week: brand-new launches, free tools,
"replace a paid tool", creator workflows, AI skills people can sell. Every topic must be real and current,
backed by the headlines below, and safe under the rulebook (no investing advice, no income promises).
Fresh headlines: {json.dumps(news, ensure_ascii=False)[:12000]}
Already published (do not repeat): {json.dumps(done)}
Return JSON: {{"ideas":[{{"rank":1,"pillar":"one of {list(config.PILLARS)}","working_title":"<=70 chars",
"topic":"what the video covers in one sentence","angle":"why viewers click","why_now":"what happened this week",
"what_viewers_get":"the concrete takeaway","source_urls":["urls from the headlines"],"score":"1-10 expected interest"}}]}}"""
    data = gemini.generate(prompt, system=script_writer.SYSTEM, temperature=0.9, max_tokens=6000)
    ideas = data.get("ideas", [])[:5]
    for i, idea in enumerate(ideas, 1):
        idea["rank"] = i
    out = {"date": dt.date.today().isoformat(), "scheduled_pillar": pillar_today, "ideas": ideas, "chosen": None}
    os.makedirs(IDEAS_DIR, exist_ok=True)
    json.dump(out, open(today_file(), "w", encoding="utf-8"), indent=2, ensure_ascii=False)
    # readable summary
    lines = [f"# Topic options for {out['date']}", ""]
    for idea in ideas:
        lines += [f"## {idea['rank']}. {idea.get('working_title', '')}",
                  f"- Pillar: {idea.get('pillar', '')} | Expected interest: {idea.get('score', '')}/10",
                  f"- What it covers: {idea.get('topic', '')}",
                  f"- Why now: {idea.get('why_now', '')}",
                  f"- Viewers get: {idea.get('what_viewers_get', '')}", ""]
    open(os.path.join(IDEAS_DIR, "latest.md"), "w", encoding="utf-8").write("\n".join(lines))
    print("\n".join(lines))


def chosen_topic(index=None):
    """Returns (topic dict, pillar) for today's chosen idea, or (None, None) if there is no ideas file."""
    path = today_file()
    if not os.path.exists(path):
        yesterday = (dt.date.today() - dt.timedelta(days=1)).isoformat()
        path = today_file(yesterday)  # the run after midnight uses the previous evening's list
        if not os.path.exists(path):
            return None, None
    data = json.load(open(path, encoding="utf-8"))
    ideas = data.get("ideas", [])
    if not ideas:
        return None, None
    i = (index or data.get("chosen") or 1) - 1
    i = max(0, min(i, len(ideas) - 1))
    idea = dict(ideas[i])
    idea["_ideas_date"] = data.get("date")
    pillar = idea.get("pillar") if idea.get("pillar") in config.PILLARS else data.get("scheduled_pillar", "tools")
    print(f"[ideas] using option {i + 1}: {idea.get('working_title')}")
    return idea, pillar


if __name__ == "__main__":
    make_ideas()
