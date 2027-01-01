"""靜態網站（GitHub Pages）資料建置模組。"""

from __future__ import annotations

import json
import logging
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)

TAIPEI_TZ = timezone(timedelta(hours=8))


def build_daily_data(
    data_dir: Path,
    report_date: str,
    repos: list[dict[str, Any]],
    news: list[dict[str, Any]],
    briefing: str,
    ollama_model: str,
    briefing_en: str = "",
    slides: list[dict[str, Any]] | None = None,
    pptx_rel_path: str = "",
) -> Path:
    """將每日收集與摘要結果輸出為 JSON，並更新歷史索引 index.json。"""
    data_dir.mkdir(parents=True, exist_ok=True)

    # 移除過長的 readme_excerpt，保持前端載入輕快
    cleaned_repos = []
    for r in repos:
        item = dict(r)
        item.pop("readme_excerpt", None)
        cleaned_repos.append(item)

    payload = {
        "date": report_date,
        "generated_at": datetime.now(TAIPEI_TZ).isoformat(timespec="seconds"),
        "model": ollama_model,
        "briefing": briefing,
        "briefing_en": briefing_en,
        "slides": slides or [],
        "pptx_file": pptx_rel_path,
        "stats": {
            "repo_count": len(cleaned_repos),
            "news_count": len(news),
            "total_stars": sum(int(r.get("stars", 0)) for r in cleaned_repos),
        },
        "repos": cleaned_repos,
        "news": news,
    }

    daily_file = data_dir / f"{report_date}.json"
    daily_file.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    # 掃描所有 YYYY-MM-DD.json 建立歷史清單
    dates = sorted(
        [
            p.stem
            for p in data_dir.glob("????-??-??.json")
            if p.is_file()
        ],
        reverse=True,
    )

    index_payload = {
        "latest": dates[0] if dates else report_date,
        "updated_at": payload["generated_at"],
        "dates": dates,
    }
    index_file = data_dir / "index.json"
    index_file.write_text(
        json.dumps(index_payload, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    logger.info("已寫入日報資料: %s（共 %d 期歷史日報）", daily_file.name, len(dates))
    return daily_file
