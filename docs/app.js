(() => {
  const dateSelect = document.getElementById("date-select");
  const searchInput = document.getElementById("search-input");
  const themeToggle = document.getElementById("theme-toggle");
  const statusBanner = document.getElementById("status-banner");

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

  let currentReport = null;
  let activeLang = "all";
  let searchQuery = "";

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
    return d.toLocaleString("zh-TW", {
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

  function renderBriefing(text) {
    if (!text) {
      briefingContent.innerHTML = '<p class="muted">尚無整合簡報內容。</p>';
      return;
    }
    const lines = text.split(/\r?\n/).map((l) => l.trim()).filter(Boolean);
    const html = lines
      .map((line) => {
        if (/^【.+】$/.test(line)) {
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
        ...(r.topics || []),
      ]
        .join(" ")
        .toLowerCase();
      return haystack.includes(q);
    });

    repoCountLabel.textContent = `${filtered.length} 個專案`;

    if (!filtered.length) {
      reposGrid.innerHTML = '<div class="empty-state">沒有符合篩選條件的 GitHub 專案。</div>';
      return;
    }

    reposGrid.innerHTML = filtered
      .map((r) => {
        const topicsHtml = (r.topics || [])
          .slice(0, 5)
          .map((t) => `<span class="tag">#${escapeHtml(t)}</span>`)
          .join("");

        const showOrigDesc =
          r.description && r.description.trim() && r.description.trim() !== (r.ai_intro || "").trim();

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

            <p class="repo-intro">${escapeHtml(r.ai_intro || r.description || "暫無簡介")}</p>
            ${showOrigDesc ? `<p class="repo-desc-orig">${escapeHtml(r.description)}</p>` : ""}

            <div class="repo-meta">
              ${r.category ? `<span class="tag tag-cat">${escapeHtml(r.category)}</span>` : ""}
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
      if (activeLang !== "all" && n.lang !== activeLang) return false;
      if (!q) return true;
      return `${n.title} ${n.source} ${n.summary}`.toLowerCase().includes(q);
    });

    if (!filtered.length) {
      newsList.innerHTML = '<div class="empty-state">沒有符合篩選條件的新聞。</div>';
      return;
    }

    newsList.innerHTML = filtered
      .map(
        (n) => `
        <a class="news-card" href="${escapeHtml(n.url)}" target="_blank" rel="noopener noreferrer">
          <div class="news-meta">
            <span class="news-source">${escapeHtml(n.source || "AI News")}</span>
            <span>${escapeHtml(formatTime(n.published_at))}</span>
          </div>
          <h3 class="news-title">${escapeHtml(n.title)}</h3>
          ${n.summary ? `<p class="news-summary">${escapeHtml(n.summary)}</p>` : ""}
        </a>
      `
      )
      .join("");
  }

  async function loadReport(dateStr) {
    hideBanner();
    try {
      const res = await fetch(`data/${encodeURIComponent(dateStr)}.json?t=${Date.now()}`);
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      currentReport = await res.json();

      statDate.textContent = currentReport.date || dateStr;
      statRepos.textContent = (currentReport.stats?.repo_count ?? currentReport.repos?.length ?? 0).toLocaleString();
      statStars.textContent = (currentReport.stats?.total_stars ?? 0).toLocaleString();
      statNews.textContent = (currentReport.stats?.news_count ?? currentReport.news?.length ?? 0).toLocaleString();
      metaModel.textContent = `Ollama: ${currentReport.model || "local"}`;
      footerUpdated.textContent = `資料更新時間：${formatTime(currentReport.generated_at) || currentReport.generated_at || "—"}`;

      renderBriefing(currentReport.briefing);
      renderRepos();
      renderNews();
    } catch (err) {
      showBanner(`無法載入 ${dateStr} 的日報資料（${err.message}）。若為本機直接開啟 HTML，請透過本機伺服器或 GitHub Pages 瀏覽。`);
    }
  }

  async function init() {
    // 主題初始化
    const savedTheme = localStorage.getItem("ai-daily-theme") || "dark";
    document.documentElement.setAttribute("data-theme", savedTheme);
    themeToggle.textContent = savedTheme === "dark" ? "☀️" : "🌙";

    themeToggle.addEventListener("click", () => {
      const next = document.documentElement.getAttribute("data-theme") === "dark" ? "light" : "dark";
      document.documentElement.setAttribute("data-theme", next);
      localStorage.setItem("ai-daily-theme", next);
      themeToggle.textContent = next === "dark" ? "☀️" : "🌙";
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
        activeLang = btn.dataset.lang || "all";
        renderNews();
      });
    });

    dateSelect.addEventListener("change", () => {
      if (dateSelect.value) loadReport(dateSelect.value);
    });

    try {
      const idxRes = await fetch(`data/index.json?t=${Date.now()}`);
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
      showBanner(`無法讀取日報索引 data/index.json（${err.message}）。請確認已執行過 run_daily.py 並透過 HTTP 伺服器或 GitHub Pages 開啟。`);
    }
  }

  init();
})();
