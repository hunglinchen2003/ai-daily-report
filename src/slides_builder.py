"""每日 10 頁 AI 日報投影片資料建置與 PowerPoint (.pptx) 生成模組。"""

from __future__ import annotations

import io
import logging
import re
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

logger = logging.getLogger(__name__)

# 依新聞關鍵字自動匹配視覺圖示與主題色
TOPIC_RULES: list[tuple[str, str, str, str, str]] = [
    (
        r"hack|breach|security|attack|leak|駭|資安|外洩|攻擊|破解",
        "shield",
        "#F43F5E",
        "資安與防護",
        "AI Security",
    ),
    (
        r"hearing|senate|congress|law|regulat|policy|ban|聽證|監管|法規|國會|政策",
        "policy",
        "#F59E0B",
        "法規與治理",
        "AI Policy",
    ),
    (
        r"fund|invest|billion|million|deal|cloud|gpu|chip|nvidia|compute|融資|投資|億美元|算力|晶片|雲端",
        "chip",
        "#06B6D4",
        "算力與資本",
        "Compute & Capital",
    ),
    (
        r"agent|copilot|cursor|code|github|open.?source|mcp|ollama|代理|開源|程式",
        "agent",
        "#8B5CF6",
        "AI 代理與開發",
        "AI Agents",
    ),
    (
        r"openai|anthropic|claude|gemini|grok|deepmind|model|llm|模型",
        "model",
        "#3B82F6",
        "前沿大模型",
        "Frontier Models",
    ),
]


def _classify_news_topic(text: str) -> tuple[str, str, str, str]:
    for pattern, icon, accent, label_zh, label_en in TOPIC_RULES:
        if re.search(pattern, text, re.IGNORECASE):
            return icon, accent, label_zh, label_en
    return "news", "#10B981", "AI 產業動態", "AI Industry"


def _split_sentences(text: str, max_items: int = 3) -> list[str]:
    if not text:
        return []
    cleaned = re.sub(r"\*\*(.+?)\*\*", r"\1", text).strip()
    parts = [p.strip(" •-*") for p in re.split(r"[。！？\n]+|(?<=\.)\s+", cleaned) if p.strip(" •-*")]
    result: list[str] = []
    for p in parts:
        if len(p) >= 6:
            result.append(p)
        if len(result) >= max_items:
            break
    return result


def _extract_briefing_section(briefing: str, header_keyword: str) -> list[str]:
    lines = [l.strip() for l in (briefing or "").splitlines() if l.strip()]
    capture = False
    collected: list[str] = []
    for line in lines:
        if re.match(r"^(【.+】|\[.+\])$", line):
            if header_keyword.lower() in line.lower():
                capture = True
                continue
            if capture:
                break
        elif capture:
            clean = re.sub(r"\*\*(.+?)\*\*", r"\1", line).lstrip("•-* ").strip()
            if clean:
                collected.append(clean)
    return collected


def build_slides_data(
    report_date: str,
    repos: list[dict[str, Any]],
    news: list[dict[str, Any]],
    briefing: str,
    briefing_en: str = "",
    ollama_model: str = "qwen3:30b",
    github_pages_url: str = "",
) -> list[dict[str, Any]]:
    """
    固定產出 10 張結構化投影片資料：
    - 第 1 頁：今日 AI 趨勢總覽
    - 第 2～5 頁：GitHub 最新高星開源專案 Top 4
    - 第 6～9 頁：今日 AI 焦點新聞 Top 4
    - 第 10 頁：今日總結與關注焦點
    """
    slides: list[dict[str, Any]] = []
    total_stars = sum(int(r.get("stars", 0)) for r in repos)

    # --- Slide 1: 封面與今日趨勢總覽 ---
    trend_zh = _extract_briefing_section(briefing, "趨勢") or _split_sentences(briefing, 3)
    trend_en = _extract_briefing_section(briefing_en, "Trend") or _split_sentences(briefing_en, 3)
    overview_bullets_zh = _split_sentences("。".join(trend_zh), 3) or [
        f"本日共追蹤 {len(repos)} 個 GitHub 最新高星開源專案，累積突破 {total_stars:,} 顆星。",
        f"彙整 {len(news)} 則跨國 AI 產業與技術焦點新聞，由本機 {ollama_model} 完成雙語統整。",
        "涵蓋開源工具、AI 代理生態、模型安全與算力基礎設施最新動態。",
    ]
    overview_bullets_en = _split_sentences(" ".join(trend_en), 3) or [
        f"Tracked {len(repos)} top newly created GitHub repositories totaling {total_stars:,} stars.",
        f"Curated {len(news)} global AI news stories summarized by local {ollama_model}.",
        "Covers open-source tools, AI agent ecosystems, model security, and compute infrastructure.",
    ]

    slides.append(
        {
            "index": 1,
            "type": "overview",
            "badge_zh": "01 / 今日趨勢總覽",
            "badge_en": "01 / Daily Overview",
            "title_zh": f"AI 新聞與 GitHub 每日快報｜{report_date}",
            "title_en": f"AI News & GitHub Daily Briefing | {report_date}",
            "bullets_zh": overview_bullets_zh,
            "bullets_en": overview_bullets_en,
            "visual": {
                "icon": "radar",
                "accent": "#6366F1",
                "metric_value": f"{total_stars:,}",
                "metric_label_zh": "本日收錄專案總星數",
                "metric_label_en": "Total Repo Stars Today",
                "sub_metrics": [
                    {"label_zh": "GitHub 新星", "label_en": "New Repos", "value": f"{len(repos)}"},
                    {"label_zh": "AI 焦點新聞", "label_en": "AI News", "value": f"{len(news)}"},
                    {"label_zh": "摘要模型", "label_en": "Local LLM", "value": ollama_model},
                ],
                "tags": ["GitHub Trending", "AI News", "Local Ollama"],
            },
            "source_zh": f"出處：AI 新聞與 GitHub 每日快報系統（本機 Ollama {ollama_model} 自動彙整）",
            "source_en": f"Source: AI News & GitHub Daily Report (Summarized by local Ollama {ollama_model})",
            "source_url": github_pages_url or "https://github.com",
        }
    )

    # --- Slides 2-5: Top 4 GitHub Repos ---
    repo_colors = ["#F59E0B", "#06B6D4", "#8B5CF6", "#10B981"]
    top_repos = repos[:4]
    for i in range(4):
        slide_num = 2 + i
        if i < len(top_repos):
            r = top_repos[i]
            intro_zh = r.get("ai_intro") or r.get("description") or "熱門新興開源專案。"
            intro_en = r.get("ai_intro_en") or r.get("description") or "Trending newly created open-source repository."
            bullets_zh = _split_sentences(intro_zh, 3)
            if len(bullets_zh) < 2:
                bullets_zh.append(f"主要開發語言為 {r.get('language') or 'Unknown'}，目前累積 {r.get('stars', 0):,} 顆星與 {r.get('forks', 0):,} 次分支。")
            bullets_en = _split_sentences(intro_en, 3)
            if len(bullets_en) < 2:
                bullets_en.append(f"Built with {r.get('language') or 'Unknown'}, reaching {r.get('stars', 0):,} stars and {r.get('forks', 0):,} forks.")

            created_day = (r.get("created_at") or "")[:10]
            topics = (r.get("topics") or [])[:4] or [r.get("language") or "Open Source", r.get("category") or "GitHub"]

            slides.append(
                {
                    "index": slide_num,
                    "type": "repo",
                    "badge_zh": f"{slide_num:02d} / GitHub 新星 #{i + 1}",
                    "badge_en": f"{slide_num:02d} / GitHub Star #{i + 1}",
                    "title_zh": f"{r['full_name']}（⭐ {r['stars']:,}）",
                    "title_en": f"{r['full_name']} (⭐ {r['stars']:,})",
                    "bullets_zh": bullets_zh,
                    "bullets_en": bullets_en,
                    "visual": {
                        "icon": "repo",
                        "accent": repo_colors[i % len(repo_colors)],
                        "metric_value": f"⭐ {r['stars']:,}",
                        "metric_label_zh": r.get("category") or "GitHub 熱門新專案",
                        "metric_label_en": "AI Spotlight" if r.get("category") == "AI 焦點" else "Trending New Repo",
                        "sub_metrics": [
                            {"label_zh": "程式語言", "label_en": "Language", "value": r.get("language") or "Unknown"},
                            {"label_zh": "Forks", "label_en": "Forks", "value": f"{r.get('forks', 0):,}"},
                            {"label_zh": "建立日期", "label_en": "Created", "value": created_day or report_date},
                        ],
                        "tags": topics,
                    },
                    "source_zh": f"出處：GitHub 專案 {r['full_name']}｜{r['html_url']}",
                    "source_en": f"Source: GitHub {r['full_name']} | {r['html_url']}",
                    "source_url": r["html_url"],
                }
            )
        else:
            slides.append(
                {
                    "index": slide_num,
                    "type": "repo",
                    "badge_zh": f"{slide_num:02d} / GitHub 新星",
                    "badge_en": f"{slide_num:02d} / GitHub Spotlight",
                    "title_zh": "本日暫無更多新專案資料",
                    "title_en": "No Additional Repositories Today",
                    "bullets_zh": ["請查看完整 WebUI 以探索更多開源專案。"],
                    "bullets_en": ["Check the full WebUI to explore more repositories."],
                    "visual": {
                        "icon": "repo",
                        "accent": "#64748B",
                        "metric_value": "—",
                        "metric_label_zh": "GitHub",
                        "metric_label_en": "GitHub",
                        "sub_metrics": [],
                        "tags": ["GitHub"],
                    },
                    "source_zh": "出處：GitHub Search API",
                    "source_en": "Source: GitHub Search API",
                    "source_url": "https://github.com/trending",
                }
            )

    # --- Slides 6-9: Top 4 AI News ---
    top_news = news[:4]
    for i in range(4):
        slide_num = 6 + i
        if i < len(top_news):
            n = top_news[i]
            title_zh = n.get("title_zh") or n["title"]
            title_en = n.get("title_en") or n["title"]
            summary_zh = n.get("summary_zh") or n.get("summary") or ""
            summary_en = n.get("summary_en") or n.get("summary") or ""

            icon, accent, topic_zh, topic_en = _classify_news_topic(f"{title_zh} {title_en} {summary_zh}")

            bullets_zh = _split_sentences(summary_zh, 3)
            if not bullets_zh:
                bullets_zh = [
                    f"重點事件：{title_zh}",
                    f"由 {n.get('source', '科技媒體')} 報導，屬於今日「{topic_zh}」核心焦點。",
                ]
            else:
                bullets_zh.append(f"分類標籤：{topic_zh}｜報導來源：{n.get('source', 'AI News')}。")

            bullets_en = _split_sentences(summary_en, 3)
            if not bullets_en:
                bullets_en = [
                    f"Headline: {title_en}",
                    f"Reported by {n.get('source', 'Tech Media')} under today's {topic_en} coverage.",
                ]
            else:
                bullets_en.append(f"Category: {topic_en} | Source: {n.get('source', 'AI News')}.")

            pub_date = (n.get("published_at") or report_date)[:10]
            slides.append(
                {
                    "index": slide_num,
                    "type": "news",
                    "badge_zh": f"{slide_num:02d} / AI 新聞焦點 #{i + 1}",
                    "badge_en": f"{slide_num:02d} / AI News #{i + 1}",
                    "title_zh": title_zh,
                    "title_en": title_en,
                    "bullets_zh": bullets_zh,
                    "bullets_en": bullets_en,
                    "visual": {
                        "icon": icon,
                        "accent": accent,
                        "metric_value": topic_zh,
                        "metric_value_en": topic_en,
                        "metric_label_zh": n.get("source") or "AI 科技媒體",
                        "metric_label_en": n.get("source") or "AI Tech Media",
                        "sub_metrics": [
                            {"label_zh": "發布日期", "label_en": "Published", "value": pub_date},
                            {"label_zh": "原始語系", "label_en": "Origin", "value": "國際媒體" if n.get("lang") == "en" else "中文媒體"},
                        ],
                        "tags": [topic_zh, n.get("source") or "AI News"],
                    },
                    "source_zh": f"出處：{n.get('source', 'AI News')}（{pub_date}）",
                    "source_en": f"Source: {n.get('source', 'AI News')} ({pub_date})",
                    "source_url": n.get("url") or "",
                }
            )
        else:
            slides.append(
                {
                    "index": slide_num,
                    "type": "news",
                    "badge_zh": f"{slide_num:02d} / AI 新聞焦點",
                    "badge_en": f"{slide_num:02d} / AI News",
                    "title_zh": "本日暫無更多新聞資料",
                    "title_en": "No Additional News Today",
                    "bullets_zh": ["請查看完整 WebUI 瀏覽所有新聞來源。"],
                    "bullets_en": ["View the full WebUI for all news sources."],
                    "visual": {
                        "icon": "news",
                        "accent": "#10B981",
                        "metric_value": "AI News",
                        "metric_label_zh": "新聞雷達",
                        "metric_label_en": "News Radar",
                        "sub_metrics": [],
                        "tags": ["AI"],
                    },
                    "source_zh": "出處：AI 新聞聚合模組",
                    "source_en": "Source: AI News Aggregator",
                    "source_url": github_pages_url or "",
                }
            )

    # --- Slide 10: 今日總結與明日觀察 ---
    news_highlights_zh = _extract_briefing_section(briefing, "新聞")[:3]
    news_highlights_en = _extract_briefing_section(briefing_en, "News")[:3]
    top_langs = list(dict.fromkeys([r.get("language") for r in repos if r.get("language") and r.get("language") != "Unknown"]))[:4]

    summary_bullets_zh = [
        f"開源趨勢：今日前 {len(repos)} 名新專案以 {', '.join(top_langs) if top_langs else '多元技術棧'} 為主力，最高星數達 {repos[0]['stars']:,} 顆星。" if repos else "持續關注每日 GitHub 新星專案動向。",
        *(news_highlights_zh[:2] if news_highlights_zh else ["AI 產業正加速從模型能力競賽轉向安全治理、算力擴張與實際應用落地。"]),
        "建議行動：可點選 WebUI 追蹤有興趣的開源倉庫，並持續透過每日 02:00 自動日報掌握最新變化。",
    ]
    summary_bullets_en = [
        f"Open-Source Pulse: Top {len(repos)} new repos led by {', '.join(top_langs) if top_langs else 'diverse stacks'}, peaking at {repos[0]['stars']:,} stars." if repos else "Keep tracking daily trending GitHub projects.",
        *(news_highlights_en[:2] if news_highlights_en else ["The AI industry continues shifting toward governance, compute scale, and real-world agent workflows."]),
        "Next Step: Bookmark key repositories on the WebUI and review tomorrow's automated 02:00 briefing.",
    ]

    slides.append(
        {
            "index": 10,
            "type": "summary",
            "badge_zh": "10 / 總結與展望",
            "badge_en": "10 / Key Takeaways",
            "title_zh": f"今日 AI 觀察總結與行動建議（{report_date}）",
            "title_en": f"Daily Takeaways & What to Watch ({report_date})",
            "bullets_zh": summary_bullets_zh,
            "bullets_en": summary_bullets_en,
            "visual": {
                "icon": "rocket",
                "accent": "#22D3EE",
                "metric_value": "10 / 10",
                "metric_label_zh": "每日自動更新・02:00",
                "metric_label_en": "Auto-Updated Daily 02:00",
                "sub_metrics": [
                    {"label_zh": "熱門語言", "label_en": "Top Langs", "value": ", ".join(top_langs[:2]) or "AI/ML"},
                    {"label_zh": "推播管道", "label_en": "Delivery", "value": "WebUI + TG"},
                ],
                "tags": top_langs or ["AI", "GitHub", "Ollama"],
            },
            "source_zh": f"出處：GitHub API・Google News・TechCrunch・The Verge・Hacker News｜{github_pages_url or 'GitHub Pages'}",
            "source_en": f"Sources: GitHub API, Google News, TechCrunch, The Verge, Hacker News | {github_pages_url or 'GitHub Pages'}",
            "source_url": github_pages_url or "https://github.com",
        }
    )

    return slides


# ============================================================
# PowerPoint (.pptx) 生成（含 Pillow 繪製高解析主題圖示）
# ============================================================

def _hex_to_rgb(hex_color: str) -> tuple[int, int, int]:
    h = hex_color.lstrip("#")
    if len(h) != 6:
        return (99, 102, 241)
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def _render_icon_png(icon_name: str, accent_hex: str, size: int = 240) -> io.BytesIO:
    """用 Pillow 繪製高解析透明底向量風格圖示 PNG，嵌入投影片右側。"""
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    r, g, b = _hex_to_rgb(accent_hex)
    accent = (r, g, b, 255)
    soft = (r, g, b, 48)
    white = (241, 245, 249, 255)

    cx, cy = size // 2, size // 2
    # 柔和光暈底圓
    draw.ellipse((14, 14, size - 14, size - 14), fill=soft, outline=accent, width=4)

    if icon_name == "radar":
        for rad in (76, 52, 28):
            draw.ellipse((cx - rad, cy - rad, cx + rad, cy + rad), outline=white, width=3)
        draw.line((cx, cy - 80, cx, cy + 80), fill=accent, width=3)
        draw.line((cx - 80, cy, cx + 80, cy), fill=accent, width=3)
        draw.line((cx, cy, cx + 56, cy - 52), fill=white, width=6)
        draw.ellipse((cx + 42, cy - 62, cx + 60, cy - 44), fill=accent)
    elif icon_name == "repo":
        # 五角星圖示
        import math
        pts = []
        for k in range(10):
            angle = math.radians(-90 + k * 36)
            rad = 68 if k % 2 == 0 else 30
            pts.append((cx + rad * math.cos(angle), cy + rad * math.sin(angle)))
        draw.polygon(pts, fill=accent, outline=white)
    elif icon_name == "shield":
        pts = [
            (cx, cy - 72),
            (cx + 58, cy - 48),
            (cx + 50, cy + 20),
            (cx, cy + 74),
            (cx - 50, cy + 20),
            (cx - 58, cy - 48),
        ]
        draw.polygon(pts, fill=(r, g, b, 90), outline=white)
        draw.line((cx - 22, cy + 2, cx - 4, cy + 22, cx + 28, cy - 18), fill=white, width=8)
    elif icon_name == "chip":
        draw.rounded_rectangle((cx - 46, cy - 46, cx + 46, cy + 46), radius=14, fill=(r, g, b, 95), outline=white, width=5)
        draw.rounded_rectangle((cx - 20, cy - 20, cx + 20, cy + 20), radius=6, fill=accent)
        for offset in (-26, 0, 26):
            draw.line((cx + offset, cy - 70, cx + offset, cy - 46), fill=white, width=5)
            draw.line((cx + offset, cy + 46, cx + offset, cy + 70), fill=white, width=5)
            draw.line((cx - 70, cy + offset, cx - 46, cy + offset), fill=white, width=5)
            draw.line((cx + 46, cy + offset, cx + 70, cy + offset), fill=white, width=5)
    elif icon_name == "policy":
        # 天平圖示
        draw.line((cx, cy - 58, cx, cy + 56), fill=white, width=6)
        draw.line((cx - 54, cy - 32, cx + 54, cy - 32), fill=white, width=6)
        draw.line((cx - 38, cy + 56, cx + 38, cy + 56), fill=accent, width=8)
        draw.ellipse((cx - 66, cy - 4, cx - 26, cy + 26), outline=white, width=5)
        draw.ellipse((cx + 26, cy - 4, cx + 66, cy + 26), outline=white, width=5)
    elif icon_name == "agent" or icon_name == "model":
        # 節點網路圖示
        nodes = [(cx, cy - 54), (cx - 54, cy + 28), (cx + 54, cy + 28), (cx, cy + 6)]
        for a in range(len(nodes)):
            for b_idx in range(a + 1, len(nodes)):
                draw.line((nodes[a], nodes[b_idx]), fill=white, width=4)
        for nx, ny in nodes:
            draw.ellipse((nx - 16, ny - 16, nx + 16, ny + 16), fill=accent, outline=white, width=4)
    elif icon_name == "rocket":
        pts = [(cx, cy - 72), (cx + 32, cy - 18), (cx + 24, cy + 44), (cx - 24, cy + 44), (cx - 32, cy - 18)]
        draw.polygon(pts, fill=(r, g, b, 110), outline=white)
        draw.ellipse((cx - 12, cy - 26, cx + 12, cy - 2), fill=white)
        draw.polygon([(cx - 16, cy + 48), (cx, cy + 74), (cx + 16, cy + 48)], fill=accent)
    else:
        # 新聞卡片圖示
        draw.rounded_rectangle((cx - 56, cy - 48, cx + 56, cy + 48), radius=12, fill=(r, g, b, 90), outline=white, width=5)
        draw.rectangle((cx - 38, cy - 28, cx + 38, cy - 12), fill=accent)
        draw.line((cx - 38, cy + 4, cx + 38, cy + 4), fill=white, width=5)
        draw.line((cx - 38, cy + 22, cx + 18, cy + 22), fill=white, width=5)

    buf = io.BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)
    return buf


def render_pptx(slides: list[dict[str, Any]], report_date: str, output_path: Path) -> Path:
    """將 10 頁結構化投影片輸出為 16:9 寬螢幕 PowerPoint (.pptx)。"""
    output_path.parent.mkdir(parents=True, exist_ok=True)

    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank_layout = prs.slide_layouts[6]

    bg_color = RGBColor(11, 16, 32)
    card_color = RGBColor(21, 29, 52)
    footer_bg = RGBColor(15, 23, 42)
    text_main = RGBColor(238, 242, 255)
    text_muted = RGBColor(148, 163, 184)
    font_name = "Microsoft JhengHei"

    for s in slides:
        slide = prs.slides.add_slide(blank_layout)

        # 深色背景
        bg = slide.background
        fill = bg.fill
        fill.solid()
        fill.fore_color.rgb = bg_color

        visual = s.get("visual") or {}
        accent_hex = visual.get("accent", "#6366F1")
        ar, ag, ab = _hex_to_rgb(accent_hex)
        accent_rgb = RGBColor(ar, ag, ab)

        # 頂部色條
        top_bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(0.1))
        top_bar.fill.solid()
        top_bar.fill.fore_color.rgb = accent_rgb
        top_bar.line.fill.background()

        # 左上角標籤（頁次 + 分類）
        badge_box = slide.shapes.add_textbox(Inches(0.7), Inches(0.35), Inches(5.5), Inches(0.4))
        tf_badge = badge_box.text_frame
        tf_badge.word_wrap = True
        p_badge = tf_badge.paragraphs[0]
        p_badge.text = s.get("badge_zh", f"{s['index']:02d} / 10")
        p_badge.font.name = font_name
        p_badge.font.size = Pt(14)
        p_badge.font.bold = True
        p_badge.font.color.rgb = accent_rgb

        # 右上角日期
        date_box = slide.shapes.add_textbox(Inches(9.8), Inches(0.35), Inches(2.8), Inches(0.4))
        p_date = date_box.text_frame.paragraphs[0]
        p_date.text = f"AI 日報｜{report_date}"
        p_date.alignment = PP_ALIGN.RIGHT
        p_date.font.name = font_name
        p_date.font.size = Pt(13)
        p_date.font.color.rgb = text_muted

        # 標題
        title_box = slide.shapes.add_textbox(Inches(0.7), Inches(0.8), Inches(11.9), Inches(1.05))
        tf_title = title_box.text_frame
        tf_title.word_wrap = True
        p_title = tf_title.paragraphs[0]
        title_text = s.get("title_zh", "")
        p_title.text = title_text
        p_title.font.name = font_name
        p_title.font.size = Pt(28 if len(title_text) <= 28 else 23)
        p_title.font.bold = True
        p_title.font.color.rgb = text_main

        # 標題底部分隔線
        divider = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.7), Inches(1.92), Inches(11.9), Inches(0.03))
        divider.fill.solid()
        divider.fill.fore_color.rgb = RGBColor(51, 65, 85)
        divider.line.fill.background()

        # 左側文字卡片
        left_card = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.7), Inches(2.18), Inches(7.35), Inches(4.35))
        left_card.fill.solid()
        left_card.fill.fore_color.rgb = card_color
        left_card.line.color.rgb = RGBColor(51, 65, 85)
        left_card.line.width = Pt(1)

        text_box = slide.shapes.add_textbox(Inches(1.0), Inches(2.42), Inches(6.75), Inches(3.9))
        tf_body = text_box.text_frame
        tf_body.word_wrap = True
        bullets = s.get("bullets_zh") or []
        for idx, bullet in enumerate(bullets[:4]):
            p = tf_body.paragraphs[0] if idx == 0 else tf_body.add_paragraph()
            p.text = f"▸  {bullet}"
            p.font.name = font_name
            p.font.size = Pt(18 if len(bullets) <= 3 else 16)
            p.font.color.rgb = text_main
            p.space_after = Pt(14)

        # 右側視覺圖示卡片
        right_card = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(8.35), Inches(2.18), Inches(4.25), Inches(4.35))
        right_card.fill.solid()
        right_card.fill.fore_color.rgb = card_color
        right_card.line.color.rgb = accent_rgb
        right_card.line.width = Pt(1.5)

        # 嵌入高解析圖示 PNG
        icon_stream = _render_icon_png(visual.get("icon", "news"), accent_hex)
        slide.shapes.add_picture(icon_stream, Inches(9.62), Inches(2.42), width=Inches(1.7), height=Inches(1.7))

        # 右側大指標
        metric_box = slide.shapes.add_textbox(Inches(8.55), Inches(4.22), Inches(3.85), Inches(0.65))
        p_m = metric_box.text_frame.paragraphs[0]
        p_m.text = str(visual.get("metric_value", ""))
        p_m.alignment = PP_ALIGN.CENTER
        p_m.font.name = font_name
        p_m.font.size = Pt(24)
        p_m.font.bold = True
        p_m.font.color.rgb = accent_rgb

        label_box = slide.shapes.add_textbox(Inches(8.55), Inches(4.82), Inches(3.85), Inches(0.4))
        p_l = label_box.text_frame.paragraphs[0]
        p_l.text = str(visual.get("metric_label_zh", ""))
        p_l.alignment = PP_ALIGN.CENTER
        p_l.font.name = font_name
        p_l.font.size = Pt(13)
        p_l.font.color.rgb = text_muted

        # 右側底部子指標
        sub_metrics = visual.get("sub_metrics") or []
        if sub_metrics:
            sub_text = "  |  ".join(f"{m.get('label_zh', '')}: {m.get('value', '')}" for m in sub_metrics[:2])
            sub_box = slide.shapes.add_textbox(Inches(8.5), Inches(5.45), Inches(3.95), Inches(0.85))
            tf_sub = sub_box.text_frame
            tf_sub.word_wrap = True
            p_sub = tf_sub.paragraphs[0]
            p_sub.text = sub_text
            p_sub.alignment = PP_ALIGN.CENTER
            p_sub.font.name = font_name
            p_sub.font.size = Pt(12)
            p_sub.font.color.rgb = text_main

        # 下方出處列
        footer_bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(6.82), Inches(13.333), Inches(0.68))
        footer_bar.fill.solid()
        footer_bar.fill.fore_color.rgb = footer_bg
        footer_bar.line.fill.background()

        src_box = slide.shapes.add_textbox(Inches(0.7), Inches(6.95), Inches(10.6), Inches(0.42))
        tf_src = src_box.text_frame
        tf_src.word_wrap = True
        tf_src.vertical_anchor = MSO_ANCHOR.MIDDLE
        p_src = tf_src.paragraphs[0]
        p_src.text = s.get("source_zh", "")
        p_src.font.name = font_name
        p_src.font.size = Pt(11.5)
        p_src.font.color.rgb = text_muted

        page_box = slide.shapes.add_textbox(Inches(11.5), Inches(6.95), Inches(1.1), Inches(0.42))
        p_page = page_box.text_frame.paragraphs[0]
        p_page.text = f"{s['index']:02d} / {len(slides):02d}"
        p_page.alignment = PP_ALIGN.RIGHT
        p_page.font.name = font_name
        p_page.font.size = Pt(12)
        p_page.font.bold = True
        p_page.font.color.rgb = accent_rgb

    prs.save(str(output_path))
    logger.info("已產生 10 頁簡報檔案：%s", output_path)
    return output_path
