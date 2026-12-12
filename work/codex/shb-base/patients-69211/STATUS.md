# 69211、69214、69215　患者、話題與選單

基準 00a9ebf8。AttachPatientVisit、VisitPatientVisit 預設關閉。依 verified.json 的順序在獨立副本重播。執行 `py -3 -B -X utf8 work/codex/shb-base/patients-69211/verify.py`，再執行同目錄的 rollup.py。

MEASURED　11,280 項檢查含 8,544 次預期拒絕，144 次領獎含 0 次 HQ，0 次檔案操作重試。

- 69211 的來源區為 813，第 1 段到 844，第 3 段轉到 815。IsEventItemUsable 第 12、28、44 項核到三位患者，物品 2002904，旗標 1–3。測六種順序與四份選配獎勵。
- 69214 的 data/story/msq/quests/69214.json 第 891、896、901 行對回莫雯 2002917、科爾內恩 2002918、哈森貝特 2002919。第 1 段 CH、CL、DH 到交付時改 BH、BL、CH。getNpcTradeItemInfo 第 18、35、52 項各要求一件。驗缺件、錯配和重收。
- 69215 場景 9 第 582 項為單一選單，第 587 項判斷選項 1。場景 14 含 2191、16 結算。與 69214 連播，六種訪談順序、兩個選項和五種獎勵交叉測試。

INFERRED / OPEN　哈森貝特 1027602 無 Level 位置列，0 僅代表未知。要求主機確認位置，不把指引 8132571 當生成位置。69215 第 3 段缺直接 IsAcceptEvent，需確認派送。物品消耗、實際換區和過場順序待實機。
