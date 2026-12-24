import logging
import requests
import feedparser
from urllib.parse import quote_plus

log = logging.getLogger(__name__)

HEADERS = {
    "User-Agent": "SHOYAKSHO-EditorialBot/1.0 (RSS reader; contact: editorial@example.com)"
}

FEEDS = [
    ("Google News — horror film", "https://news.google.com/rss/search?q=" + quote_plus("horror film OR horror movie") + "&hl=en-US&gl=US&ceid=US:en"),
    ("Google News — horror games", "https://news.google.com/rss/search?q=" + quote_plus("horror video games OR survival horror") + "&hl=en-US&gl=US&ceid=US:en"),
    ("Google News — horror culture", "https://news.google.com/rss/search?q=" + quote_plus("horror culture OR horror festival OR folklore") + "&hl=en-US&gl=US&ceid=US:en"),
    ("Reddit r/horror", "https://www.reddit.com/r/horror/.rss"),
    ("Reddit r/horrorgaming", "https://www.reddit.com/r/HorrorGaming/.rss"),
    ("YouTube horror search", "https://www.youtube.com/feeds/videos.xml?search_query=" + quote_plus("horror movie news")),
]

def collect_sources(max_items=35):
    items = []
    counter = 1

    for feed_name, url in FEEDS:
        try:
            response = requests.get(url, headers=HEADERS, timeout=25)
            response.raise_for_status()
            feed = feedparser.parse(response.content)
            for entry in feed.entries[:10]:
                link = entry.get("link", "").strip()
                title = entry.get("title", "").strip()
                if not link or not title:
                    continue
                summary = entry.get("summary", "") or entry.get("description", "")
                # Strip simple HTML tags; keep source text compact.
                import re
                summary = re.sub(r"<[^>]+>", " ", summary)
                summary = re.sub(r"\s+", " ", summary).strip()[:900]
                published = entry.get("published", "") or entry.get("updated", "")
                items.append({
                    "id": f"S{counter:02d}",
                    "source": feed_name,
                    "title": title[:300],
                    "summary": summary,
                    "published": published,
                    "url": link,
                })
                counter += 1
                if len(items) >= max_items:
                    return items
        except Exception as exc:
            log.warning("Could not read %s: %s", feed_name, exc)

    # Remove duplicate links while preserving order.
    unique = []
    seen = set()
    for item in items:
        if item["url"] not in seen:
            seen.add(item["url"])
            item["id"] = f"S{len(unique)+1:02d}"
            unique.append(item)
    return unique[:max_items]
