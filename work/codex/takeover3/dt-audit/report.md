# 黃金遺產 177–183 離線驗證

**零新增登記。** 三段主線合計 125 個不同任務，33 份草案全部關閉。職業 47 份與其餘 324 份支線定義分開存放。未啟動遊戲、服務、旗標或讀取角色存檔，未改 playable 或共用清單。

## 逐步結果

|步|驗證結果|OPEN|
|---|---|---|
|177|主線 42 站，10 草案。TC 表、劇情資料與 52 項檢查通過|11 張相關圖均無預設 NPC 覆蓋，42 站未登記|
|178|主線 42 站，11 草案。隔離重建與 8 項負測通過|14 張相關圖均無預設 NPC 覆蓋，42 站未登記|
|179|主線 41 站，12 草案。隔離重建與 8 項負測通過|28 張相關圖均無預設 NPC 覆蓋，41 站未登記|
|180|47 職業與職能任務，21 職業共 180 個能力列。17 項測試通過|7 個僅需已宣告能力的候選也缺正式定義，47 個全部暫緩|
|181|11 份副本資料重新讀表，18 項變異攔下，12 項單元測試通過|3 項 heldOrOpen、5 項 soloBattlesOpen，未加入 DutyCatalog，最終死亡綁定仍關閉|
|182|6 區風脈讀表、132 個重播案例與 3 個資料變異通過，flight-e17 與 native 線索核對通過|未驗實機互動、持久化和飛行|
|183|371 筆非主線清單含 47 筆由 180 負責，324 份支線定義，隔離重建與 16 項檢查通過|未登記，未實測場景分派、關卡與 NPC|

## 依據與重跑

- `tools/story/e27_defaults.py` 的 snapshot 交叉核對 ClientQuests.cs 與 event_flow.py。兩端共同宣告 7 項能力，NpcTable.runtime_path 在 OF_E27_EXPANSION_NPCS 與 OF_BLK_TERRITORIES_ARR 預設關閉時可讀 37 張圖。npcData 與 unservedTerritories 按此判定。即使有實體檔案仍可能無法讀取。authorityServed 另取自 served-index。
- 主線及支線以 TC Quest、ScenarioTree 等與本地投影重新核對。quest-battle 已列為共用能力，仍須各任務的入口及完成證據。副本的 local-lgb 是本機唯讀 LGB 轉出來源的相對名稱，錨點推論仍保留原可信度。
- 用現有 Python 環境與 `-I -B -X utf8`，TEMP、TMP、TMPDIR 指到新隔離目錄。177 與 180 分別在 tools/original-client/quests/e27_x_dt_1 和 e27_dt_jobs 執行 check.py 與 test_check.py，傳入儲存庫根目錄。177 負測只快取相同來源樹的引用盤點，每份變異資料仍獨立驗證，優化前後皆 52 項通過。
- 178、179 在 data/original-client/quests/e27-x-dt-2 和 e27-x-dt-3 執行 check_xdt2.py --selftest、check_xdt3.py --selftest。183 在 data/original-client/quests/e27-dt-optional 執行 check_e27_dt_optional.py 及 test_e27_dt_optional.py，傳入儲存庫根目錄。
- 181 在 data/original-client/duties/e27-dt 執行 check_e27_dt.py --selftest 和 test_e27_dt.py。182 執行 data/original-client/e27-dt-currents/check_dt_currents.py，確認 sheets True。
- 178、179、183 的產生器傳入儲存庫根目錄與各自新建的輸出目錄，已驗證拒絕覆寫。重建核對排除隨提交改變的 head 欄位。177 與 180 使用隔離副本適配原 lane 產生器，原始產生器仍保留歷史假設。未執行 blk-npcs-dt。
