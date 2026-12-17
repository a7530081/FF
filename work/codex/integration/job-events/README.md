# 吟遊詩人兩個任務的受控驗證

預設關閉。已用正式任務主機、角色職業、物品與技能列驗證 66622、66623 的規則。兩個編號在一般目錄仍為不可達，不能據此宣稱弓箭手可自然轉職或客戶端演出已通過。

## 離線重跑

在專案根目錄執行以下一行。只使用專案既有 .NET、套件和資料。建置輸出與合成角色都置於本目錄的 `.artifacts`，不啟動服務或遊戲。

```powershell
& work/original-client-study/venv/Scripts/python.exe -I -B -X utf8 work/codex/integration/job-events/verify.py
```

2026-12-17 合併主機掛點後重建為 0 警告、0 錯誤，155 項檢查通過。一般技能列在交第一件前沒有兩招，交 66622 後有 3561，再交 66623 後增加 116。同步至 34 級兩招都移除，35 級只剩 3561，無同步重連後保留兩招。取下水晶回 ARC 時不能交件。另驗證缺一隻、重送、重連、換角色、不同區、取消、無名稱及一般怪冒充均不會冒領。

### 測試前置與尚未通過的關卡

* 原樣載入 66621 到第 4 段，只有 NPC 1007834 的 `investigate`。既有交談入口拒絕並回傳 `not-a-talk-step`，直接交件為 `not-ready`，不給資格。
* 正測另建合成角色，給予 65612、66049 前置並在獨立測試目錄記憶體中將 66621 第 4 段改為同 NPC 的 `talk`，再走既有結算和實體水晶裝備。這項替代只在 `JobEventChecks.cs` 中生效。正式 66621 定義和資料檔未變動，第 3 段道具 2000813 的收交與場景 11 順序仍待核對。
* 戰鬥輸入由合成的 `FieldDeath` 和 `CombatEvent` 送到 `Bridge.Defeated`、`Observe` 及 `QuestHost.OnEnemyDefeated`。沒有實測實際生成位置、戰鬥強度、前端事件回傳、讀條、授技畫面或熱鍵。

## 主機啟用條件

* `OF_JOB_EVENT_TRIAL` 僅接受 `66622` 或 `66622,66623`。任務載入需啟用，`OF_QUEST_LOCK_INTERIM=0`，`OF_CLASS_CHANGE` 不能為 0，`OF_SOUL_CRYSTALS`、`OF_QUEST_EVENT_ENEMIES`、`OF_SCENES_NEW`、`OF_QUEST_EOBJ`、`OF_QUEST_EOBJ_SPAWN` 均為 1。地圖、選項或資料不合時整組不載入。
* `RunService` 採用 `OriginalKitRuns` 和 `OriginalSoulCrystals`，停用 `QuestLockInterim`。驗證同一擁有者與角色、BRD 已有資格且已解鎖、13 槽裝備 4546、前置已完成並正式領獎。不得由主機測試授予 65612、66049、66621、66622、66623。
* 操作須在非副本、非復活返回、非騎乘、未換區且非戰鬥中，距離來源點不逾 6。戰鬥計數只採同角色目前區域的已死亡任務實體，核對出生位置、群組、實體生命編號、當次擊倒識別、模板、名稱與等級，每個點一次。重連只補未消滅的點。交件使用既有 `QuestComplete`，經驗倍率欄 400，由原表換算，沒有金幣或道具。

## 前端驗證欄位

`quest-op` 的封套使用 `type`、`ctx`、`op`、`questId`。除 `abandon` 只送封套外，要求 `result=1`，若有 `cancelled` 必須為 false，`scene` 等於 `scenes` 最後一項。下表為本機嚴格驗證條件，尚待原版前端交叉核對。前端不送擊殺數、場地、經驗或解鎖。

|操作|等級與前置|區域|目標與 instance|seq|scenes|附加欄位|
|---|---|---:|---|---:|---|---|
|accept|66622 為 35 級、66621 已領獎。66623 為 40 級、66622 已領獎|153|npc 1006750、4254700|0|[0,1]|無|
|interact 66622|接取時職業 23|137|eobj 2002366、4305561|1|[3]|action=12|
|interact 66623|接取時職業 23|145|eobj 2002365、4305464|1|[3]|action=12|
|complete|已集齊等待物件與所有點位|153|npc 1006750、4254700|255|[4]|choice=-1|

## 資料核對

* `data/original-client/quests/` 使用 `playable.json`、`definitions-e25d.json`、`class-ARC-BRD.json` 與既有經驗、交易、任務變數表。另讀 `data/original-client/items/items.json`、`npcs/{137,145,153}.json`、`spawns/{137,145}.json`、`data/story/scenes/{66622,66623}.json`、`data/jobs/generated/brd/actions.json` 和既有角色、技能資料。
* 66622 的 4305637、4305638、4305639 對模板 1943、1944、1945，同名 2051，來源等級 36、38、40。66623 的 4305478、4305479 對模板 193、194，兩者來源等級皆 35。66623 舊定義給 273、274，兩份點位資料的同一 instance、模板、座標、圖層、中文名及 `levelSheet.legacyTwin` 對上 2049、2050，故只在此試驗內採後者。圖層名的 350、400 與任務等級次序相反，未以圖層名稱推斷等級。
* `EVENT_ACTION_WAITING2_MIDDLE=12`、`isAcceptEvent` 與 `wait-at-location` 支持等待事件，但同時也有搜尋動作 1。需實機核對等待完成回傳、場景 3 順序、交件後場景 5 及實際等級名稱。未確認前不開預設。
