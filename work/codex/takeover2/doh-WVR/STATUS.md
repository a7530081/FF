# doh-WVR 第二波替代修補

**路徑已修，登記暫緩。** `doh-WVR.patch` 整份取代 `work/e27/lanes/doh-WVR/doh-WVR.patch`，兩份擇一。僅供獨立副本，未套用或修改共用清單。依原線 REVIEW.md、STATUS.md 和 WAVE2-SUMMARY.md 第 0 節，等擁有者決定生產採集職業模型。

`tools/e27-doh-WVR/build_defs.py` 要求 `--tc` 指向台服資料根目錄，沿用素材與 schema 的相對子路徑。

## 靜態核對

在本目錄執行 `py -3 -B -X utf8 verify.py`。預設只檢查，指定 `--emit` 才會重製本目錄的補丁及 SHA256SUMS。

- 原補丁統一 LF 後核對固定摘要，再依指定變更重建 Git 檔案摘要與行數。輸出補丁逐位元組相符，JSON 含登記資料除換行外維持原樣。
- 限原線的 20 個新增檔案，Python 語法、JSON、絕對路徑掃描、13 個任務名稱對照 `data/story/quests/quests/` 與 `git apply --check --no-index --whitespace=error-all` 均通過。未執行原程式、建置或實機測試。
- 替代補丁 SHA-256 為 `a2213ec1af75b0a3abf890309b9d52d25965dd9060c58e458f089fda0a86165b`。

## OPEN

65725、66070 僅留在原線的候選清單。其餘 11 件缺實物交付。公會選項、裁縫師職業解鎖與 HQ 製作仍未驗。未重跑原線的 21 項測試或比較重新產生的檔案。
