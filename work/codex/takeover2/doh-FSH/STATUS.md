# doh-FSH 第二波替代修補

**路徑已修，登記暫緩。** `doh-FSH.patch` 整份取代 `work/e27/lanes/doh-FSH/doh-FSH.patch`，兩份擇一。僅供獨立副本，未套用或修改共用清單。依原線 REVIEW.md、STATUS.md 和 WAVE2-SUMMARY.md 第 0 節，等擁有者決定生產採集職業模型。

`fsh_data.py` 只在讀表時要求 `E27_EXD` 與 `E27_SCHEMA` 分別指向 EXD、schema 目錄。缺值或空白即報錯。`test_check_doh_fsh.py` 的原表測試只在兩個目錄都存在時啟用，跳過不計為通過。

## 靜態核對

在本目錄執行 `py -3 -B -X utf8 verify.py`。預設只檢查，指定 `--emit` 才會重製本目錄的補丁及 SHA256SUMS。

- 原補丁統一 LF 後核對固定摘要，再依指定變更重建 Git 檔案摘要與行數。輸出補丁逐位元組相符，JSON 含登記資料除換行外維持原樣。
- 限原線的 11 個新增檔案，Python 語法、JSON、絕對路徑掃描、13 個任務名稱對照 `data/story/quests/quests/` 與 `git apply --check --no-index --whitespace=error-all` 均通過。未執行原程式、建置或實機測試。
- 補上 `if __name__ == "__main__"` 匯入防護。`gen_register.py` 匯入時不再讀表或覆寫同目錄的 `register.json`。靜態 AST 核對只允許模組說明和這一個防護區塊出現在頂層，區塊內的語法樹逐項與原腳本一致。直接執行時仍保留原有功能。
- 替代補丁 SHA-256 為 `fb6e350e4ddc2ebaad7b563135e7fa66865db6fc5bbde6e79468001b1d4bbf27`。

## OPEN

66670、66643 僅留在原線候選清單。66644 至 66654 仍受阻。場景表由人工推定，未重跑原測試。登記前須由整合者以 `scene_mapper` 重建核對。原工作樹的舊腳本刪除狀態及 `stage/` 均未處理。
