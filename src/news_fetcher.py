"""免費免金鑰 AI 新聞收集模組（Google News RSS + 知名科技媒體 RSS + Hacker News）。"""

from __future__ import annotations

import logging
import re
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from typing import Any
from urllib.parse import urlparse

import feedparser
import requests
from bs4 import BeautifulSoup

logger = logging.getLogger(__name__)

REQUEST_TIMEOUT = 20
USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AI-Daily-Report/1.0"

RSS_FEEDS: list[dict[str, str]] = [
    {
        "name": "Google News 繁中 AI",
        "lang": "zh",
        "url": "https://news.google.com/rss/search?q=AI+OR+%E4%BA%BA%E5%B7%A5%E6%99%BA%E6%85%A7+OR+OpenAI+OR+Gemini+OR+Claude+when:2d&hl=zh-TW&gl=TW&ceid=TW:zh-Hant",
    },
    {
        "name": "Google News Global AI",
        "lang": "en",
        "url": "https://news.google.com/rss/search?q=%22artificial+intelligence%22+OR+OpenAI+OR+Anthropic+OR+Gemini+OR+LLM+when:2d&hl=en-US&gl=US&ceid=US:en",
    },
    {
        "name": "TechCrunch AI",
        "lang": "en",
        "url": "https://techcrunch.com/category/artificial-intelligence/feed/",
    },
    {
        "name": "The Verge AI",
        "lang": "en",
        "url": "https://www.theverge.com/rss/ai-artificial-intelligence/index.xml",
    },
    {
        "name": "MIT Technology Review",
        "lang": "en",
        "url": "https://www.technologyreview.com/topic/artificial-intelligence/feed",
    },
]

AI_KEYWORDS_RE = re.compile(
    r"\b(ai|a\.i\.|llm|llms|gpt|openai|anthropic|claude|gemini|deepmind|mistral|"
    r"ollama|llama|qwen|deepseek|nvidia|agent|agents|rag|mcp|diffusion|transformer|"
    r"artificial intelligence|machine learning|neural|copilot|cursor|hugging\s*face)\b",
    re.IGNORECASE,
)


def _clean_html(raw: str, max_chars: int = 320) -> str:
    if not raw:
        return ""
    soup = BeautifulSoup(raw, "html.parser")
    text = re.sub(r"\s+", " ", soup.get_text(separator=" ")).strip()
    return text[:max_chars]


def _normalize_title(title: str) -> str:
    # 移除 Google News 常見的 " - 媒體名稱" 尾綴後進行去重比對
    base = re.sub(r"\s*[-|–—]\s*[^-|–—]{2,35}$", "", title or "").strip()
    return re.sub(r"[\W_]+", "", base.lower())


def _parse_published(entry: Any) -> datetime:
    for field in ("published", "updated"):
        val = entry.get(field)
        if val:
            try:
                dt = parsedate_to_datetime(val)
                if dt.tzinfo is None:
                    dt = dt.replace(tzinfo=timezone.utc)
                return dt.astimezone(timezone.utc)
            except (TypeError, ValueError):
                pass
    for field in ("published_parsed", "updated_parsed"):
        parsed = entry.get(field)
        if parsed:
            try:
                return datetime(*parsed[:6], tzinfo=timezone.utc)
            except (TypeError, ValueError):
                pass
    return datetime.now(timezone.utc)


def _fetch_rss_feed(feed_cfg: dict[str, str], max_items: int = 8) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    try:
        resp = requests.get(
            feed_cfg["url"],
            timeout=REQUEST_TIMEOUT,
            headers={"User-Agent": USER_AGENT},
        )
        resp.raise_for_status()
        parsed = feedparser.parse(resp.content)
    except requests.RequestException as exc:
        logger.warning("RSS 來源 [%s] 抓取失敗: %s", feed_cfg["name"], exc)
        return items

    cutoff = datetime.now(timezone.utc) - timedelta(days=4)

    for entry in parsed.entries[: max_items * 2]:
        title = (entry.get("title") or "").strip()
        link = (entry.get("link") or "").strip()
        if not title or not link:
            continue

        pub_dt = _parse_published(entry)
        if pub_dt < cutoff:
            continue

        source_name = feed_cfg["name"]
        if isinstance(entry.get("source"), dict) and entry["source"].get("title"):
            source_name = entry["source"]["title"]

        summary = _clean_html(entry.get("summary") or entry.get("description") or "")
        # Google News RSS 的 summary 常只是重複標題與來源，若幾乎相同則清空
        if summary and _normalize_title(summary) == _normalize_title(title):
            summary = ""

        items.append(
            {
                "title": title,
                "url": link,
                "source": source_name,
                "lang": feed_cfg["lang"],
                "published_at": pub_dt.isoformat(),
                "summary": summary,
                "score": 0,
            }
        )
        if len(items) >= max_items:
            break

    logger.info("RSS 來源 [%s] 取得 %d 則新聞", feed_cfg["name"], len(items))
    return items


def _fetch_hacker_news_ai(max_items: int = 6) -> list[dict[str, Any]]:
    """從 Hacker News Algolia API 撈取近 48 小時熱門 AI 話題。"""
    items: list[dict[str, Any]] = []
    cutoff_ts = int((datetime.now(timezone.utc) - timedelta(hours=48)).timestamp())
    url = "https://hn.algolia.com/api/v1/search"
    params = {
        "tags": "story",
        "numericFilters": f"created_at_i>{cutoff_ts},points>30",
        "hitsPerPage": 40,
    }
    try:
        resp = requests.get(url, params=params, timeout=REQUEST_TIMEOUT, headers={"User-Agent": USER_AGENT})
        resp.raise_for_status()
        hits = resp.json().get("hits", [])
    except requests.RequestException as exc:
        logger.warning("Hacker News 抓取失敗: %s", exc)
        return items

    for hit in hits:
        title = (hit.get("title") or "").strip()
        story_url = (hit.get("url") or "").strip() or f"https://news.ycombinator.com/item?id={hit.get('objectID')}"
        if not title or not AI_KEYWORDS_RE.search(title):
            continue
        points = int(hit.get("points") or 0)
        comments = int(hit.get("num_comments") or 0)
        created_at = hit.get("created_at") or datetime.now(timezone.utc).isoformat()
        domain = urlparse(story_url).netloc.replace("www.", "")
        items.append(
            {
                "title": title,
                "url": story_url,
                "source": f"Hacker News ({domain})" if domain else "Hacker News",
                "lang": "en",
                "published_at": created_at,
                "summary": f"HN 熱度 {points} 分、{comments} 則討論",
                "score": points,
            }
        )
        if len(items) >= max_items:
            break

    logger.info("Hacker News AI 取得 %d 則話題", len(items))
    return items


def fetch_ai_news(top_n: int = 12) -> list[dict[str, Any]]:
    """彙整多來源 AI 新聞，去重並兼顧繁體中文與國際英文焦點。"""
    all_items: list[dict[str, Any]] = []
    for feed_cfg in RSS_FEEDS:
        all_items.extend(_fetch_rss_feed(feed_cfg, max_items=8))
    all_items.extend(_fetch_hacker_news_ai(max_items=6))

    # 去重（依正規化標題與網址）
    deduped: list[dict[str, Any]] = []
    seen_titles: set[str] = set()
    seen_urls: set[str] = set()

    # 先依發布時間由新到舊排序
    all_items.sort(key=lambda x: x["published_at"], reverse=True)

    for item in all_items:
        norm_title = _normalize_title(item["title"])
        url_key = item["url"].split("?")[0].rstrip("/")
        if not norm_title or norm_title in seen_titles or url_key in seen_urls:
            continue
        seen_titles.add(norm_title)
        seen_urls.add(url_key)
        deduped.append(item)

    # 平衡中英文新聞比例（約 40% 繁中、60% 國際英文）
    zh_items = [x for x in deduped if x["lang"] == "zh"]
    en_items = [x for x in deduped if x["lang"] != "zh"]

    zh_quota = min(len(zh_items), max(3, top_n // 3))
    en_quota = min(len(en_items), top_n - zh_quota)

    selected = zh_items[:zh_quota] + en_items[:en_quota]
    if len(selected) < top_n:
        remainder = zh_items[zh_quota:] + en_items[en_quota:]
        selected.extend(remainder[: top_n - len(selected)])

    selected.sort(key=lambda x: x["published_at"], reverse=True)
    logger.info("最終彙整 %d 則去重 AI 新聞", len(selected))
    return selected
