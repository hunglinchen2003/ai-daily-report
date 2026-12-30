"""本機 Ollama 摘要、翻譯與雙語專案介紹生成模組（預設使用 qwen3:30b）。"""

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
                "temperature": 0.35,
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
        """批次為 GitHub 熱門新專案撰寫繁體中文與英文雙語介紹。"""
        if not repos:
            return repos

        repo_briefs = [
            {
                "full_name": r["full_name"],
                "stars": r["stars"],
                "language": r["language"],
                "topics": r.get("topics", [])[:6],
                "description": r.get("description", ""),
                "readme_excerpt": r.get("readme_excerpt", "")[:650],
            }
            for r in repos
        ]

        system_prompt = (
            "你是一位專業的雙語（台灣繁體中文／英文）AI 與開源軟體技術編輯。"
            "請為每個 GitHub 專案各撰寫一段 2 至 3 句的介紹，說明核心功能、技術亮點與適用場景。\n"
            "請務必只回傳 JSON 物件，格式嚴格如下：\n"
            '{"owner/repo": {"zh": "繁體中文介紹", "en": "Concise English introduction"}}\n'
            "不要包含任何額外說明文字。"
        )
        user_prompt = (
            "以下是今日收集到的 GitHub 最新高星開源專案資料，請依 full_name 為鍵輸出中英文介紹：\n\n"
            + json.dumps(repo_briefs, ensure_ascii=False, indent=2)
        )

        try:
            raw = self._chat(system_prompt, user_prompt, format_json=True)
            intro_map = _extract_json_block(raw)
            if isinstance(intro_map, dict):
                for repo in repos:
                    entry = intro_map.get(repo["full_name"])
                    if isinstance(entry, dict):
                        zh = (entry.get("zh") or "").strip()
                        en = (entry.get("en") or "").strip()
                        if zh:
                            repo["ai_intro"] = zh
                        if en:
                            repo["ai_intro_en"] = en
                    elif isinstance(entry, str) and entry.strip():
                        repo["ai_intro"] = entry.strip()
            logger.info("已完成 %d 個 GitHub 專案的雙語介紹", len(repos))
        except Exception as exc:
            logger.warning("Ollama 生成 GitHub 專案介紹失敗，將使用原始簡介: %s", exc)

        for repo in repos:
            if not repo.get("ai_intro"):
                repo["ai_intro"] = repo.get("description") or "暫無專案簡介，請點擊連結查看 GitHub 頁面。"
            if not repo.get("ai_intro_en"):
                repo["ai_intro_en"] = repo.get("description") or "No description available. Click to view on GitHub."

        return repos

    def enrich_news_translations(self, news: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """批次為所有 AI 新聞補齊繁體中文與英文標題及摘要，確保網頁全中文顯示並支援雙語切換。"""
        if not news:
            return news

        news_briefs = [
            {
                "id": idx,
                "lang": n.get("lang", "en"),
                "title": n.get("title", ""),
                "summary": n.get("summary", "")[:220],
            }
            for idx, n in enumerate(news)
        ]

        system_prompt = (
            "你是一位專業的台灣 AI 科技新聞雙語翻譯編輯。\n"
            "請為每則新聞補齊自然流暢的台灣繁體中文（title_zh, summary_zh）與英文（title_en, summary_en）：\n"
            "1. 若原本是英文新聞，請將標題與摘要翻譯為自然道地的台灣繁體中文，並保留精煉英文原文。\n"
            "2. 若原本是繁體中文新聞，請保留自然繁中標題與摘要，並翻譯出精煉的英文標題與摘要。\n"
            "3. 若原始 summary 為空，summary_zh / summary_en 可留空字串 \"\"。\n"
            "請務必只回傳 JSON 陣列，格式為：\n"
            '[{"id": 0, "title_zh": "...", "summary_zh": "...", "title_en": "...", "summary_en": "..."}]'
        )
        user_prompt = (
            "請處理以下新聞清單並回傳 JSON 陣列：\n\n"
            + json.dumps(news_briefs, ensure_ascii=False, indent=2)
        )

        try:
            raw = self._chat(system_prompt, user_prompt, format_json=True)
            parsed = _extract_json_block(raw)
            if isinstance(parsed, dict):
                # 容錯：有些模型會包成 {"items": [...]} 或 {"news": [...]}
                for v in parsed.values():
                    if isinstance(v, list):
                        parsed = v
                        break
            if isinstance(parsed, list):
                by_id = {
                    int(item["id"]): item
                    for item in parsed
                    if isinstance(item, dict) and "id" in item
                }
                for idx, n in enumerate(news):
                    tr = by_id.get(idx)
                    if tr:
                        n["title_zh"] = (tr.get("title_zh") or "").strip() or n["title"]
                        n["summary_zh"] = (tr.get("summary_zh") or "").strip() or n.get("summary", "")
                        n["title_en"] = (tr.get("title_en") or "").strip() or n["title"]
                        n["summary_en"] = (tr.get("summary_en") or "").strip() or n.get("summary", "")
            logger.info("已完成 %d 則 AI 新聞的雙語翻譯", len(news))
        except Exception as exc:
            logger.warning("Ollama 新聞雙語翻譯失敗，將使用原始標題摘要: %s", exc)

        for n in news:
            n.setdefault("title_zh", n["title"])
            n.setdefault("summary_zh", n.get("summary", ""))
            n.setdefault("title_en", n["title"])
            n.setdefault("summary_en", n.get("summary", ""))

        return news

    def generate_daily_briefing(
        self,
        report_date: str,
        repos: list[dict[str, Any]],
        news: list[dict[str, Any]],
    ) -> tuple[str, str]:
        """整合今日 GitHub 熱門專案與 AI 新聞，產出繁體中文（Telegram + WebUI）與英文（WebUI 切換）簡短報告。"""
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
                "title": n.get("title_zh") or n["title"],
                "source": n["source"],
                "summary": (n.get("summary_zh") or n.get("summary", ""))[:180],
            }
            for n in news[:10]
        ]

        system_prompt_zh = (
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
        user_prompt_zh = (
            f"日期：{report_date}\n\n"
            f"=== 今日 GitHub 最新高星開源專案 ===\n"
            f"{json.dumps(compact_repos, ensure_ascii=False, indent=2)}\n\n"
            f"=== 今日 AI 相關新聞 ===\n"
            f"{json.dumps(compact_news, ensure_ascii=False, indent=2)}\n\n"
            "請撰寫今日繁體中文整合簡短報告："
        )

        briefing_zh = ""
        try:
            briefing_zh = self._chat(system_prompt_zh, user_prompt_zh, format_json=False)
            if briefing_zh:
                logger.info("Ollama 繁中整合簡短報告生成完成（%d 字）", len(briefing_zh))
        except Exception as exc:
            logger.error("Ollama 生成繁中整合簡短報告失敗，改用備援摘要: %s", exc)

        if not briefing_zh:
            briefing_zh = build_fallback_briefing(report_date, repos, news)

        # 將繁中簡報精準轉寫為英文版，供 WebUI 切換英文使用
        briefing_en = ""
        try:
            system_prompt_en = (
                "You are a senior AI tech newsletter editor. Translate and adapt the following Traditional Chinese "
                "AI daily briefing into crisp, natural English.\n"
                "Rules:\n"
                "1. Keep the exact 3-section structure using headings:\n"
                "   [Today's AI Trend Summary]\n"
                "   [Top New GitHub Projects]\n"
                "   [Top AI News]\n"
                "2. Use bullet points (•) and **bold** only; no markdown tables or # headings."
            )
            briefing_en = self._chat(system_prompt_en, briefing_zh, format_json=False)
            if briefing_en:
                logger.info("Ollama 英文整合簡短報告生成完成（%d 字元）", len(briefing_en))
        except Exception as exc:
            logger.warning("Ollama 生成英文簡報失敗，改用備援英文摘要: %s", exc)

        if not briefing_en:
            briefing_en = build_fallback_briefing_en(report_date, repos, news)

        return briefing_zh, briefing_en


def build_fallback_briefing(
    report_date: str,
    repos: list[dict[str, Any]],
    news: list[dict[str, Any]],
) -> str:
    """當 Ollama 未啟動或逾時時的繁中備援簡報。"""
    lines = [
        "【今日 AI 趨勢快評】",
        f"本日（{report_date}）共收錄 {len(repos)} 個 GitHub 最新高星開源軟體與 {len(news)} 則 AI 相關新聞。",
        "",
        "【GitHub 新星精選】",
    ]
    for r in repos[:4]:
        desc = (r.get("ai_intro") or r.get("description") or "熱門新開源專案")[:70]
        lines.append(f"• **{r['full_name']}** (⭐ {r['stars']:,})：{desc}")

    lines.extend(["", "【AI 焦點新聞】"])
    for n in news[:5]:
        lines.append(f"• {n.get('title_zh') or n['title']}（{n['source']}）")

    return "\n".join(lines)


def build_fallback_briefing_en(
    report_date: str,
    repos: list[dict[str, Any]],
    news: list[dict[str, Any]],
) -> str:
    """英文備援簡報。"""
    lines = [
        "[Today's AI Trend Summary]",
        f"On {report_date}, we tracked {len(repos)} top new GitHub repositories and {len(news)} AI news stories.",
        "",
        "[Top New GitHub Projects]",
    ]
    for r in repos[:4]:
        desc = (r.get("ai_intro_en") or r.get("description") or "Trending new repo")[:90]
        lines.append(f"• **{r['full_name']}** (⭐ {r['stars']:,}): {desc}")

    lines.extend(["", "[Top AI News]"])
    for n in news[:5]:
        lines.append(f"• {n.get('title_en') or n['title']} ({n['source']})")

    return "\n".join(lines)
