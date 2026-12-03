# 散裝貨流觀察 · GitHub Pages 新聞更新

這份更新以 `zeng16180-sudo/bulk-flow` 的 `main` 版面為基礎，加入本機預覽的「相關新聞」頁、分類與原文連結。新聞採用 2026/11/27 整理的資料。

1. 解壓縮。
2. 依原路徑將 `site/` 內的五個檔案上傳至現有儲存庫的 `site/`，覆蓋同名檔。
3. 到 **Actions → Bulk Flow Daily Update** 執行現有工作流程，勾選發布選項。等部署完成後開啟網站的「相關新聞」。

更新範圍只有新聞頁及導覽。原有市場數據由儲存庫現存的工作流程處理。新聞為這次整理的快照，後續更新可換入新版 `site/news-data.js`。

會員版另由 Python 服務執行。GitHub Pages 的公開網站不會要求 Google 登入。[GitHub Pages 說明](https://docs.github.com/en/pages/getting-started-with-github-pages/creating-a-github-pages-site)
