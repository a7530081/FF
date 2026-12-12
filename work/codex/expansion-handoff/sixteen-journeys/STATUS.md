# 六十二件副本任務整合

**離線重播通過，預設關閉。** 同一副本依序套 43 份修補、重跑 23 組，28,884 項檢查通過。16 件含前後段、35 件只驗末段、11 件 OPEN。

## 基準與覆蓋

- 以 b905eec 為基準。[前十八組](../ten-journeys/STATUS.md) 的修補順序、換行正規化後的 SHA-256 與輸出摘要逐一相同。5,239 筆定義的同一份目錄只有已知八個計數器修正。合併前後每組結果相同。
- 新增 [兩件直接入場](../direct-start/STATUS.md)、[翻越靈峰](../../hw-base/67153-service/STATUS.md)、[魔大陸的鑰匙](../../hw-base/67183-service/STATUS.md)、[沉睡在禁書庫的論文](../../hw-base/67196-service/STATUS.md) 與 [廢王的黃金](../../sb-base/68500-service/STATUS.md)。以不同合成檔案隔開各路，只有翻越靈峰共用本次 67152 的結果。
- [覆蓋表與修補次序](verified.json) 的 full 只表示在合成宿主提供所需證據後，已驗過接取至下一站。每個任務只計一次，73 場副本未改數。缺少受理、場景、位置、動作或勝利實測的仍須個別觀察。支援手動核對，不串接主程式。
- 下一項為 67205。

依 [verified.json](verified.json) 內的順序套入全新副本。從儲存庫根目錄執行 `py -3 -B -X utf8 work/codex/expansion-handoff/sixteen-journeys/verify.py`。測試僅用合成角色與宿主資料。未註冊、未啟動原版客戶端，實機 OPEN。
