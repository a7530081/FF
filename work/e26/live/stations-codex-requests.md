# E26-stations：交給 Codex 的規則／資料缺口

來源：work/e26/specs/stations-5-16.md 第 9 節與評審更正，再以 2026-12-12 的工作樹重新核對（`data/original-client/quests/definitions-e25d.json`、`playable.json`、`spawn-groups-e25d.json`、`data/original-client/npcs/<區>.json`、`data/original-client/quest-battles/<id>.json`）。
本階段**沒有修改**下列任何一項：沒有動 `src/Reimagined.Runs/ClientQuests.cs`、`tests/Reimagined.Quests.Checks/Program.cs`、`playable.json`、`definitions-e25d.json`、`FrontServedCapabilities`、`event_flow.SUPPORTED_CAPABILITIES`。
標記：MEASURED-static＝讀本機資料得到；INFERRED＝推論；OPEN＝未知。全部是靜態核對，沒有任何一項在遊戲裡看過。

本階段的試驗名單在 `data/original-client/quests/station-trial.json`（由 `work/e26/tools/build_station_trials.py` 產生）；其中 `notListed` 列出 12 個沒有納入的任務與原因，與下表對應。

## A. 任務資料（definitions-e25d.json／playable.json）

| # | 任務 | 欄位 | 現況（MEASURED-static） | 需要 |
| --- | --- | --- | --- | --- |
| A1 | 66079 海詞石窟的潛伏者 | `questBattles` | playable.json 裡是空陣列，但 seq 2 的 `questBattleId` 是 35。`ClientQuests.BattleResult` 在步驟有編號時用步驟的，所以現在能動；任務層清單與步驟不一致 | 任務層 `questBattles` 補上 35，或明定以步驟為準 |
| A2 | 65981 追蹤可疑者 | `steps[1,3].targetEobj` 與 npcs/148.json | 定義有 Level 列（2000953＝3802075、2001194＝4202446，區 148，有座標），但 npcs/148.json 的 `eobjs` 沒有這兩個物件（不在目前收的圖層）。seq 2 的戰鬥（QB 11）沒有任何觸發互動 | 把兩個物件收進 npcs/148.json（含圖層與出現條件），並確認 QB 11 的觸發點（seq 1 物件場景 3 之後自動進場，或另有提示）。前端的「以步驟 Level 列解析目標」後備已可處理沒有進表的物件，但沒有互動資料時不會播場景 |
| A3 | 65711 尋找測量器材 | `steps[1].targetEobj` | 四個物件（2000141、2000147、2000148、2000149）`levelRow`／`territoryId`／`position` 全為 null，任何 npcs 表都沒有它們；步驟有三個計數器（UI8AL 1、UI8BH 2、UI8BL 1）但沒有物件到計數器的對應 | 物件的擺放列與「哪個物件記哪個計數器」 |
| A4 | 69391 森林面對的威脅 | `steps[1]` | 步驟類型是 kill（BNpcName 120 ×3 記 UI8BH），同一步還有物件 2000010（無擺放）與 UI8AL 1 的目標；capabilities 是空的卻不在 playable.json | 物件擺放與 UI8AL 目標的來源；決定這一步是「調查物件＋討伐」兩個目標還是其他形式 |
| A5 | 65665 牢獄之影 | `steps[2,3,4]` | seq 2 有五個對話目標（1000512–516，UI8AL 5），其中 1000512 沒有任何互動資料；seq 3 的戰鬥提示在 NPC 1000740（場景 18、19，confidence `structure`），提示互動同時標 `completesStep`；QB 15 的 `adaptedProposal.start` 是空的 | 五人對話各自的場景；提示互動到底完成 seq 3 還是直接進 seq 4 的戰鬥；QB 15 的起點 |
| A6 | 65917 調查飛行的魔物 | `steps[1].kills` 與 capabilities | capabilities 寫 `event-enemies`，但兩個 kill 都沒有 `eventEnemy`；spawn-groups-e25d.json 有兩個**不同**的 Level 列（3838969、3838970，BNpcBase 12，spawnAtSeq [1]，despawnAtSeq [0]）。評審更正：規格寫「兩隻在同一個 Level」不成立 | 這是「任務擺放的一般怪」（規格的 E 類），不是 K1 事件敵人：由 `QuestFieldSpawns` 依這兩列生成，擊殺走一般計數。物件 2001006（148，實例 3838947）在這一步的作用也待定 |
| A7 | 65939 燈塔異狀 | `steps[2,3]` | seq 2 的 `targetEobj` 把 2001260（Level 3929792，區 138）列了兩次，且有兩個都標完成的互動；seq 3 的 kill（BNpcName 963）沒有 `eventEnemy`，spawn-groups-e25d.json 有 Level 3929855（BNpcBase 17，spawnAtSeq [3]）；另有 hand-over | 去掉重複物件、確定哪個互動完成步驟；seq 3 同 A6（任務擺放怪的生成）；seq 4 的交付物 |
| A8 | 66002 倒賣的疑惑 | `steps[1..4]` | seq 1（表情 12 對 1002640）、seq 2、3、4 的 `scenes` 全空；seq 2 的事件敵人（BNpcName 283，Level 3931777）`qty` 0、`counter` null，而 todo 是 UI8AL 3，另有三個 NPC 目標 1002641–643；seq 4 兩個物件（2001279 有列、2000449 無列） | 各步場景；seq 2 的三次計數到底由誰記（三個 NPC？擊殺？）；seq 4 物件對應 |
| A9 | 66005 背叛的代價 | `steps[2,3,4,5,6]` | seq 2、3、6 的 `scenes` 全空；seq 4 的平面場景 26 在互動資料裡不屬於 1002647（1002647 只有 seq 2 的場景 6）；seq 3 目標 1002646 要 UI8AL 2 但只有一個完成互動；1002649、1002650 不在 npcs/134.json；戰鬥提示在 1002648（seq 3，場景 17、19），不是 seq 4 的目標；QB 29 的 `adaptedProposal.start` 是空的 | 逐步場景歸屬、兩個未擺放 NPC、提示互動所屬步驟、QB 29 起點 |
| A10 | 66086 大霸王樹下 | `steps[1,2]` | seq 1 目標 1003996 沒有互動資料；平面場景 2 依規格同時是戰鬥提示又帶 fadeOutWithoutFadeIn（評審指出兩者衝突）；物件 2001853（141，實例 4236105）沒有定義列 | 提示在哪個互動、場景 2 的旗標以哪個為準 |
| A11 | 65856 成功的兩面 | `steps[2,4,5]` | seq 4 的目標是 1002955（場景 15，完成），但戰鬥提示在 1002952（場景 16、17，`structure`），不是任何步驟的目標；seq 2 是四人交付（UI8AH 4）；物件 2001851（141，實例 4217146）沒有定義列 | 提示互動所屬步驟；四人交付的道具與場景 |
| A12 | 65843 礦石狂 | `steps[1]` | 三個 kill（BNpcName 575）`qty` 0、`counter` null，todo 也是 (0, 0, null)；`QuestCatalog.Load` 讀這個任務會丟例外（kill 步驟沒有可用的計數），所以不能做成 trial 檔 | 數量與計數器；物件 2000268（Level 3505674，區 141）在這一步的作用 |
| A13 | 66039 奪回娜夏孔雀石！ | `steps[1].kills` | 三個事件敵人（Level 3952090）的 `bnpcNameId` 是 null，todo 是 UI8AH 2；`QuestCatalog.Load` 同樣丟例外 | BNpcName 列（依怪物命名規範須由已安裝的 TC 表取得並有擺放證據）、數量與計數器 |
| A14 | 65948 杳無音訊的造船師 | `steps[255]` | 已在 playable.json、capabilities 空，但回報步驟 `scenes` 空，要 `OF_SCENES_NEW=1` 才有場景可播；評審指出回報 NPC 1002274 有兩個候選互動 | 確定回報場景，或註明只能在 OF_SCENES_NEW 下試 |
| A15 | 66004 海盜往事 | `steps[1,2]` | 擊殺（421 ×2、418 ×2）與交付都記在同一個 UI8AL；規格標為「待核對」 | 確認共用計數器不會讓交付步驟一開始就視為完成 |
| A16 | 多個任務 | `targetEobj[].levelRow` | 物件在 npcs 表有擺放但定義列是 null：65915（2000688／2000689＝148 實例 3687683／3687684）、66003（2001237–39＝134 實例 3929266–68）、66086、65856、69389（2001740＝141 實例 4164999）、65917、65938（2001256–59＝134 實例 3927155／57／59／60） | 定義列補上 Level（實例）編號。本階段的名單以 npcs 表的 `questUses`／實例編號為準，不依賴這個欄位 |
| A17 | 65913、65951、65938 等 | 回報步驟的交付 | 規格第 9 節：回報時要交付的任務道具（事件道具）沒有資料，capabilities 也沒有標 `hand-over` | 事件道具的取得與交付資料；在補齊前回報只播對話 |

## B. 規則端

| # | 項目 | 現況 | 需要 |
| --- | --- | --- | --- |
| B1 | 任務戰鬥的敵人名稱 | quest-battles/{11,15,18,29,35,37}.json 的敵人只有 `nameCandidate`，tier 是「REFERENCE（SapphireServer legacy layout…）」，沒有 BNpcName 擺放證據 | 依 AGENTS.md 的怪物命名規範綁定 BNpcName 後，才可能做「原野內改編戰鬥」。本階段因此沒有生成任何任務戰鬥的敵人 |
| B2 | 任務戰鬥本體 | 沒有任何進場或戰鬥。`OF_QUEST_BATTLE=prompt` 只回拒絕；`aid-win` 是標示清楚的測試輔助（不打就算贏）。QB 15、29 沒有起點；敵人等級沒有來源 | 決定路線：原野內改編（需 B1、等級、位置）或副本式進場（導演封包，靜態線索在 work/e26/ref/duty.md，全為 OPEN） |
| B3 | 任務擺放的一般怪（E 類） | 65917、65939 的怪由 spawn-groups-e25d.json 指定在某一步出現；src 底下沒有任何程式讀這個檔，`QuestHost.RefreshSpawns`→`RunService.QuestFieldSpawns` 只送出步驟上帶 `eventEnemy` 的敵人 | 依 `spawnAtSeq`／`despawnAtSeq` 生成與移除，擊殺記入步驟計數 |
| B4 | K1 事件敵人的出現時機 | 本階段在 `OF_QUEST_EVENT_ENEMIES=1` 下沿用既有做法：步驟一開始就生成。原版多半是調查物件之後才出現（例如 65938 的五個物件、69389 的 2001740） | 物件互動與生成的關聯資料；在此之前屬改編 |
| B5 | `QuestCatalog.Load` 對不完整任務的處理 | 遇到 A12、A13 這種 kill 步驟會丟例外，整份清單載入失敗，所以 trial 檔不能放這類任務 | 改成略過並記錄該任務，或由資料端先補齊 |
| B6 | 放棄任務 | `abandon` 只在事件敵人開關開著時可用（既有行為，本階段沿用同一條件） | 是否要成為一般操作 |
| B7 | 能力清單 | `eobj-interact`、`quest-battle`、`event-enemies`、`emote` 仍不在 `FrontServedCapabilities`／`SUPPORTED_CAPABILITIES`。本階段只在前端記憶體內、只對名單任務、只在對應開關全開時略過 | 實機確認後由 Codex 決定哪些能力正式加入清單 |

## C. 本階段刻意沒有碰、需要實機結果才能定案的封包

見 work/e26/live/stations.md 第 7 節。摘要：物件點擊的載體（假設 Talk 766）、戰鬥提示場景的回傳值（假設 params[0]＝1 是「是」）、施法條封包（ActorControl 類別 3）、表情目標的形式、C2S 994 沒有路由。
