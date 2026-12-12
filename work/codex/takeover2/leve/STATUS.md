# leve 戰鬥理符

選用純資料替代版，預設關閉。保留三份 JSON，排除使用機器預設路徑的建置及檢查腳本。基準含 work/lane-leves/schemas 下 43 份 yml 與 tools/story/_msq_schema.py。work/lane-leves/leves.json 此機可見但未納入基準，乾淨副本無法保證原檢查器可跑。新靜態核對不依賴這三項。

191 件理符、20 位發布人、625 欄中 576 個怪物欄位對應 239 個名稱 ID。逐欄檢查同批 ID 與名稱的一致性，另複製首欄只改名稱，已確認驗證拒絕。此反例不等於回讀原生表，也未重跑原線的 7,913 項核對。

121 件至少一欄缺少生成證據，153 件需要規則機制，兩者可重疊。其餘生成點也只是候選。開放清單與能力均空，發行、實際生成和結算待確認。

## 離線複驗

依 a071209f 的 WAVE4-SUMMARY、該線 REVIEW 和原補丁核對。此包與原補丁二選一。於本目錄執行 `py -3 -I -B verify.py`，唯讀重算後比對產物，再從儲存庫根目錄用 `git apply --check work/codex/takeover2/leve/replacement.patch`。未套用、未啟動任何服務。

replacement.patch 的 SHA-256（LF）為 `5ae1b2bdcbe80a387d05fca2b36cf4bdcc898d575bc5963a2c20902bd3e697a1`。
