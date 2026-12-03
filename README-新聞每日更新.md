# 散裝貨流觀察 · 新聞每日自動更新

此更新包適用於已經有「相關新聞」頁的 `zeng16180-sudo/bulk-flow`。原有自動化會一起處理市場資料和新聞。請將隨附檔案合併至儲存庫的 `main` 分支。

1. 解壓縮 ZIP。
2. 依壓縮檔內的相同路徑上傳 `.github/`、`scripts/` 和 `site/` 內的檔案，覆蓋同名檔。若 GitHub 網頁上傳漏掉隱藏的 `.github`，請到儲存庫直接編輯 `.github/workflows/bulk-flow-daily.yml`，用壓縮檔的同名檔案更新。
3. 到 **Actions → Bulk Flow Daily Update → Run workflow**。第一次維持發布欄位未勾選，執行後到 **Summary → 新聞來源查核** 確認各來源結果。
4. 再執行一次並勾選發布。等待 **deploy** 完成，查看網站的「相關新聞」。例行排程沿用台灣時間每天 **08:17**。

## 資料來源

| 來源 | 擷取內容 |
| --- | --- |
| [Splash 247](https://splash247.com/category/sector/dry-cargo/feed/) | 散裝航運新聞 |
| [Hellenic Shipping News](https://www.hellenicshippingnews.com/feed/) | 航運新聞 |
| [世界鋼鐵協會](https://worldsteel.org/feed/) | 粗鋼產量、鋼鐵需求及統計報告 |
| [USDA AMS](https://www.ams.usda.gov/services/transportation-analysis/gtr) | 美國農業部穀物運輸週報 |

流程依標題主題篩選近 30 天的新聞，保留發布日、媒體、原文連結和來源簡介。部分來源提供英文標題及文字，會沿用原文。原本的人工摘要繼續顯示。若來源暫時抓不到，會在 Summary 列出結果。全數失敗時保留上次新聞快取及查核日期。

本機試跑可執行 `python scripts/update_news.py --check-only`，需要原網站的 `requirements.txt` 套件。新聞擷取無須 API 金鑰。
