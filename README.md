# 奶蛙單字日報 × 奶蛙大戰（GitHub Pages 模板）

結合 **每日托福／雅思單字日報（含字根拆解與新聞例句）** 與 **奶蛙大戰即時對決遊戲** 的全自動靜態網站模板。每天透過 GitHub Actions 抓取國際新聞 RSS 並呼叫 Gemini API 生成新單字，自動 commit 回 repo 觸發 GitHub Pages 更新。

## 目錄結構

```text
.
├── index.html                        # 雙分頁前端（今日單字日報 + 奶蛙大戰）
├── data/
│   ├── latest.json                   # 最新一期單字日報（前端預設載入）
│   ├── archive.json                  # 歷史日報索引
│   └── daily/
│       └── 2026-12-24.json           # 依日期封存的日報 JSON
├── scripts/
│   └── generate_daily.py             # 抓 RSS + 呼叫 Gemini API 產出 JSON
└── .github/
    └── workflows/
        └── daily-vocab.yml           # 每天 07:00（台灣時間）自動執行排程
```

## 快速啟用步驟

1. **建立 GitHub Repository**：建立一個公開 repo（例如 `naiwa-vocab-daily`），把本專案所有檔案（包含隱藏的 `.github/` 資料夾）上傳並推到 `main` 分支。
2. **開啟 GitHub Pages**：前往 repo 的 `Settings → Pages`，在 **Source** 選擇 `Deploy from a branch`，Branch 選 `main` / `/ (root)`，按 **Save**。約 1 分鐘後就能透過 `https://<你的帳號>.github.io/<repo名稱>/` 開啟網站。
3. **設定 Gemini API Key**：前往 `Settings → Secrets and variables → Actions → New repository secret`，新增名稱為 `GEMINI_API_KEY` 的 Secret（可於 Google AI Studio 免費申請）。
4. **手動測試一次**：前往 `Actions → Daily Vocab Digest → Run workflow`，確認有成功產生當天 JSON 並自動 commit。

## 自訂選項

- 調整每日單字數量：修改 `.github/workflows/daily-vocab.yml` 中的 `WORDS_PER_DAY`（預設 `6`）。
- 調整新聞來源：編輯 `scripts/generate_daily.py` 中的 `RSS_FEEDS`。
- 離線／本機預覽：`index.html` 內建一份備援題庫，即使直接雙擊開啟檔案也能玩；正式部署到 GitHub Pages 後會自動讀取 `data/latest.json` 與歷史日報。
