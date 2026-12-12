# A6／A7／B3 任務擺放與擊殺

基準 `6f32a13`。隔離 Runs 重播通過 196 項檢查，其中 74 項拒絕。兩種擊殺順序、3 次重開後核對、1 次交付均符合預期。**未套用到主線、未列入 playable、未啟用、未實機**。結果和原始回呼雜湊見 `verified.json`。只有隔離實驗把 65917、65939 和 K1 對照 65938 加入臨時清單。

## 兩份提案

- `field.patch` 新增 Runs 規則，接在 `src/Reimagined.Runs/RunService.Quests.cs` 的 `QuestFieldSpawns`、`QuestKill`、`QuestInteract`、`QuestHandOver`。預設停用。宿主須在建立服務時明確傳入 `enabled=true`、`data/original-client/quests/spawn-groups-e25d.json` 與可信的當次接取、互動、實體查詢。只取這三個核准的 Level，資料不符拒載。未啟用時不讀此檔。
- `lighthouse.patch` **只改未列入、預設關閉的定義** `data/original-client/quests/definitions-e25d.json` 中 65939 第 2 段。把同位置目標合成一份，保留場景 2、6 兩候選，撤銷兩筆無憑據的自動完成。未改產生器，重新產製後須再比對。沒有修改前端、實機名單或共用 Level。

## 可核對的資料

三個一般怪皆以 TC `Quest.QuestListenerParams` 的 Listener、ConditionType 3、ConditionValue 配對 `QuestParams.ENEMY*` 及 `Level` Type 9。再用 `data/original-client/spawns/{148,138}.json` 的 `separate.legacyQuest[].points[].instanceId` 唯一對應 Base、Name，核對 TC `BNpcName.Singular` 與生成檔位置、朝向。以下槽位和 Lua PC 從 0 起算。

| 任務與階段 | 槽位 | 區域與 Level | BNpcBase／BNpcName | 出現／移除欄 | 計數 |
|---|---|---|---|---|---|
| 65917 第 1 段 | 1、2 | 148，3838969、3838970 | 12／590 北方兀鷲 | 1／0 | UI8AL 2 |
| 65939 第 3 段 | 4 | 138，3929855 | 17／963 炬光炸彈 | 3／2 | UI8AL 1 |

- **A6**　槽 0 為蛋 2001006／3838947。原生 `quest/003/SubFst060_00381` 第 2 列指向調查後遇敵。`IsAcceptEvent` 與 `IsAnnounce` PC 9–16 查物件與先前旗標 1 為否，PC 22、40 分查兩個敵人及 UI8AL + 16 × UI8BH < 2，`IsTodoChecked` PC 18–20 以 2 為門檻。成功與失敗參數分別 100、99，場景 1 空白。提案僅接 UI8BH 為 0、宿主證實已觸發的兩隻。
- **A7 設置**　區 138 槽 1、2 同為物件 2001260／3929792，出現段 2，移除欄分別 255、1。兩個監聽列只支持一處擺放。`GetEventItems` 指向 ITEM0 篝火鐵籠 2000343、UI8BH。場景 2 只開 `Inventory(true)`，場景 6 與 9 同一訊息，`IsAcceptEvent` 缺第 2 段分支。沒有充分依據選其中一場完成。只接受宿主另證派送、使用、放置成功且未取消的 `StationPlaceCage`。
- **A7 點燃與交付**　`quest/004/SubSea106_00403` 第 2–4 列區分設置、點燃和交付。第 3 段槽 3 另為 2001261／3929797，`IsAcceptEvent` PC 5–28 先查物件與旗標，再查敵人及 UI8AL。第 3、4 段 ITEM1 為炸彈的小指 2000344、UI8BL。第 4 段槽 5 為 1003246／3921240。`GetNpcTradeItemInfo` PC 19–27 對應該 NPC 與 ITEM1 ×1，場景 11 PC 32–39 使用任務物品交易，PC 37 的原指令 C=261 指向常數 1。合成宿主須在擊殺時另證收到物品，`StationTradeItem` 再核兌物品、數量、交易結果與未取消，通過後至 5，向 1003245 回報至 255。E26-live1 的 66104 紀錄不能證實 65939 實際回包。
- **R10**　僅作線索。`route_steps.jsonl.gz` 第 2137、2205–2207 行與 `quest_progress_execution.jsonl.gz` 第 382、404 行均未驗實機。回查本機原生表及 Lua，未以其 AfterInteraction 字樣直接授權生成。

## 驗證邊界與下一步

從儲存庫根目錄執行 `py -3 -B -X utf8 work/codex/live-support/field/verify.py`。重讀資料並重產兩份修補，在獨立暫存副本檢查套用、重播 `Probe.cs`，結果寫入同目錄。重產大份定義差異需等待。除上述正例，另查同名野怪、K1 混用、錯誤角色／區域／接取／實例、舊收據、放棄重接、缺物品、交易取消與重送。保留既有按計數欄分組的 `QuestRules.Kill`，不靠名稱單獨給進度，第一隻的 Level 記入 `Credited`。

**OPEN**　出現與移除欄不構成一般起訖區間。提案僅在現段、同區、當次接取已確認觸發時列出未記分者，離區、完成、放棄或已擊殺即不再列出。這是期望清單的離線驗證。還需在 `src/Reimagined.OriginalFront/QuestHost.cs` 的 `RefreshSpawns` 與 `src/Reimagined.Server/FieldWorld.QuestSpawns.cs` 核對啟用條件、實體移除與地面高度，重登後重建當次觸發及實體綁定，死亡時以可信來源分流 `StationFieldKill`，保留到收據完成。接取識別必須每次更新。未驗伺服器派送順序、第 2 段完成場景、任務物品實際發放、重生與實機戰鬥。戰鬥等級沿用任務等級推定。
