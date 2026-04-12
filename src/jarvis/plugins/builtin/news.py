"""
==========================================================================
  NEWS BRIEFING PLUGIN — Venom Edition
  ─────────────────────────────────────
  Uses free RSS feeds — no API key EVER needed.

  Sources (all free, no auth):
    - BBC News
    - Google News
    - Reuters

  Trigger phrases:
    "what's in the news"
    "news today"
    "latest headlines"
    "give me the headlines"
    "any news"
    "news briefing"
==========================================================================
"""

import re
import urllib.request
import xml.etree.ElementTree as ET
from jarvis.plugins.base import JarvisPlugin


# ── RSS feed sources — 100% free, no key ──
RSS_FEEDS = {
    "bbc":     "http://feeds.bbci.co.uk/news/world/rss.xml",
    "reuters": "https://feeds.reuters.com/reuters/topNews",
    "google":  "https://news.google.com/rss?hl=en-IN&gl=IN&ceid=IN:en",
    "india":   "https://timesofindia.indiatimes.com/rssfeeds/296589292.cms",
}

DEFAULT_FEED = "google"
NUM_HEADLINES = 5


def _clean_html(text: str) -> str:
    """Strip HTML tags from text."""
    return re.sub(r"<[^>]+>", "", text or "").strip()


def _fetch_headlines(feed_key: str = DEFAULT_FEED, count: int = NUM_HEADLINES):
    """Fetch and parse RSS headlines."""
    url = RSS_FEEDS.get(feed_key, RSS_FEEDS[DEFAULT_FEED])

    req = urllib.request.Request(
        url,
        headers={"User-Agent": "Mozilla/5.0 JarvisAI/1.0"}
    )
    with urllib.request.urlopen(req, timeout=8) as r:
        xml_data = r.read()

    root = ET.fromstring(xml_data)
    items = root.findall(".//item")[:count]

    headlines = []
    for item in items:
        title = _clean_html(item.findtext("title", ""))
        if title:
            headlines.append(title)

    return headlines


def _pick_feed(query: str) -> str:
    """Choose feed source based on query keywords."""
    q = query.lower()
    if "india" in q or "indian" in q:
        return "india"
    if "bbc" in q or "british" in q or "uk" in q:
        return "bbc"
    if "reuters" in q:
        return "reuters"
    return DEFAULT_FEED


class NewsPlugin(JarvisPlugin):
    """Read today's top headlines from free RSS feeds."""

    permissions = ["network"]

    def __init__(self):
        super().__init__(
            name="News",
            keywords=["news", "headlines", "briefing", "what's happening",
                      "latest news", "top stories", "in the news",
                      "what happened today", "any news"],
            description="Top news headlines from free RSS feeds (BBC, Reuters, Google News)"
        )

    def execute(self, query: str) -> str:
        feed_key = _pick_feed(query)

        try:
            headlines = _fetch_headlines(feed_key, NUM_HEADLINES)

            if not headlines:
                return "I couldn't retrieve any headlines right now, Sir."

            source_name = {
                "bbc": "BBC World News",
                "reuters": "Reuters",
                "google": "Google News",
                "india": "Times of India",
            }.get(feed_key, "the news")

            intro = f"Here are the top {len(headlines)} headlines from {source_name}. "

            stories = ""
            for i, h in enumerate(headlines, 1):
                stories += f"Story {i}: {h}. "

            return intro + stories

        except Exception as e:
            return f"Sorry Sir, I couldn't fetch the news right now. {str(e)[:60]}"
