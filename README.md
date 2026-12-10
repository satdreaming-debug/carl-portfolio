# Carl 港股投資組合智能分析系統（在線自動更新版）

專為 **Carl 真實港股投資組合**（13 隻港股、16 筆分批紀錄）打造的全自動在線追蹤、每日個股新聞聚合與深度分析評估系統。

## 核心特色

- **零依賴即開即用**：前端採用純淨 ES6 + 自繪互動 SVG 圖表；後端與每日更新引擎僅用 Python 3 標準函式庫，無需安裝任何第三方套件。
- **完整保留分批持倉**：完整紀錄中國銀行（3 批）與工商銀行（2 批）等多批次買入明細，支援在網頁即時新增、編輯、刪除批次與匯出 `portfolio.json`。
- **每日自動在線更新**：
  1. 自動從 Yahoo Finance 抓取 13 隻港股最新報價、升跌幅及近 15 日走勢；
  2. 自動從 Google News（香港繁體中文）聚合每隻持股當日相關新聞並判斷利好／中性／利淡；
  3. 內置 **Gemini AI 深度分析引擎**（填入免費 `GEMINI_API_KEY` 即可每日為每隻股票撰寫基本面、估值、新聞解讀及**針對你入市成本的專屬策略**）；未填 Key 時自動降級為多因子量化評估模型，永不中斷；
  4. 自動保存歷史每日快照（`public/data/history/YYYY-MM-DD.json`），網頁右上角可隨時切換查閱過往日報。

## 本機立即使用（macOS）

方法一：雙擊專案資料夾內的 **`啟動系統.command`**，瀏覽器將自動打開儀表板。

方法二：在終端執行：
```bash
cd /Users/carlchu/.gemini/antigravity/scratch/carl-portfolio-hub
python3 server.py --port 8787 --open
```

如欲在本機即時啟用 Gemini AI 分析，可先設定環境變數（或直接在網頁「雲端自動更新與設定」分頁填入）：
```bash
export GEMINI_API_KEY="你的_Google_AI_Studio_API_Key"
python3 scripts/update_daily.py
```

## 免費雲端部署與每日 17:00 HKT 自動更新

### 方案 A：GitHub Pages + GitHub Actions（全免費自動每日排程）
1. 在 GitHub 建立新倉庫，上傳整個 `carl-portfolio-hub` 資料夾。
2. 前往倉庫 **Settings → Secrets and variables → Actions → New repository secret**：
   - `GEMINI_API_KEY`：填入你的免費 Gemini API Key（可選；未填則自動使用量化模型）
   - 如想每日收市後收到 Telegram 摘要通知，可另加 `TELEGRAM_BOT_TOKEN` 與 `TELEGRAM_CHAT_ID`。
3. 前往倉庫 **Settings → Pages**，將 **Source** 改為 **GitHub Actions**。
4. 系統會於每個港股交易日 **17:00 HKT** 自動更新數據並發佈最新網頁，你亦可隨時在 **Actions** 分頁手動執行 `Run workflow`。

### 方案 B：Vercel 一鍵部署（支援雲端即時點擊刷新）
將同一個 GitHub 倉庫匯入 [Vercel](https://vercel.com)，於 Environment Variables 加入 `GEMINI_API_KEY`（選填）即可部署，並自動啟用 `/api/refresh` 即時更新 API。
