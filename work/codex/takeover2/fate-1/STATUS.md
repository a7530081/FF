# fate-1 危命任務

選用純資料替代版，預設關閉。保留三份 JSON，排除含機器預設路徑的檢查器。來源檔名只供追溯，驗證不讀 state 或外部資料表。

10 區共 207 個不同 Fate ID，按區域與 instanceId 分為 193 處。170 筆有 BNpc 列。具名且有點位者中 139 筆有單一歸屬圖層或另有當場觀察支持，14 筆只在未解的共用圖層，後者另列 unresolvedSharedOnly。全部角色用途 OPEN，點位仍屬候選，可玩 0。

整合時 fate-1、fate-2 供位置，與 c5-sys-fates 的 FateSession 按 Fate ID 對接，三者均關閉。本輪未合併其他線或回讀原生表。目標、時限、獎勵與封包仍待確認。

## 離線複驗

依 a071209f 的 WAVE4-SUMMARY、該線 REVIEW 和原補丁核對。此包與原補丁二選一。於本目錄執行 `py -3 -I -B verify.py`，唯讀重算後比對產物，再從儲存庫根目錄用 `git apply --check work/codex/takeover2/fate-1/replacement.patch`。未套用、未啟動任何服務。

replacement.patch 的 SHA-256（LF）為 `0d5829f79b6d2ebf1eae250399fe64a77bde5cd224a856a9ae0d5fbda42f50ae`。
