# doh-ALC 第二波替代修補

**路徑已修，登記暫緩。** `doh-ALC.patch` 整份取代 `work/e27/lanes/doh-ALC/doh-ALC.patch`，兩份擇一。僅供獨立副本，未套用或修改共用清單。依原線 REVIEW.md、STATUS.md 和 WAVE2-SUMMARY.md 第 0 節，等擁有者決定生產採集職業模型。

`tools/e27/doh_alc/alc_lib.py` 只在讀表時要求 `E27_EXD` 與 `E27_SCHEMA` 分別指向 EXD、schema 目錄。缺值或空白即報錯。

## 靜態核對

在本目錄執行 `py -3 -B -X utf8 verify.py`。預設只檢查，指定 `--emit` 才會重製本目錄的補丁及 SHA256SUMS。

- 原補丁統一 LF 後核對固定摘要，再依指定變更重建 Git 檔案摘要與行數。輸出補丁逐位元組相符，JSON 含登記資料除換行外維持原樣。
- 限原線的 14 個新增檔案，Python 語法、JSON、絕對路徑掃描、13 個任務名稱對照 `data/story/quests/quests/` 與 `git apply --check --no-index --whitespace=error-all` 均通過。未執行原程式、建置或實機測試。
- 替代補丁 SHA-256 為 `d43143455072948662b3b93e0cada5f1a4901d9f34c4fb4910d5558e7ba6b9fc`。

## OPEN

登記陣列為空，8 條定義保持關閉。職業模型、實物交付、HQ 與部分多物品數量待核對。原線記載 `check_doh_alc.py` 100 項、0 失敗，這次未重跑。須在獨立副本由整合者核對原表後再判定。
