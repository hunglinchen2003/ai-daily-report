"""GitHub 最新高星開源軟體收集模組。"""

from __future__ import annotations

import logging
import re
from datetime import datetime, timedelta, timezone
from typing import Any

import requests

logger = logging.getLogger(__name__)

GITHUB_API_URL = "https://api.github.com/search/repositories"
REQUEST_TIMEOUT = 25


def _build_headers(github_token: str) -> dict[str, str]:
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "AI-Daily-Report-Bot/1.0",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    if github_token:
        headers["Authorization"] = f"Bearer {github_token}"
    return headers


def _fetch_readme_excerpt(full_name: str, default_branch: str, max_chars: int = 1200) -> str:
    """嘗試抓取 README 前段文字，幫助 Ollama 更精準地介紹專案。"""
    candidates = [
        f"https://raw.githubusercontent.com/{full_name}/{default_branch}/README.md",
        f"https://raw.githubusercontent.com/{full_name}/{default_branch}/readme.md",
    ]
    for url in candidates:
        try:
            resp = requests.get(url, timeout=10, headers={"User-Agent": "AI-Daily-Report-Bot/1.0"})
            if resp.status_code == 200 and resp.text:
                text = resp.text
                # 移除圖片/HTML 標籤與多餘空白，保留純文字重點
                text = re.sub(r"<[^>]+>", " ", text)
                text = re.sub(r"!\[[^\]]*\]\([^\)]*\)", " ", text)
                text = re.sub(r"\[([^\]]+)\]\([^\)]*\)", r"\1", text)
                text = re.sub(r"\s+", " ", text).strip()
                return text[:max_chars]
        except requests.RequestException:
            continue
    return ""


def _search_repos(query: str, per_page: int, headers: dict[str, str]) -> list[dict[str, Any]]:
    params = {
        "q": query,
        "sort": "stars",
        "order": "desc",
        "per_page": per_page,
    }
    resp = requests.get(GITHUB_API_URL, params=params, headers=headers, timeout=REQUEST_TIMEOUT)
    resp.raise_for_status()
    data = resp.json()
    return data.get("items", [])


def fetch_top_new_github_repos(
    lookback_days: int = 7,
    top_n: int = 8,
    github_token: str = "",
) -> list[dict[str, Any]]:
    """
    收集近 N 天內新建且星星數最多的開源專案（優先聚焦 AI/LLM/Agent 領域，並涵蓋整體最熱門新專案）。
    """
    cutoff = (datetime.now(timezone.utc) - timedelta(days=lookback_days)).strftime("%Y-%m-%d")
    headers = _build_headers(github_token)

    # GitHub Search API 限制單一查詢最多 5 個 OR 運算子，因此拆分為精準查詢
    ai_query_1 = f"created:>={cutoff} (ai OR llm OR agent OR mcp OR rag OR ollama)"
    ai_query_2 = f"created:>={cutoff} (openai OR claude OR gemini OR diffusion OR transformer)"
    general_query = f"created:>={cutoff}"

    seen: dict[str, dict[str, Any]] = {}

    for category, query, count in [
        ("AI 焦點", ai_query_1, max(top_n, 10)),
        ("AI 焦點", ai_query_2, max(top_n, 10)),
        ("全站熱門", general_query, max(top_n, 10)),
    ]:
        try:
            items = _search_repos(query, per_page=count, headers=headers)
            logger.info("GitHub 查詢 [%s] 取得 %d 筆專案", category, len(items))
            for item in items:
                full_name = item.get("full_name")
                if not full_name or item.get("fork"):
                    continue
                if full_name not in seen:
                    seen[full_name] = {
                        "name": item.get("name", ""),
                        "full_name": full_name,
                        "html_url": item.get("html_url", ""),
                        "description": (item.get("description") or "").strip(),
                        "stars": int(item.get("stargazers_count", 0)),
                        "forks": int(item.get("forks_count", 0)),
                        "language": item.get("language") or "Unknown",
                        "topics": item.get("topics") or [],
                        "created_at": item.get("created_at", ""),
                        "updated_at": item.get("updated_at", ""),
                        "default_branch": item.get("default_branch") or "main",
                        "owner_avatar": (item.get("owner") or {}).get("avatar_url", ""),
                        "category": category,
                    }
        except requests.RequestException as exc:
            logger.warning("GitHub 查詢 [%s] 失敗: %s", category, exc)

    # 依星星數由高到低排序，取前 top_n 名
    ranked = sorted(seen.values(), key=lambda r: r["stars"], reverse=True)[:top_n]

    # 補充 README 摘要供後續 Ollama 產生精準中文介紹
    for repo in ranked:
        repo["readme_excerpt"] = _fetch_readme_excerpt(
            repo["full_name"], repo["default_branch"]
        )
        repo["ai_intro"] = ""  # 由 Ollama 填入

    logger.info("最終選出 %d 個最新高星 GitHub 專案", len(ranked))
    return ranked
