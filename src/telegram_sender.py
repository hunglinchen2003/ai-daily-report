"""Telegram Bot 推播模組。"""

from __future__ import annotations

import html
import logging
import re
from typing import Any

import requests

logger = logging.getLogger(__name__)

TELEGRAM_MAX_LEN = 3900


def _markdown_bold_to_html(text: str) -> str:
    """安全跳脫 HTML 並將 **粗體** 轉為 Telegram HTML <b>粗體</b>。"""
    escaped = html.escape(text)
    return re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", escaped)


def _split_message(text: str, max_len: int = TELEGRAM_MAX_LEN) -> list[str]:
    if len(text) <= max_len:
        return [text]

    chunks: list[str] = []
    current = ""
    for line in text.splitlines(keepends=True):
        if len(current) + len(line) > max_len:
            if current:
                chunks.append(current.rstrip())
                current = ""
            if len(line) > max_len:
                for i in range(0, len(line), max_len):
                    chunks.append(line[i : i + max_len])
            else:
                current = line
        else:
            current += line
    if current.strip():
        chunks.append(current.rstrip())
    return chunks


def format_telegram_report(
    report_date: str,
    briefing: str,
    repos: list[dict[str, Any]],
    github_pages_url: str = "",
) -> str:
    """組裝美觀的 Telegram HTML 日報訊息。"""
    parts = [
        f"🤖 <b>AI 新聞與 GitHub 每日快報｜{html.escape(report_date)}</b>",
        "━━━━━━━━━━━━━━━━━━━━",
        _markdown_bold_to_html(briefing),
    ]

    if repos:
        parts.append("")
        parts.append("🔗 <b>GitHub 熱門傳送門</b>")
        for r in repos[:5]:
            name = html.escape(r["full_name"])
            url = html.escape(r["html_url"], quote=True)
            stars = f"{r['stars']:,}"
            parts.append(f'• <a href="{url}">{name}</a> (⭐ {stars})')

    if github_pages_url:
        safe_url = html.escape(github_pages_url, quote=True)
        parts.append("")
        parts.append(f'🌐 <b>完整互動式日報 WebUI</b>：<a href="{safe_url}">點此開啟</a>')

    return "\n".join(parts)


def send_telegram_report(
    bot_token: str,
    chat_id: str,
    report_date: str,
    briefing: str,
    repos: list[dict[str, Any]],
    github_pages_url: str = "",
) -> bool:
    """發送日報至指定的 Telegram Chat。"""
    if not bot_token or not chat_id:
        logger.warning("未設定 TELEGRAM_BOT_TOKEN 或 TELEGRAM_CHAT_ID，跳過 Telegram 推播。")
        return False

    message = format_telegram_report(report_date, briefing, repos, github_pages_url)
    chunks = _split_message(message)
    api_url = f"https://api.telegram.org/bot{bot_token}/sendMessage"

    for idx, chunk in enumerate(chunks, start=1):
        payload = {
            "chat_id": chat_id,
            "text": chunk,
            "parse_mode": "HTML",
            "disable_web_page_preview": True,
        }
        try:
            resp = requests.post(api_url, json=payload, timeout=20)
            resp.raise_for_status()
            result = resp.json()
            if not result.get("ok"):
                logger.error("Telegram API 回傳錯誤 (%d/%d): %s", idx, len(chunks), result)
                return False
        except requests.RequestException as exc:
            logger.error("Telegram 推播失敗 (%d/%d): %s", idx, len(chunks), exc)
            return False

    logger.info("Telegram 日報推播成功（共 %d 則訊息）", len(chunks))
    return True
