# 任務相關封包：靜態分析結果（2026-12-07，未實機）

由離線分析線回報、主線代為存檔。腳本 `q1`–`q17`（`q17_wire_checks.py` 可重生主要證據）、`opcodes.json`、`out/`。
標記：MS＝本 exe／資料表靜態量測；REF＝Sapphire／Kawari／ClientStructs（本版未驗證）；INF＝推論；UNK＝未知。

## 1. 交付道具（Request 視窗）
- 開啟（MS）：伺服器不需送特別封包，播放含 Lua `NpcTrade` 的場景即可，視窗在用戶端執行。`NpcTrade` 0x16c7480 → `[EventFramework 0x295b1a0+0x1e8]` vf 0x2d0；`CancelNpcTrade` 0x16c74b0（vf 0x2c8）；`SetNpcTradeItem` vf 0x428。例：SubWil000 場景 1 `a0:NpcTrade(NPC_TRADE_INVENTORY_MODE_EVENT, nil, nil, ITEM0, 1, false)`。
- 關鍵物品用 `MODE_EVENT`；背包物品用一般模式，每項帶 HQ 旗標。呼叫回傳 1 加每項 3 個值。
- 確認時用戶端送（MS）：場景回傳值 0xb4f560 → 0x16b3e80 → handler vf 0x148（0xb3f100）→ EventReturn 發送 0xa6c6f0。一般回傳 `1` → EventReturn 710 [1]；SubWil000 回 4 個數 → 486。依參數數量選 opcode：≤2→710、≤4→486、≤8→702、≤16→921、≤32→522、≤64→791、≤128→589、其餘 872。
- 更正舊文件（MS）：opcode 512 不帶交付物品。版面（72 B）：+0 handler、+4 scene u16、+6 status u8、+7 count u8（≤8）、+8 u32[8]、+0x28 char[32]（Lua 場景回傳的字串）。
- 取消（MS）：`CancelNpcTrade`，場景回 0 → EventReturn [0]。
- 未知 handler 的場景（MS）：用戶端送 status 0x40 的 EventReturn（0xb747b0 → 0xb74954）。
- 物品轉移 UNK：容器 2005 由 0x180 類的待決庫存操作使用，會送 client op 760（16 B：u32 ctx 取自 InventoryManager+0x1e00 計數、u8 state 4/6/7/8/0x13/0x14）並等 836 type-7 ack。UI 呼叫端（0xb138e0）金幣上限 1,000,000，較像玩家交易而非 NpcTrade（INF）。卡住風險：若 NpcTrade 走這條，視窗會等到伺服器以 836 type 7 回覆 760。
- 建議順序（INF）：Talk 766 → EventStart 721 → EventPlay（交付場景）→ 用戶端 EventReturn [1,…] → 伺服器自行扣除物品（關鍵物品或背包物品，除非要求 HQ 否則 NQ；送格子更新與 836 ack）→ 下一場景或 EventFinish 177。若收到 760，以同 ctx 的 836 type 7 回覆。

## 2. 任務獎勵選擇
- 開啟（MS）：伺服器播任務場景 100，其呼叫 `QuestReward`（0xc6e540）。腳本：`r3, r4 = QuestReward(a2, a1); if r3 then QuestCompleted else CancelNpcTrade; return r3, r4`。用戶端回 EventReturn 710 [r3=1 接受／0 取消, r4=選擇]。
- UNK：r4 是索引還是物品 id（INF：可選獎勵欄的索引）。線索：`GetQuestRewardItemArrayIndex` 0xb7bb60；REF AgentJournalResult +0x4C。

## 3. 任務給的技能與特性（用戶端檢查哪個位元表）
- 檢查函式（MS）0xa4c340：id < 0x10000 → UnlockLinks 位元（UIState+0x19e2c = 0x2959a3c，LSB 先；登入由 PlayerSetup +0x363（92 B）填，或執行期 ACS 41 經 0xa4c290）。否則 → 已完成任務位元表（QuestManager 0x295a0e0 +0x2e0，MSB 先；登入由 503 填，或執行期 419，handler 0xa8c220）。可選 minSeq 亦接受進行中任務；一旗標允許 UnlockLink 245 繞過。
- Action.UnlockLink 走 0x8aac70 → 0xa4c340：任務 id 連結只要 503／419 即滿足。Trait.Quest 同規則（0x9e7f60）。
- 419 執行期（MS）：設位元後 0xa8c220 呼叫 0xb69520（重估事件處理器）、UI 旗標 +0x8807 |= 0x10、走一個 u16 清單（未完全追）。未見其使 PlayerState+0x8c0 的技能快取失效（UNK）。
- MountSpeed（MS，agent 表 0xa54980／0xa54c10）：TerritoryType +0x38 選 MountSpeed 列 {C0 任務, C1 UnlockLink, C2 速度}，**兩個非零條件都要滿足**。地圖 141 → 列 12：任務 66260 **且** UnlockLink 349；140 → 列 11（link 348）；148 → 列 7（link 344）。解釋 E18（INF）：只設 503 無效。修法：同時在 PlayerSetup 設 UnlockLink 349（byte 0x363+43=0x38e，mask 0x20）或送 ACS 41 id 349。移動速度的實際取用處 UNK。
- GeneralAction 與 Emote：兩表都有 UnlockLink 欄；0xa4c340 有 85 個呼叫者、0xa4c310 有 210 個（`out/q12`）。逐表取用未追，INF 同規則。

## 4. 換職業／轉職
- UpdateClassInfo 126（handler 0xa724f0，MS）：+0 u8 ClassJob → PlayerState+0x7e（0x9e2090）；+2 u16 等級 → 0x9e7810（重估技能與特性閘門）；+4 u16 該職業等級（0x9e7830）；+6 u16 同步等級；+8 u32 經驗；+0xc u32 休息經驗（INF）。等級變動再呼叫 0xa50f70，並 0xb69f70（mask 1＝職業、2＝等級）→ 0xb72dd0。**不會**改變可見角色的 ClassJob。
- ModelEquip 420（handler 0xa73070 → 0x86b000，MS）：+0x11 u8 ClassJob → CharacterData（actor+0x1a0）+0x2a（經 0x85a040，變更時觸發 vf[1](old,new)）；+0x12 等級 → actor+0x1cb。這解決量表線的「ClassJob 變更未知」。（opcode 表對 420 標為「likely」、經混淆。）
- 裝備武器或靈魂水晶：用戶端只送一般庫存移動 355。
- 建議回覆順序（INF）：庫存 ack（836＋格子）→ UpdateClassInfo 126 → PlayerStats 337 → ModelEquip 420 → AC 5（僅特效 0x75）→ 量表重設 → HP/MP 更新。
- 快捷列刷新 UNK（INF：快捷列按職業存在用戶端本機）。套裝（gearset）opcode UNK：候選 72 B（133；sender 0x8397c4）、128 B（118；sender 0x1851c8c）。`RequestUpdateClassJob`（0x195f990）未追。

## 5. 紀錄中的不明用戶端請求
| 請求 | 發送處（MS） | 意義 | 回覆 |
|---|---|---|---|
| CT 105 | 0xa4e280（輸入點 0x7463ca／0x747bad，詠唱檢查之後；事件開始 0xb65ed4） | 取消詠唱（REF Sapphire CANCEL_CAST） | 中斷詠唱（REF AC 15） |
| CT 108 {index, actorId} | 0xa332d0（自 0x81e53e） | 7 項清單中的角色不在物件表 0x2723860（INF：請求該角色） | INF：生成或忽略 |
| CT 420 {container, slot} | 0x8300e5..0x8306db，836 type-7 ack 之後 | 格子變更通知 | INF：不需 |
| CT 830（全零） | 0xb6ca2e（EventFramework 更新；+0x447c 設定後 ≥2000 ms 去抖） | 僅由 AC 41（0xb69f70 mask 4）與庫存程式經 0xb67a00 觸發；換圖中略過。INF：「重新檢查事件條件」 | INF：不需 |
| CT 1011 {成就 id} | 0xa1e660（自 0x528480；id 3818、3811） | 成就狀態請求（INF） | INF：不需 |
| CT 1002 {1\|2} | 0xa1ef00（進圖） | REF TrophyReception | INF：不需 |
| CT 816 | 進圖 0x8211d0 | REF EnterTerritoryEventFinished | 不需 |
| op 247（632 B） | 0xa71110；唯一呼叫者 0xe8eae0（某 agent） | 意義 UNK（INF：設定／可用性同步） | INF：不需 |
- op 247 版面（MS）：+0 u8=1；+1 未初始化填充（盤點中的「變動 u16 0x0675」是誤讀）；+2 u16 = 0x9e7990(PlayerState,1)；+4、+8 u32 旗標；+0xc 起 0x130 位元組旗標表（2×256 項，第一組上限 58，靜態表 0x2051840）。

## 6. 區域觸發、EObj、以太之光共鳴
- 範圍與地圖 opcode（MS，`q14`）：434（24 B，0xb647e1）與 364（24 B，0xb64f3b）：{u32 arg, u32 handler, xyz}；364 讀待決事件全域 0x2728c78／0x2728c7c。506（8 B，0xb65754）：{handler}＝EnterTerritory（INF）。434／364 何者為 WithinRange、何者 OutOfRange：UNK。
- 點 EObj：Talk 766 {target, handler}。範圍由 Lua `EnableEventRange`／`DisableEventRange`（0x18d9910／0x18d99e0）在用戶端啟用。
- 以太之光共鳴：場景 3 之後 AC 509 → 0xa4c520，再 0xb69f70 mask 8（MS）；不觸發 CT 830。

## 7. 飛空艇、渡船、陸行鳥驛站
- 通用 Warp 腳本（MS，`warp/warp.txt`，handler 0x20000|Warp 列）：場景 0（IsQualified → 是／否 → 淡出 → 回 1 出發／0 留下）；場景 1000（行前過場，跳過回 1）；場景 1001（行後過場）；場景 1002 無動作。
- Warp 表（MS）：C0 名稱、C1 問句、C2 目的地 Level/PopRange、C3/C4 行前／行後過場、C6 TerritoryType、C7 WarpCondition。例：列 131077 為往地圖 152 的渡船，過場 590354／590355。WarpCondition：C0/C1 任務、C4 金幣（40／80）、C6 職業等級（10／12）。
- 伺服器順序（INF）：場景 0，用戶端回 [1] → 扣金幣 → 場景 1000 → 474＋916 到 C6 地圖 C2 位置 → 新圖播場景 1001 → EventFinish 177。
- 陸行鳥驛站（MS，`transport/chocobotaxistand.txt`）：場景 0 檢查職業等級 ≥10、顯示選單、`IsChocoboTaxiPossible`、`ChocoboTaxiMenu`（路線、名稱、車資、分鐘），用戶端檢查金幣，回傳 ChocoboTaxi 路線列（或 0）→ EventReturn [列]。伺服器扣金幣並移動玩家；真正的軌道騎乘 UNK（最簡單是直接傳到目的驛站）。已解鎖驛站集合的來源 UNK。

## 零輸入實機量測（建議）
1. PlayerSetup 設 UnlockLink 349 並在 503 標 66260 完成 → 在 141 重做 E18 速度測試。
2. 送 ModelEquip 420（不同 +0x11）→ 讀 CharacterData+0x2a，看量表與角色職業是否跟著變；再送 UpdateClassInfo 126 → PlayerState+0x7e。
3. 送 ACS 41 → 約 2 秒後應有 CT 830；送 ACS 509 → 不應有 830。
4. 對某個管制技能的任務送 419 → 不重登是否解鎖。
5. 用 ActorSetPos 把玩家移入／移出事件範圍 → 分辨 434 與 364。
6. 以 EventPlay 播交付場景與 Warp 場景 0 → 擷圖確認視窗開啟。
需擁有者點擊：確認／取消交付（並看是否送 760）、獎勵選擇、Warp 是／否、陸行鳥選單、套裝切換、取消詠唱。

## 最大未知
1. NpcTrade 物品如何（或是否）送到伺服器，以及 760／836 卡住風險。2. QuestReward r4 的意義。3. 434／364 何者為 WithinRange。4. op 247 的用途。5. 坐騎速度的移動取用處。6. 套裝 opcode。7. 陸行鳥騎乘與驛站解鎖來源。8. 419 是否使技能快取失效。
