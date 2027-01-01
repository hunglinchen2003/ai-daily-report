"""AI 新聞與 GitHub 日報系統主程式。"""

from __future__ import annotations

import argparse
import logging
import sys
from datetime import datetime, timedelta, timezone

from src.config import DATA_DIR, DOCS_DIR, LOGS_DIR, PROJECT_ROOT, get_settings
from src.git_publisher import publish_to_github
from src.github_fetcher import fetch_top_new_github_repos
from src.news_fetcher import fetch_ai_news
from src.ollama_summarizer import (
    OllamaSummarizer,
    build_fallback_briefing,
    build_fallback_briefing_en,
)
from src.site_builder import build_daily_data
from src.slides_builder import build_slides_data, render_pptx
from src.telegram_sender import send_telegram_report

TAIPEI_TZ = timezone(timedelta(hours=8))


def _setup_logging(report_date: str) -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")

    LOGS_DIR.mkdir(parents=True, exist_ok=True)
    log_file = LOGS_DIR / f"{report_date}.log"

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        handlers=[
            logging.StreamHandler(sys.stdout),
            logging.FileHandler(log_file, encoding="utf-8"),
        ],
    )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="執行每日 AI 新聞與 GitHub 日報流程")
    parser.add_argument(
        "--date",
        default=datetime.now(TAIPEI_TZ).strftime("%Y-%m-%d"),
        help="指定日報日期（YYYY-MM-DD，預設為今日）",
    )
    parser.add_argument("--dry-run", action="store_true", help="測試模式：不推播 GitHub 也不發送 Telegram")
    parser.add_argument("--skip-ollama", action="store_true", help="跳過本機 Ollama 生成（改用快速備援摘要）")
    parser.add_argument("--skip-push", action="store_true", help="跳過 GitHub 推播")
    parser.add_argument("--skip-telegram", action="store_true", help="跳過 Telegram 推播")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    report_date = args.date
    _setup_logging(report_date)

    logger = logging.getLogger("run_daily")
    settings = get_settings()

    skip_push = args.skip_push or args.dry_run
    skip_telegram = args.skip_telegram or args.dry_run

    logger.info("========== 開始執行 AI 新聞與 GitHub 日報 (%s) ==========", report_date)

    # 1. 收集 GitHub 最新高星專案
    repos = fetch_top_new_github_repos(
        lookback_days=settings.github_lookback_days,
        top_n=settings.github_top_n,
        github_token=settings.github_token,
    )

    # 2. 收集 AI 相關新聞
    news = fetch_ai_news(top_n=settings.news_top_n)

    # 3. 本機 Ollama 撰寫雙語專案介紹、新聞翻譯與整合簡短報告
    if args.skip_ollama:
        logger.info("已指定 --skip-ollama，使用備援摘要模式。")
        for r in repos:
            r["ai_intro"] = r.get("description") or "暫無簡介"
            r["ai_intro_en"] = r.get("description") or "No description"
        for n in news:
            n["title_zh"] = n["title"]
            n["summary_zh"] = n.get("summary", "")
            n["title_en"] = n["title"]
            n["summary_en"] = n.get("summary", "")
        briefing = build_fallback_briefing(report_date, repos, news)
        briefing_en = build_fallback_briefing_en(report_date, repos, news)
        model_label = f"{settings.ollama_model} (skipped)"
    else:
        summarizer = OllamaSummarizer(
            base_url=settings.ollama_base_url,
            model=settings.ollama_model,
            timeout=settings.ollama_timeout,
        )
        repos = summarizer.enrich_github_intros(repos)
        news = summarizer.enrich_news_translations(news)
        briefing, briefing_en = summarizer.generate_daily_briefing(report_date, repos, news)
        model_label = settings.ollama_model

    # 4. 建置每日 10 頁投影片（JSON + PowerPoint .pptx）與更新靜態網站資料
    slides = build_slides_data(
        report_date=report_date,
        repos=repos,
        news=news,
        briefing=briefing,
        briefing_en=briefing_en,
        ollama_model=model_label,
        github_pages_url=settings.github_pages_url,
    )
    pptx_path = DOCS_DIR / "slides" / f"{report_date}.pptx"
    render_pptx(slides, report_date, pptx_path)

    daily_json = build_daily_data(
        data_dir=DATA_DIR,
        report_date=report_date,
        repos=repos,
        news=news,
        briefing=briefing,
        briefing_en=briefing_en,
        ollama_model=model_label,
        slides=slides,
        pptx_rel_path=f"slides/{report_date}.pptx",
    )
    logger.info("WebUI 資料與 10 頁簡報已更新：%s / %s", daily_json, pptx_path)

    # 5. 推播至 GitHub
    if skip_push:
        logger.info("已跳過 GitHub 推播。")
    else:
        publish_to_github(PROJECT_ROOT, report_date, branch=settings.git_branch)

    # 6. 發送整合簡短報告至 Telegram
    if skip_telegram:
        logger.info("已跳過 Telegram 推播。")
    else:
        send_telegram_report(
            bot_token=settings.telegram_bot_token,
            chat_id=settings.telegram_chat_id,
            report_date=report_date,
            briefing=briefing,
            repos=repos,
            github_pages_url=settings.github_pages_url,
        )

    logger.info("========== AI 新聞與 GitHub 日報作業完成 (%s) ==========", report_date)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
