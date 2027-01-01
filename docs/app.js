(() => {
  const I18N = {
    zh: {
      pageTitle: "AI 新聞與 GitHub 每日快報",
      brandTitle: "AI 新聞與 GitHub 日報",
      brandSubtitle: "每日清晨 02:00 自動收集・本機 Ollama 深度統整",
      selectDate: "選擇日期",
      searchPlaceholder: "搜尋專案、語言或新聞...",
      statDate: "日報日期",
      statRepos: "GitHub 新星專案",
      statStars: "專案累積星星數",
      statNews: "收錄 AI 新聞",
      briefingPill: "Ollama 整合簡報",
      briefingTitle: "每日 AI 趨勢與重點速覽",
      loadingBriefing: "正在載入今日整合報告...",
      noBriefing: "尚無整合簡報內容。",
      slidesPill: "每日 10 頁簡報",
      slidesTitle: "AI 日報重點投影片（標題・左文右圖・下附出處）",
      downloadPptx: "下載 10 頁 PPTX",
      fullscreenBtn: "全螢幕播放",
      exitFullscreenBtn: "結束全螢幕",
      prevSlide: "上一頁",
      nextSlide: "下一頁",
      loadingSlides: "正在載入投影片...",
      noSlides: "本期日報尚未產生投影片。",
      reposPill: "GitHub 熱門新星",
      reposTitle: "最新高星開源軟體精選",
      repoCount: (n) => `${n} 個專案`,
      noRepos: "沒有符合篩選條件的 GitHub 專案。",
      noRepoDesc: "暫無簡介",
      newsPill: "AI 焦點雷達",
      newsTitle: "今日 AI 焦點新聞",
      tabAll: "全部",
      tabZh: "中文媒體",
      tabEn: "國際媒體",
      noNews: "沒有符合篩選條件的新聞。",
      modelPrefix: "本機模型：",
      updatedPrefix: "資料更新時間：",
      footerPowered: "由 Python + 本機 Ollama + GitHub Pages 自動建置",
      catMap: { "AI 焦點": "AI 焦點", "全站熱門": "全站熱門" },
      intlBadge: "國際編譯",
      zhBadge: "中文來源",
    },
    en: {
      pageTitle: "AI News & GitHub Daily Report",
      brandTitle: "AI News & GitHub Daily",
      brandSubtitle: "Auto-collected daily at 02:00 · Summarized by local Ollama",
      selectDate: "Select Date",
      searchPlaceholder: "Search repos, languages, or news...",
      statDate: "Report Date",
      statRepos: "Top New Repos",
      statStars: "Total Stars",
      statNews: "AI News Articles",
      briefingPill: "Ollama Daily Briefing",
      briefingTitle: "Daily AI Trends & Key Takeaways",
      loadingBriefing: "Loading today's briefing...",
      noBriefing: "No briefing available yet.",
      slidesPill: "10-Slide Daily Deck",
      slidesTitle: "Daily AI Briefing Slides (Title · Text + Visual · Source)",
      downloadPptx: "Download 10-Slide PPTX",
      fullscreenBtn: "Fullscreen",
      exitFullscreenBtn: "Exit Fullscreen",
      prevSlide: "Prev",
      nextSlide: "Next",
      loadingSlides: "Loading slides...",
      noSlides: "No slides available for this date.",
      reposPill: "GitHub Trending New",
      reposTitle: "Top Newly Created Open-Source Projects",
      repoCount: (n) => `${n} ${n === 1 ? "project" : "projects"}`,
      noRepos: "No GitHub projects match your filter.",
      noRepoDesc: "No description available.",
      newsPill: "AI News Radar",
      newsTitle: "Today's Top AI News",
      tabAll: "All",
      tabZh: "Chinese Media",
      tabEn: "Global Media",
      noNews: "No news articles match your filter.",
      modelPrefix: "Local Model: ",
      updatedPrefix: "Updated: ",
      footerPowered: "Powered by Python + Local Ollama + GitHub Pages",
      catMap: { "AI 焦點": "AI Spotlight", "全站熱門": "Trending All" },
      intlBadge: "Global",
      zhBadge: "ZH Source",
    },
  };

  const DOCS_BASE = window.AI_DAILY_DOCS_BASE || "";
  const DATA_BASE = window.AI_DAILY_DATA_BASE || "data";

  const dateSelect = document.getElementById("date-select");
  const searchInput = document.getElementById("search-input");
  const themeToggle = document.getElementById("theme-toggle");
  const statusBanner = document.getElementById("status-banner");
  const langButtons = document.querySelectorAll(".lang-btn");

  const statDate = document.getElementById("stat-date");
  const statRepos = document.getElementById("stat-repos");
  const statStars = document.getElementById("stat-stars");
  const statNews = document.getElementById("stat-news");
  const metaModel = document.getElementById("meta-model");
  const briefingContent = document.getElementById("briefing-content");

  const slideStageWrap = document.getElementById("slide-stage-wrap");
  const slideStage = document.getElementById("slide-stage");
  const slideDots = document.getElementById("slide-dots");
  const slidePrev = document.getElementById("slide-prev");
  const slideNext = document.getElementById("slide-next");
  const slideFullscreen = document.getElementById("slide-fullscreen");
  const pptxDownload = document.getElementById("pptx-download");

  const reposGrid = document.getElementById("repos-grid");
  const repoCountLabel = document.getElementById("repo-count-label");
  const newsList = document.getElementById("news-list");
  const footerUpdated = document.getElementById("footer-updated");
  const tabButtons = document.querySelectorAll(".tab-btn");

  let currentReport = null;
  let activeNewsFilter = "all";
  let searchQuery = "";
  let uiLang = localStorage.getItem("ai-daily-ui-lang") || "zh";
  let currentSlideIdx = 0;

  function t(key) {
    return (I18N[uiLang] || I18N.zh)[key];
  }

  function escapeHtml(str) {
    return String(str ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function formatInlineMarkdown(text) {
    return escapeHtml(text).replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>");
  }

  function formatTime(isoStr) {
    if (!isoStr) return "";
    const d = new Date(isoStr);
    if (Number.isNaN(d.getTime())) return isoStr;
    return d.toLocaleString(uiLang === "zh" ? "zh-TW" : "en-US", {
      month: "2-digit",
      day: "2-digit",
      hour: "2-digit",
      minute: "2-digit",
      hour12: false,
    });
  }

  function showBanner(msg) {
    statusBanner.textContent = msg;
    statusBanner.classList.remove("hidden");
  }

  function hideBanner() {
    statusBanner.classList.add("hidden");
  }

  function buildSlideSvg(icon, accent) {
    const c = escapeHtml(accent || "#6366F1");
    const icons = {
      radar: `
        <svg viewBox="0 0 120 120" width="110" height="110" fill="none">
          <circle cx="60" cy="60" r="52" fill="${c}" fill-opacity="0.14" stroke="${c}" stroke-width="3"/>
          <circle cx="60" cy="60" r="36" stroke="currentColor" stroke-opacity="0.45" stroke-width="2"/>
          <circle cx="60" cy="60" r="20" stroke="currentColor" stroke-opacity="0.6" stroke-width="2"/>
          <line x1="60" y1="12" x2="60" y2="108" stroke="${c}" stroke-opacity="0.4" stroke-width="2"/>
          <line x1="12" y1="60" x2="108" y2="60" stroke="${c}" stroke-opacity="0.4" stroke-width="2"/>
          <line x1="60" y1="60" x2="92" y2="30" stroke="${c}" stroke-width="4" stroke-linecap="round"/>
          <circle cx="92" cy="30" r="6" fill="${c}"/>
        </svg>`,
      repo: `
        <svg viewBox="0 0 120 120" width="110" height="110" fill="none">
          <circle cx="60" cy="60" r="52" fill="${c}" fill-opacity="0.14" stroke="${c}" stroke-width="3"/>
          <path d="M60 22L70.5 44.5L95 47.5L77 64.5L81.5 89L60 77L38.5 89L43 64.5L25 47.5L49.5 44.5L60 22Z" fill="${c}" stroke="currentColor" stroke-width="2.5" stroke-linejoin="round"/>
        </svg>`,
      shield: `
        <svg viewBox="0 0 120 120" width="110" height="110" fill="none">
          <circle cx="60" cy="60" r="52" fill="${c}" fill-opacity="0.14" stroke="${c}" stroke-width="3"/>
          <path d="M60 22L92 35V62C92 80 78 93 60 100C42 93 28 80 28 62V35L60 22Z" fill="${c}" fill-opacity="0.28" stroke="currentColor" stroke-width="3"/>
          <path d="M46 61L56 71L76 49" stroke="${c}" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/>
        </svg>`,
      chip: `
        <svg viewBox="0 0 120 120" width="110" height="110" fill="none">
          <circle cx="60" cy="60" r="52" fill="${c}" fill-opacity="0.14" stroke="${c}" stroke-width="3"/>
          <rect x="35" y="35" width="50" height="50" rx="10" fill="${c}" fill-opacity="0.25" stroke="currentColor" stroke-width="3"/>
          <rect x="48" y="48" width="24" height="24" rx="5" fill="${c}"/>
          <path d="M46 21V35M60 21V35M74 21V35M46 85V99M60 85V99M74 85V99M21 46H35M21 60H35M21 74H35M85 46H99M85 60H99M85 74H99" stroke="currentColor" stroke-width="3" stroke-linecap="round"/>
        </svg>`,
      policy: `
        <svg viewBox="0 0 120 120" width="110" height="110" fill="none">
          <circle cx="60" cy="60" r="52" fill="${c}" fill-opacity="0.14" stroke="${c}" stroke-width="3"/>
          <line x1="60" y1="26" x2="60" y2="90" stroke="currentColor" stroke-width="3.5"/>
          <line x1="30" y1="42" x2="90" y2="42" stroke="currentColor" stroke-width="3.5"/>
          <line x1="40" y1="90" x2="80" y2="90" stroke="${c}" stroke-width="5" stroke-linecap="round"/>
          <path d="M30 42L21 64H39L30 42Z" fill="${c}" fill-opacity="0.35" stroke="currentColor" stroke-width="2.5"/>
          <path d="M90 42L81 64H99L90 42Z" fill="${c}" fill-opacity="0.35" stroke="currentColor" stroke-width="2.5"/>
        </svg>`,
      agent: `
        <svg viewBox="0 0 120 120" width="110" height="110" fill="none">
          <circle cx="60" cy="60" r="52" fill="${c}" fill-opacity="0.14" stroke="${c}" stroke-width="3"/>
          <line x1="60" y1="30" x2="32" y2="76" stroke="currentColor" stroke-opacity="0.6" stroke-width="2.5"/>
          <line x1="60" y1="30" x2="88" y2="76" stroke="currentColor" stroke-opacity="0.6" stroke-width="2.5"/>
          <line x1="32" y1="76" x2="88" y2="76" stroke="currentColor" stroke-opacity="0.6" stroke-width="2.5"/>
          <line x1="60" y1="30" x2="60" y2="62" stroke="${c}" stroke-width="3"/>
          <circle cx="60" cy="30" r="9" fill="${c}" stroke="currentColor" stroke-width="2.5"/>
          <circle cx="32" cy="76" r="9" fill="${c}" stroke="currentColor" stroke-width="2.5"/>
          <circle cx="88" cy="76" r="9" fill="${c}" stroke="currentColor" stroke-width="2.5"/>
          <circle cx="60" cy="62" r="10" fill="currentColor"/>
        </svg>`,
      rocket: `
        <svg viewBox="0 0 120 120" width="110" height="110" fill="none">
          <circle cx="60" cy="60" r="52" fill="${c}" fill-opacity="0.14" stroke="${c}" stroke-width="3"/>
          <path d="M60 22C74 36 77 56 73 78H47C43 56 46 36 60 22Z" fill="${c}" fill-opacity="0.35" stroke="currentColor" stroke-width="3"/>
          <circle cx="60" cy="50" r="7" fill="currentColor"/>
          <path d="M51 82L60 98L69 82H51Z" fill="${c}"/>
        </svg>`,
      news: `
        <svg viewBox="0 0 120 120" width="110" height="110" fill="none">
          <circle cx="60" cy="60" r="52" fill="${c}" fill-opacity="0.14" stroke="${c}" stroke-width="3"/>
          <rect x="28" y="34" width="64" height="52" rx="8" fill="${c}" fill-opacity="0.22" stroke="currentColor" stroke-width="3"/>
          <rect x="38" y="44" width="44" height="10" rx="3" fill="${c}"/>
          <line x1="38" y1="64" x2="82" y2="64" stroke="currentColor" stroke-width="3" stroke-linecap="round"/>
          <line x1="38" y1="74" x2="66" y2="74" stroke="currentColor" stroke-width="3" stroke-linecap="round"/>
        </svg>`,
    };
    return icons[icon] || icons.agent;
  }

  function applyStaticTranslations() {
    document.documentElement.lang = uiLang === "zh" ? "zh-Hant" : "en";
    document.title = t("pageTitle");
    searchInput.placeholder = t("searchPlaceholder");

    document.querySelectorAll("[data-i18n]").forEach((el) => {
      const key = el.getAttribute("data-i18n");
      const val = t(key);
      if (typeof val === "string") {
        el.textContent = val;
      }
    });

    langButtons.forEach((btn) => {
      btn.classList.toggle("active", btn.dataset.uiLang === uiLang);
    });
  }

  function renderBriefing() {
    if (!currentReport) return;
    const text =
      uiLang === "en"
        ? currentReport.briefing_en || currentReport.briefing
        : currentReport.briefing;

    if (!text) {
      briefingContent.innerHTML = `<p class="muted">${escapeHtml(t("noBriefing"))}</p>`;
      return;
    }

    const lines = text.split(/\r?\n/).map((l) => l.trim()).filter(Boolean);
    const html = lines
      .map((line) => {
        if (/^(【.+】|\[.+\])$/.test(line)) {
          return `<h3 class="briefing-heading">${escapeHtml(line)}</h3>`;
        }
        if (/^[•\-*]\s+/.test(line)) {
          return `<div class="briefing-bullet">${formatInlineMarkdown(line.replace(/^[•\-*]\s+/, ""))}</div>`;
        }
        return `<p>${formatInlineMarkdown(line)}</p>`;
      })
      .join("");
    briefingContent.innerHTML = html;
  }

  function renderSlides() {
    if (!currentReport) return;
    const slides = currentReport.slides || [];

    if (currentReport.pptx_file) {
      const prefix = DOCS_BASE ? `${DOCS_BASE}/` : "";
      pptxDownload.href = `${prefix}${currentReport.pptx_file}`;
      pptxDownload.classList.remove("hidden");
    } else {
      pptxDownload.classList.add("hidden");
    }

    if (!slides.length) {
      slideStage.innerHTML = `<div style="padding:2.5rem;text-align:center;" class="muted">${escapeHtml(t("noSlides"))}</div>`;
      slideDots.innerHTML = "";
      slidePrev.disabled = true;
      slideNext.disabled = true;
      return;
    }

    if (currentSlideIdx >= slides.length) currentSlideIdx = 0;
    if (currentSlideIdx < 0) currentSlideIdx = slides.length - 1;

    const s = slides[currentSlideIdx];
    const visual = s.visual || {};
    const accent = visual.accent || "#6366F1";

    const badge = uiLang === "en" ? s.badge_en || s.badge_zh : s.badge_zh;
    const title = uiLang === "en" ? s.title_en || s.title_zh : s.title_zh;
    const bullets = (uiLang === "en" ? s.bullets_en || s.bullets_zh : s.bullets_zh) || [];
    const sourceText = uiLang === "en" ? s.source_en || s.source_zh : s.source_zh;
    const metricVal = uiLang === "en" ? visual.metric_value_en || visual.metric_value : visual.metric_value;
    const metricLabel = uiLang === "en" ? visual.metric_label_en || visual.metric_label_zh : visual.metric_label_zh;
    const subMetrics = (visual.sub_metrics || [])
      .map((m) => {
        const lbl = uiLang === "en" ? m.label_en || m.label_zh : m.label_zh;
        return `<span class="slide-sub-chip">${escapeHtml(lbl)}: <strong>${escapeHtml(m.value)}</strong></span>`;
      })
      .join("");

    const bulletsHtml = bullets
      .map(
        (b) => `
        <div class="slide-bullet">
          <span class="slide-bullet-mark" style="color:${escapeHtml(accent)}">▸</span>
          <span>${escapeHtml(b)}</span>
        </div>`
      )
      .join("");

    const sourceHtml = s.source_url
      ? `<a class="slide-source-link" href="${escapeHtml(s.source_url)}" target="_blank" rel="noopener noreferrer">${escapeHtml(sourceText)}</a>`
      : `<span class="slide-source-link">${escapeHtml(sourceText)}</span>`;

    slideStage.innerHTML = `
      <div class="slide-top-stripe" style="background:${escapeHtml(accent)}"></div>
      <div class="slide-header">
        <div class="slide-header-meta">
          <span style="color:${escapeHtml(accent)}">${escapeHtml(badge)}</span>
          <span class="slide-date-tag">${escapeHtml(currentReport.date || "")}</span>
        </div>
        <h3 class="slide-title">${escapeHtml(title)}</h3>
      </div>
      <div class="slide-body">
        <div class="slide-left">
          ${bulletsHtml}
        </div>
        <div class="slide-right" style="border-color:${escapeHtml(accent)}66">
          <div class="slide-svg-wrap">${buildSlideSvg(visual.icon, accent)}</div>
          <div class="slide-metric-val" style="color:${escapeHtml(accent)}">${escapeHtml(metricVal || "")}</div>
          <div class="slide-metric-label">${escapeHtml(metricLabel || "")}</div>
          ${subMetrics ? `<div class="slide-sub-metrics">${subMetrics}</div>` : ""}
        </div>
      </div>
      <div class="slide-footer">
        ${sourceHtml}
        <span class="slide-page-num" style="color:${escapeHtml(accent)}">${String(currentSlideIdx + 1).padStart(2, "0")} / ${String(slides.length).padStart(2, "0")}</span>
      </div>
    `;

    slideDots.innerHTML = slides
      .map(
        (_, i) =>
          `<button class="slide-dot ${i === currentSlideIdx ? "active" : ""}" type="button" data-slide="${i}">${i + 1}</button>`
      )
      .join("");

    slideDots.querySelectorAll(".slide-dot").forEach((btn) => {
      btn.addEventListener("click", () => {
        currentSlideIdx = Number(btn.dataset.slide);
        renderSlides();
      });
    });

    slidePrev.disabled = currentSlideIdx === 0;
    slideNext.disabled = currentSlideIdx === slides.length - 1;
  }

  function renderRepos() {
    if (!currentReport) return;
    const q = searchQuery.toLowerCase();
    const filtered = (currentReport.repos || []).filter((r) => {
      if (!q) return true;
      const haystack = [
        r.full_name,
        r.language,
        r.description,
        r.ai_intro,
        r.ai_intro_en,
        ...(r.topics || []),
      ]
        .join(" ")
        .toLowerCase();
      return haystack.includes(q);
    });

    repoCountLabel.textContent = t("repoCount")(filtered.length);

    if (!filtered.length) {
      reposGrid.innerHTML = `<div class="empty-state">${escapeHtml(t("noRepos"))}</div>`;
      return;
    }

    const catMap = t("catMap");

    reposGrid.innerHTML = filtered
      .map((r) => {
        const topicsHtml = (r.topics || [])
          .slice(0, 5)
          .map((topic) => `<span class="tag">#${escapeHtml(topic)}</span>`)
          .join("");

        const introText =
          uiLang === "en"
            ? r.ai_intro_en || r.description || t("noRepoDesc")
            : r.ai_intro || r.description || t("noRepoDesc");

        const catLabel = r.category ? catMap[r.category] || r.category : "";

        return `
          <article class="repo-card">
            <div class="repo-top">
              <div class="repo-identity">
                ${
                  r.owner_avatar
                    ? `<img class="repo-avatar" src="${escapeHtml(r.owner_avatar)}" alt="${escapeHtml(r.full_name)}" loading="lazy" />`
                    : ""
                }
                <a class="repo-title" href="${escapeHtml(r.html_url)}" target="_blank" rel="noopener noreferrer">
                  ${escapeHtml(r.full_name)}
                </a>
              </div>
              <span class="star-badge">⭐ ${Number(r.stars || 0).toLocaleString()}</span>
            </div>

            <p class="repo-intro">${escapeHtml(introText)}</p>

            <div class="repo-meta">
              ${catLabel ? `<span class="tag tag-cat">${escapeHtml(catLabel)}</span>` : ""}
              <span class="tag">${escapeHtml(r.language || "Unknown")}</span>
              <span class="tag">🍴 ${Number(r.forks || 0).toLocaleString()}</span>
              ${topicsHtml}
            </div>
          </article>
        `;
      })
      .join("");
  }

  function renderNews() {
    if (!currentReport) return;
    const q = searchQuery.toLowerCase();
    const filtered = (currentReport.news || []).filter((n) => {
      if (activeNewsFilter !== "all" && n.lang !== activeNewsFilter) return false;
      if (!q) return true;
      return `${n.title} ${n.title_zh || ""} ${n.title_en || ""} ${n.source} ${n.summary} ${n.summary_zh || ""} ${n.summary_en || ""}`
        .toLowerCase()
        .includes(q);
    });

    if (!filtered.length) {
      newsList.innerHTML = `<div class="empty-state">${escapeHtml(t("noNews"))}</div>`;
      return;
    }

    newsList.innerHTML = filtered
      .map((n) => {
        const title =
          uiLang === "en"
            ? n.title_en || n.title
            : n.title_zh || n.title;
        const summary =
          uiLang === "en"
            ? n.summary_en || n.summary || ""
            : n.summary_zh || n.summary || "";
        const originTag = n.lang === "en" ? t("intlBadge") : t("zhBadge");

        return `
          <a class="news-card" href="${escapeHtml(n.url)}" target="_blank" rel="noopener noreferrer">
            <div class="news-meta">
              <span class="news-source">${escapeHtml(n.source || "AI News")} · ${escapeHtml(originTag)}</span>
              <span>${escapeHtml(formatTime(n.published_at))}</span>
            </div>
            <h3 class="news-title">${escapeHtml(title)}</h3>
            ${summary ? `<p class="news-summary">${escapeHtml(summary)}</p>` : ""}
          </a>
        `;
      })
      .join("");
  }

  function renderMetaAndAll() {
    applyStaticTranslations();
    if (!currentReport) return;

    statDate.textContent = currentReport.date || "";
    statRepos.textContent = (currentReport.stats?.repo_count ?? currentReport.repos?.length ?? 0).toLocaleString();
    statStars.textContent = (currentReport.stats?.total_stars ?? 0).toLocaleString();
    statNews.textContent = (currentReport.stats?.news_count ?? currentReport.news?.length ?? 0).toLocaleString();
    metaModel.textContent = `${t("modelPrefix")}${currentReport.model || "local"}`;
    footerUpdated.textContent = `${t("updatedPrefix")}${formatTime(currentReport.generated_at) || currentReport.generated_at || "—"}`;

    renderBriefing();
    renderSlides();
    renderRepos();
    renderNews();
  }

  async function loadReport(dateStr) {
    hideBanner();
    currentSlideIdx = 0;
    try {
      const res = await fetch(`${DATA_BASE}/${encodeURIComponent(dateStr)}.json?t=${Date.now()}`);
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      currentReport = await res.json();
      renderMetaAndAll();
    } catch (err) {
      showBanner(`無法載入 ${dateStr} 的日報資料（${err.message}）。`);
    }
  }

  async function init() {
    const savedTheme = localStorage.getItem("ai-daily-theme") || "dark";
    document.documentElement.setAttribute("data-theme", savedTheme);
    themeToggle.textContent = savedTheme === "dark" ? "☀️" : "🌙";

    themeToggle.addEventListener("click", () => {
      const next = document.documentElement.getAttribute("data-theme") === "dark" ? "light" : "dark";
      document.documentElement.setAttribute("data-theme", next);
      localStorage.setItem("ai-daily-theme", next);
      themeToggle.textContent = next === "dark" ? "☀️" : "🌙";
    });

    langButtons.forEach((btn) => {
      btn.addEventListener("click", () => {
        uiLang = btn.dataset.uiLang || "zh";
        localStorage.setItem("ai-daily-ui-lang", uiLang);
        renderMetaAndAll();
      });
    });

    slidePrev.addEventListener("click", () => {
      if (currentSlideIdx > 0) {
        currentSlideIdx -= 1;
        renderSlides();
      }
    });

    slideNext.addEventListener("click", () => {
      const total = (currentReport?.slides || []).length;
      if (currentSlideIdx < total - 1) {
        currentSlideIdx += 1;
        renderSlides();
      }
    });

    slideFullscreen.addEventListener("click", () => {
      if (!document.fullscreenElement) {
        slideStageWrap.requestFullscreen?.();
      } else {
        document.exitFullscreen?.();
      }
    });

    document.addEventListener("keydown", (e) => {
      if (["INPUT", "TEXTAREA", "SELECT"].includes(document.activeElement?.tagName)) return;
      const total = (currentReport?.slides || []).length;
      if (!total) return;
      if (e.key === "ArrowLeft" && currentSlideIdx > 0) {
        currentSlideIdx -= 1;
        renderSlides();
      } else if (e.key === "ArrowRight" && currentSlideIdx < total - 1) {
        currentSlideIdx += 1;
        renderSlides();
      }
    });

    searchInput.addEventListener("input", (e) => {
      searchQuery = e.target.value.trim();
      renderRepos();
      renderNews();
    });

    tabButtons.forEach((btn) => {
      btn.addEventListener("click", () => {
        tabButtons.forEach((b) => b.classList.remove("active"));
        btn.classList.add("active");
        activeNewsFilter = btn.dataset.lang || "all";
        renderNews();
      });
    });

    dateSelect.addEventListener("change", () => {
      if (dateSelect.value) loadReport(dateSelect.value);
    });

    applyStaticTranslations();

    try {
      const idxRes = await fetch(`${DATA_BASE}/index.json?t=${Date.now()}`);
      if (!idxRes.ok) throw new Error(`HTTP ${idxRes.status}`);
      const idx = await idxRes.json();
      const dates = idx.dates || [];

      if (!dates.length) {
        showBanner("目前尚無任何日報資料，請先執行 python run_daily.py 產生第一份日報。");
        return;
      }

      dateSelect.innerHTML = dates
        .map((d) => `<option value="${escapeHtml(d)}">${escapeHtml(d)}</option>`)
        .join("");

      const latest = idx.latest || dates[0];
      dateSelect.value = latest;
      await loadReport(latest);
    } catch (err) {
      showBanner(`無法讀取日報索引 data/index.json（${err.message}）。`);
    }
  }

  init();
})();
