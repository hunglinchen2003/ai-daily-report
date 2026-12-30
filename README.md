# AI 新聞與 GitHub 每日快報系統

每日清晨 **02:00** 自動執行的 AI 情報與開源日報系統：

1. **GitHub 新星收集**：抓取近期建立且星星數最高的開源專案（涵蓋 AI / LLM / Agent 與全站熱門），並讀取 README 摘要。
2. **免費 AI 新聞聚合**：整合 Google News 繁中／英文、TechCrunch AI、The Verge AI、MIT Technology Review 與 Hacker News 熱門 AI 話題（完全免付費 API 金鑰）。
3. **本機 Ollama 深度統整**：預設呼叫本機 `qwen3:30b` 撰寫各 GitHub 專案的繁體中文介紹，以及適合手機閱讀的每日整合簡短報告。
4. **互動式 WebUI + GitHub Pages**：自動更新 `docs/data/` 並推播到 GitHub，支援歷史日報切換、深淺色主題、關鍵字搜尋與語言篩選。
5. **Telegram 即時推播**：自動將整合簡報、GitHub 傳送門與 WebUI 連結發送到您的 Telegram。

---

## 快速開始（首次設定）

### 1. 設定 `.env`
複製 `.env.example` 為 `.env`，並填入您的 Telegram 與 GitHub Pages 資訊：

```powershell
Copy-Item .env.example .env
```

必填欄位說明：
- `TELEGRAM_BOT_TOKEN`：向 Telegram `@BotFather` 建立 Bot 取得。
- `TELEGRAM_CHAT_ID`：向 `@userinfobot` 查詢您的個人 Chat ID（或群組 ID）。
- `GITHUB_PAGES_URL`：例如 `https://<你的帳號>.github.io/<你的倉庫名稱>/`（選填，填寫後會附在 Telegram 訊息底部）。
- `OLLAMA_MODEL`：預設為 `qwen3:30b`（可隨時改為 `qwen3:8b` 或 `gemma3:27b`）。

### 2. 綁定您的 GitHub 倉庫並開啟 GitHub Pages
在 GitHub 建立一個新倉庫（例如 `ai-daily-report`），然後在專案目錄執行：

```powershell
git init
git branch -M main
git add .
git commit -m "feat: init AI news and GitHub daily report system"
git remote add origin https://github.com/<你的帳號>/<你的倉庫名稱>.git
git push -u origin main
```

接著前往 GitHub 倉庫的 **Settings → Pages**：
- **Source**：`Deploy from a branch`
- **Branch**：選擇 `main` 與資料夾 **`/docs`**，點選 **Save**。
- 約 1～2 分鐘後即可透過 GitHub Pages 瀏覽您的 AI 日報 WebUI。

### 3. 設定每天清晨 02:00 自動執行（Windows 工作排程器）
在 PowerShell 執行：

```powershell
.\scripts\setup_schedule.ps1
```

- 立即手動觸發排程測試：`Start-ScheduledTask -TaskName "AI-Daily-Report-0200"`
- 移除排程：`.\scripts\setup_schedule.ps1 -Remove`

> 注意：因系統使用本機 Ollama 模型，電腦需在清晨 02:00 保持開機（或睡眠喚醒）且 Ollama 服務可正常啟動。若當時電腦關機，排程器已設定 `-StartWhenAvailable`，開機後會自動補跑。

---

## 手動執行與本機預覽

```powershell
# 完整執行一次（收集 + Ollama 摘要 + 推播 GitHub + 發送 Telegram）
.\scripts\run_daily.bat

# 測試模式（不推播 GitHub、不發送 Telegram，但會跑 Ollama 並更新本機 WebUI）
.\.venv\Scripts\python.exe run_daily.py --dry-run

# 本機預覽 WebUI（開啟 http://localhost:8000）
.\.venv\Scripts\python.exe -m http.server 8000 --directory docs
```
