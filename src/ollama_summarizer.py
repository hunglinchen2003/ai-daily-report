"""本機 Ollama 摘要與專案介紹生成模組（預設使用 qwen3:30b）。"""

from __future__ import annotations

import json
import logging
import re
from typing import Any

import requests

logger = logging.getLogger(__name__)


def _strip_think_tags(text: str) -> str:
    """移除推理模型可能輸出的 <think>...</think> 或無開頭標籤的 ...</think> 區塊。"""
    cleaned = re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL)
    if "</think>" in cleaned:
        cleaned = cleaned.rsplit("</think>", 1)[-1]
    return cleaned.strip()


def _extract_json_block(text: str) -> Any:
    """從模型回應中擷取 JSON 物件或陣列。"""
    cleaned = _strip_think_tags(text)
    fenced = re.search(r"```(?:json)?\s*([\s\S]*?)\s*```", cleaned)
    if fenced:
        cleaned = fenced.group(1).strip()
    return json.loads(cleaned)


class OllamaSummarizer:
    def __init__(self, base_url: str, model: str, timeout: int = 300) -> None:
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.timeout = timeout

    def _chat(self, system_prompt: str, user_prompt: str, format_json: bool = False) -> str:
        url = f"{self.base_url}/api/chat"
        payload: dict[str, Any] = {
            "model": self.model,
            "stream": False,
            "think": False,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "options": {
                "temperature": 0.4,
                "num_ctx": 8192,
            },
        }
        if format_json:
            payload["format"] = "json"

        logger.info("呼叫本機 Ollama (%s) 生成內容中...", self.model)
        resp = requests.post(url, json=payload, timeout=self.timeout)
        resp.raise_for_status()
        data = resp.json()
        content = (data.get("message") or {}).get("content") or ""
        return _strip_think_tags(content)

    def enrich_github_intros(self, repos: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """批次為 GitHub 熱門新專案撰寫繁體中文介紹。"""
        if not repos:
            return repos

        repo_briefs = [
            {
                "full_name": r["full_name"],
                "stars": r["stars"],
                "language": r["language"],
                "topics": r.get("topics", [])[:6],
                "description": r.get("description", ""),
                "readme_excerpt": r.get("readme_excerpt", "")[:700],
            }
            for r in repos
        ]

        system_prompt = (
            "你是一位專業的台灣 AI 與開源軟體技術編輯。"
            "請使用流暢、精準的繁體中文，為每個 GitHub 專案撰寫 2 至 3 句介紹，"
            "說明它的核心功能、技術亮點與適用場景。"
            "請務必只回傳 JSON 物件，格式為 {\"owner/repo\": \"繁體中文介紹\"}，不要包含多餘文字。"
        )
        user_prompt = (
            "以下是今日收集到的 GitHub 最新高星開源專案資料，請依 full_name 為鍵輸出繁體中文介紹：\n\n"
            + json.dumps(repo_briefs, ensure_ascii=False, indent=2)
        )

        try:
            raw = self._chat(system_prompt, user_prompt, format_json=True)
            intro_map = _extract_json_block(raw)
            if isinstance(intro_map, dict):
                for repo in repos:
                    intro = intro_map.get(repo["full_name"])
                    if isinstance(intro, str) and intro.strip():
                        repo["ai_intro"] = intro.strip()
            logger.info("已完成 %d 個 GitHub 專案的繁體中文介紹", len(repos))
        except Exception as exc:
            logger.warning("Ollama 生成 GitHub 專案介紹失敗，將使用原始簡介: %s", exc)

        for repo in repos:
            if not repo.get("ai_intro"):
                repo["ai_intro"] = repo.get("description") or "暫無專案簡介，請點擊連結查看 GitHub 頁面。"

        return repos

    def generate_daily_briefing(
        self,
        report_date: str,
        repos: list[dict[str, Any]],
        news: list[dict[str, Any]],
    ) -> str:
        """整合今日 GitHub 熱門專案與 AI 新聞，撰寫適合 Telegram 推播的簡短報告。"""
        compact_repos = [
            {
                "full_name": r["full_name"],
                "stars": r["stars"],
                "language": r["language"],
                "intro": r.get("ai_intro") or r.get("description", ""),
            }
            for r in repos[:6]
        ]
        compact_news = [
            {
                "title": n["title"],
                "source": n["source"],
                "summary": n.get("summary", "")[:200],
            }
            for n in news[:10]
        ]

        system_prompt = (
            "你是一位資深 AI 科技日報主編，負責每天清晨為讀者整理一份精簡、有洞察力的繁體中文整合報告，"
            "將直接推播至 Telegram。\n"
            "輸出規則：\n"
            "1. 全程使用台灣繁體中文，語氣俐落專業，總字數控制在 450～750 字。\n"
            "2. 結構清晰，請分為三個段落：\n"
            "   【今日 AI 趨勢快評】（2～3 句統整今日焦點）\n"
            "   【GitHub 新星精選】（挑出 3～4 個最值得關注的專案，每個一行，含星星數與亮點）\n"
            "   【AI 焦點新聞】（精選 4～5 則重點新聞，每則一句話摘要）\n"
            "3. 不要使用 Markdown 表格或 # 標題語法，可使用一般條列符號（•）與 **粗體**。"
        )
        user_prompt = (
            f"日期：{report_date}\n\n"
            f"=== 今日 GitHub 最新高星開源專案 ===\n"
            f"{json.dumps(compact_repos, ensure_ascii=False, indent=2)}\n\n"
            f"=== 今日 AI 相關新聞 ===\n"
            f"{json.dumps(compact_news, ensure_ascii=False, indent=2)}\n\n"
            "請撰寫今日整合簡短報告："
        )

        try:
            briefing = self._chat(system_prompt, user_prompt, format_json=False)
            if briefing:
                logger.info("Ollama 整合簡短報告生成完成（%d 字）", len(briefing))
                return briefing
        except Exception as exc:
            logger.error("Ollama 生成整合簡短報告失敗，改用備援摘要: %s", exc)

        return build_fallback_briefing(report_date, repos, news)


def build_fallback_briefing(
    report_date: str,
    repos: list[dict[str, Any]],
    news: list[dict[str, Any]],
) -> str:
    """當 Ollama 未啟動或逾時時的備援簡報。"""
    lines = [
        f"【今日 AI 趨勢快評】",
        f"本日（{report_date}）共收錄 {len(repos)} 個 GitHub 最新高星開源軟體與 {len(news)} 則 AI 相關新聞。",
        "",
        "【GitHub 新星精選】",
    ]
    for r in repos[:4]:
        desc = (r.get("ai_intro") or r.get("description") or "熱門新開源專案")[:70]
        lines.append(f"• **{r['full_name']}** (⭐ {r['stars']:,})：{desc}")

    lines.extend(["", "【AI 焦點新聞】"])
    for n in news[:5]:
        lines.append(f"• {n['title']}（{n['source']}）")

    return "\n".join(lines)
