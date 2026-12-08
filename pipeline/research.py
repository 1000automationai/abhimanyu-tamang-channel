"""Collect fresh AI news headlines from free RSS feeds."""
import time

import feedparser

from . import config


def fetch_items(max_age_days=7, limit=60):
    items, seen = [], set()
    cutoff = time.time() - max_age_days * 86400
    for url in config.FEEDS:
        try:
            feed = feedparser.parse(url, agent="Mozilla/5.0 (channel-research-bot)")
        except Exception as e:  # noqa: BLE001
            print(f"[research] feed failed {url}: {e}")
            continue
        for e in feed.entries[:25]:
            title = (e.get("title") or "").strip()
            link = e.get("link") or ""
            if not title or title.lower() in seen:
                continue
            ts = e.get("published_parsed") or e.get("updated_parsed")
            if ts and time.mktime(ts) < cutoff:
                continue
            seen.add(title.lower())
            summary = (e.get("summary") or "")[:300]
            items.append({"title": title, "url": link, "summary": summary})
    print(f"[research] {len(items)} fresh items")
    return items[:limit]
