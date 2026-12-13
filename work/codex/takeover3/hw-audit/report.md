# 蒼天離線核對（144–147、149–151）

主線 138 站連續無重複，維持 4 個未啟用候選，134 站 OPEN。未改 playable、共用登記檔、伺服器或前端。148 職業由另一工作線核對。

## 旗標和資料的界線

- `work/original-client-run/event_flow.py` 的 SUPPORTED_CAPABILITIES 與 `src/Reimagined.Runs/ClientQuests.cs` 的 FrontServedCapabilities 均為七項。quest-battle、quest-var-sync、event-abort-cleanup 是這次補認的三項。每個任務戰鬥仍需個別證明入口與通關回寫。hand-over 仍需 OF_QUEST_ALLOW_HANDOVER。
- 各表的 servedTerritories、npcData 與依檔案推算的 unservedTerritories 只記錄 NPC 表覆蓋。authorityServed 另取自 served-index。兩者都無法證明實機可用。event_flow.py 的 NpcTable.runtime_path 對 EXPANSION_PLACEMENTS 190 張圖預設回傳 None，需 OF_E27_EXPANSION_NPCS=1 才通過這一關。bridge_front.py 使用此檢查。本輪未啟用。
- 新資料讓主線 67118、67125、67132、67530、67184、67185、67186、67190 與支線 67928 通過原靜態條件。九筆均以 candidate-review 保留 OPEN，仍缺獨立場景與互動驗證。沿用原欄位及四筆候選，不把站點分派到新任務清單。

## 驗證結果

|步|離線結果|未完成|
|---|---|---|
|144|35 站，67136 候選。check 和 test_check 零失敗|34 OPEN，未驗場景與 NPC 互動|
|145|35 站，67531 候選。自測四種變異均攔下|34 OPEN，含任務戰鬥入口與關卡完成|
|146|34 站，29 項檢查通過。只保留 67187、67188、67189 三份關閉草案|34 OPEN，無登記|
|147|34 站，67886、67891 候選，20 項檢查通過|32 OPEN，含 67892、67889 淡出後未分派過場|
|149|9 份副本資料，11 項變異攔下，6 項單測通過|4 項 heldOrOpen，3 項 soloBattlesOpen，未加入 DutyCatalog|
|150|397–402 共 30 個任務風脈與 20 個野外風脈，隔離重建相等，106 項通過|缺 travel/territories.json 入口、互動與角色持久化|
|151|141 份支線候選重建一致，21 項負測通過，16 份僅場景阻擋|141 份均未登記，OPEN，含 67928|

## 重跑

在儲存庫根目錄使用現有 Python 環境及 `-I -B -X utf8`。TEMP、TMP、TMPDIR 指向新的隔離目錄，E27_EXD 指向本機 TC named_tables/exd，REPO_ROOT 指向儲存庫。毋須啟動遊戲或服務。未合併候選，勿用 --merged。

- 144 在 data/original-client/quests/e27-x-hw-1 執行 check.py 與 test_check.py，均傳入儲存庫根目錄。
- 145 在 data/original-client/quests/e27-x-hw-2/tools 執行 check_x_hw_2.py --repo-root <根目錄> --defs <e27-x-hw-2 資料夾> --selftest。
- 146、147 在 tools/original-client/quests/e27_x_hw_3 與 e27_x_hw_4 執行 check.py 和 test_check.py，均傳入儲存庫根目錄。147 檢查器唯讀查詢 Git 追蹤清單。
- 149 在 data/original-client/duties/e27-hw 執行 check_e27_hw.py --selftest 與 test_e27_hw.py。
- 150 在 data/original-client/e27-hw-currents 執行 check_hw_currents.py。若重建，將 build_hw_currents.py 複製到新的隔離目錄才加 --write。
- 151 在 data/original-client/quests/e27-hw-optional 執行 check_hw_optional.py 與 test_check_hw_optional.py，均傳入 --repo-root <根目錄>。

144、146、147 的舊 lane 產生器仍為原始快照。本輪只在隔離副本調整能力表、路徑及候選範圍後產生資料，未改 lane 來源。直接用舊產生器覆寫會丟失這次的限制。
