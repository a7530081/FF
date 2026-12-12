# doh-BTN 第二波替代修補

**路徑已修，登記暫緩。** `doh-BTN.patch` 整份取代 `work/e27/lanes/doh-BTN/doh-BTN.patch`，兩份擇一。僅供獨立副本，未套用或修改共用清單。依原線 REVIEW.md、STATUS.md 和 WAVE2-SUMMARY.md 第 0 節，等擁有者決定生產採集職業模型。

`tools/e27-doh-BTN/_sheets.py` 只在讀表時要求 `E27_EXD` 與 `E27_SCHEMA` 分別指向 EXD、schema 目錄。缺值或空白即報錯。

## 靜態核對

在本目錄執行 `py -3 -B -X utf8 verify.py`。預設只檢查，指定 `--emit` 才會重製本目錄的補丁及 SHA256SUMS。

- 原補丁統一 LF 後核對固定摘要，再依指定變更重建 Git 檔案摘要與行數。輸出補丁逐位元組相符，JSON 含登記資料除換行外維持原樣。
- 限原線的 18 個新增檔案，Python 語法、JSON、絕對路徑掃描、13 個任務名稱對照 `data/story/quests/quests/` 與 `git apply --check --no-index --whitespace=error-all` 均通過。未執行原程式、建置或實機測試。
- 替代補丁 SHA-256 為 `8f7d6bfd78a24c6814119030099e1ef115df91693445dc912e60b098c06ed50e`。

## OPEN

`defaultOff` 為真，13 筆 `registerNow` 均為假。交付數量來自任務文字，尚缺原表數量欄、原生場景對應及職業解鎖驗證。未重跑原線檢查器或其建置子程序。
