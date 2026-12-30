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
  const reposGrid = document.getElementById("repos-grid");
  const repoCountLabel = document.getElementById("repo-count-label");
  const newsList = document.getElementById("news-list");
  const footerUpdated = document.getElementById("footer-updated");
  const tabButtons = document.querySelectorAll(".tab-btn");

  const DATA_BASE = window.AI_DAILY_DATA_BASE || "data";
  let currentReport = null;
  let activeNewsFilter = "all";
  let searchQuery = "";
  let uiLang = localStorage.getItem("ai-daily-ui-lang") || "zh";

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
    renderRepos();
    renderNews();
  }

  async function loadReport(dateStr) {
    hideBanner();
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
