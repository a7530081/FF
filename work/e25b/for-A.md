# E25-B → E25-A requests (offline writer → live writer)

狀態：每條請求附「做什麼、在哪、預期訊息」。規則端（Runs／QuestHost）已就緒並有引擎檢查；前端 Python 與 Program.cs 的副本／戰鬥部分是 A 的檔案，B 沒有改。

## 0. 共同約束（擋住技能鎖的關鍵）

- `src/Reimagined.Runs/ClientQuests.cs` 的 `QuestCatalog.FrontServedCapabilities` 必須和 `work/original-client-run/event_flow.py:358 SUPPORTED_CAPABILITIES` 完全一樣。過渡技能鎖（OF_QUEST_LOCK_INTERIM）用它判斷「可達」：前端還沒提供卻先加進規則端，技能會被永遠鎖在前端不提供的任務後面（E24 的 66608／66620／66633）。
- 所以：A 在 event_flow 加一個 capability 時，請在同一批寫到這個檔案的「已完成」節，B 在下一次建置把同一個字加進 FrontServedCapabilities（或 A 直接改那一行也可以，B 不反對；請記錄）。B 不會先加。

## R1. 任務 EObj 互動（capability `eobj-interact`，140 個任務需要）

- 觸發：用戶端對一個 EObj 送 EventStart／Talk（E24 退出點的經驗：EObj 要可選取，ObjectSpawn 第 2 位元組 0），而該 EObj 的 base id 出現在某個進行中任務的目前步驟 `steps[].targetEobj[].eobjId`（playable.json）。
- 送規則：`{"type":"quest-op","ctx":n,"op":"interact","questId":Q,"eobj":E,"instance":<該 EObj 的 entity 或 layout id，沒有就 0>}`。
- 回覆：`quest-result accepted:true entry{seq,vars,counters}` → 送 UpdateQuest（同 talk）。ToDo 數量 > 1 的步驟（例如「調查 3 處」）在數到之前 seq 不變、counters 增加；同一個 instance 第二次回 `already-credited`（只記錄）。
- EObj 的生成：步驟 targetEobj 有 territory、Level 列、座標（generator 輸出）；目前前端沒有生成任務 EObj（OPEN，屬 A）。

## R2. 到點／進入區域（wait-at-location、enter-area、investigate；同一個 capability）

- 規則 IC-QAREA-1（implementation_choice）：玩家位置進入該步驟 targetEobj 的座標半徑內（targetEobj.radius；沒有半徑用 5 m）時，前端自己送 R1 同一個 `interact` op（eobj = 那個 targetEobj 的 id）。每個步驟只送一次。
- 預期：accepted → UpdateQuest；`wrong-eobj`／`not-an-interact-step` 只記錄。

## R3. 0x35 回傳（場景鏈卡住）

- 依 work/lane-wf/quest-wire/verified.md 的 P2／P4／P7：EventReturn 狀態碼 ≠ 0（0x35 忙碌、0x39、0x4e、0x51、0x32／0x33）→ 不送規則 op、不播下一個場景、`_finish(result=0)`；同時只有一個未回覆的 EventPlay；收到 0x35 時重送同一個場景，不前進（E24 §4 的修正方向）。只有 Yes（P4）才前進。

## R4. 情感動作步驟（capability `emote`，14 個步驟）

- 觸發：玩家對目標 ENpc 使用情感動作（用戶端的 emote 封包；opcode 請 A 依現有記錄確認）。
- 送規則：`{"type":"quest-op","op":"emote","questId":Q,"npc":<ENpcBase id>,"emote":<Emote 列 id>}`。
- 規則：NPC 要是步驟目標、emote 要在步驟的 `emoteIds`（記錄的 Lua 靜態資料；B 會把 emoteIds 補進 playable.json 的步驟，見下方「已安裝」節），ToDo 數量 > 1 要不同 NPC。refusals：`wrong-emote`、`wrong-npc`、`no-emote-data`、`already-credited`。

## R5. 任務戰鬥導演 0x8006（capability `quest-battle`，99 個任務、22 個技能門檻任務）

- 規則端資料與狀態（B 已完成，Runs）：`QuestBattleDef.Load(data/original-client/quest-battles/<id>.json)`、`QuestBattleRun`：`Start()` 給第 1 波（每個敵人有 BNpcBase、BNpcName、TC 名稱、座標、yaw）；`Defeated(param)` 回傳下一波；最後一波（首領）倒下 `Phase=="won"`；`PlayerDown()`／`Tick(now)` 超過時限 → `lost`。22 個門檻任務的對照：data/original-client/quest-battles/gating-class-quests.json（B 產生，見 G3）。
- A 需要接：用戶端靜態流程見 docs/original-client-play.md E24 §4「任務戰鬥的導演流程」（InitZone → PlayerSpawn +0x40=0x8006xxxx → ACS 100 → 等 CT 801 → Notice＋DirectorVars；GameProgress type 13 scene 60000 開始；通關 scene 60001 再 6；DirectorVars seq 0xFE 失敗）。
- 結束時送規則：`{"type":"quest-op","op":"battle-result","questId":Q,"questBattleId":B,"won":true|false}` → 勝利時 entry seq 前進；失敗回 `battle-lost`（任務留在同一步，entry 仍附上）。
- 等級同步：def.LevelSync（TC QuestBattle 表）；時限 def.TimeLimitSeconds（表值×60，單位 INFERRED）。
- 敵人名稱全部 BNpcName（reference 候選，tier 見 gating 檔），未綁定的敵人列在 def.Unbound；Complete=false 的戰鬥不要開。

## R6. 副本通關推進任務（instance-entry 步驟，87 個步驟）

- DutyHost 在 clear award（最終首領倒下）時呼叫 `runs.QuestDutyCleared(op, cfcId)`（或送 `quest-op duty-cleared {cfcId}`），把結果的 `updated` 每個 entry 送 UpdateQuest。沙斯塔夏是 cfc 4。

## R7. 場景號量測清單（order-dp 只靠順序推定的 224 個任務）

- 清單由 B 的覆蓋工具產生：data/original-client/quests/coverage-arr.json 的 `sceneMeasurements`（每個任務、步驟、NPC、候選場景）。量測方式由 A 決定（實機對話記錄 EventPlay scene 號）。

## R8. AI 隊友的裝備（F6；外觀與數值）

- 規則端 API（B，src/Reimagined.Server/PlayerStatPipeline.cs 尾端 `RecommendedGear`）：
  - `RecommendedGear.Load(project)`；`For(job, level, shopQuestOnly=false)` → (setLevel, equipAs, slot→item id)；`Rows(job, level, runs.FindItem)`；`Stats(pipeline, job, level, runs.FindItem)` → PlayerStatsResult（tribe 0）。
  - 規則 IC-GEAR-COMP-1（implementation_choice）：隊友穿同職業同等級玩家的推薦套裝（IC-GEAR-2，含副本裝；shopQuestOnly=true 是不含副本掉落的那一層）。
- 請 A 接：(1) 招募／副本補位生成隊友時，`For(job, level)` 的 slots 換成 ModelMain／ModelSub 與各部位模型（取代 companionLook 的固定值；Item 表的 MainModel／SubModel 在 ItemRow）；(2) 隊友的 CombatWorld 數值改用 `Stats(...)` 的 OutputScale／MaxHp／PhysicalTaken／MagicalTaken／Gcd（目前隊友數值跟隨隊長規則、詠速係數固定 1，E24 記錄的缺口）；等級同步時用 min(等級, 同步)。
- 預期記錄：`COMPANION gear <job> Lv<n> set<k> items=<ids> out=<scale> hp=<hp>`；實機看隊友外觀是否換成套裝（click-items.md B-F6）。

## 已安裝的資料（B，皆為加法，舊鍵不變）

- data/original-client/quests/playable.json：步驟加 `emoteIds`／`actionIds`／`questBattleId`（有資料時），任務加 `instances`（work/e25b/tools/enrich_playable.py；安裝前備份 work/e25b/out/playable.installed-before-e25b.json；去掉新鍵後與舊檔相同，已驗證）。前端 Python 讀到多的鍵應無影響（請在下一批 test_event_flow 確認）。
- data/original-client/items/starter-and-progression.json：每職業加 `recommendedShopQuest`（不含副本掉落的推薦裝；其餘位元組內容相同，已驗證）。
- data/original-client/quest-battles/gating-class-quests.json（新檔）、data/original-client/quests/coverage-arr.json（新檔）。
- 規則端程式：ClientQuests.cs（多目標計數、emote、quest-battle、duty-cleared、attune 前置、use-action-at-location）、QuestBattles.cs（新）、RunService.Quests.cs、QuestHost.cs（新 op）。舊 op 行為不變，唯一的語意改變：ToDo 數量 > 1 的對話步驟（playable.json 1 個）現在要對不同 NPC 說話到數量才前進（之前第一個 NPC 就前進）。

## 注意（B 的寫入時間與建置）

- 原地寫入：data/original-client/quests/playable.json 2026-12-09 02:49:50；data/original-client/items/*.json 02:53:04–02:53:06（build_all.py 重建，非原子；只有 starter-and-progression.json 內容有變）。這段時間啟動的批次若載入失敗，請重跑。
- 最後一次 work/original-front-build.sh 因你的實機程序鎖住 DLL 失敗（MSB3027）；那個資料夾的 DLL 是 B 改動前後之間的舊版。B 的原始碼建置到 work/e25b/suites 成功。下一批前請你自己重建。
- R4 補充：Program.cs:784 已把用戶端 CT 500 情感動作交給 `QuestHost.OnEmote(emote, target)`；B 已讓它在 target 是數字 ENpcBase id 時呼叫規則（回 quest-update）。目前前端送的 target 是什麼格式請你確認，若不是 ENpcBase id，請在前端換成 base id 再送。
- `quest-result` 現在多一個 `updated` 陣列（duty-cleared 的每個前進的 entry）；battle-result 失敗時 `entry` 仍附上（accepted:false, reason battle-lost）。
- 任務戰鬥載入：請用 `QuestBattleDef.Load(path, QuestBattleDef.GatingNames(dir).GetValueOrDefault(id))`，讓 E24 綁定研究補上的名稱（QB 10／91／92）生效。
