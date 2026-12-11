# 以太之光共鳴／城內傳送／藥水食物：靜態分析結果（2026-12-08，未實機）

由離線分析線回報、主線代為存檔。只分析 exe 副本 work/original-client-run/game/ffxiv_dx11.exe、已安裝 TC 表與本機參考；無啟動、輸入、連線。
標記：MS＝靜態量測（exe RVA 或表列）；REF＝Sapphire／Kawari 原始碼（本版未驗證）；INF＝推論；UNK＝未知。
輔助腳本與傾印在本資料夾（_pe.py、callers.py、calls_in.py、ripref.py、cond_calls.py、sheets.py、am_update.asm、ripref_2722d30.txt、ripref_2722a40.txt）。

## 0. 摘要
| 主題 | 結果 | 標記 |
|---|---|---|
| 共鳴詠唱 | ActorControl category 3（EventAction）p1=1、p2=19（EventAction 共鳴）啟動觸碰動畫並開 5 秒讀條 | MS |
| 共鳴結束 | 用戶端自行計時收讀條，不需結束封包；觸碰循環動畫可能不會自己停 | MS／UNK |
| 共鳴位元 | ACS 509 只設位元，不印 LogMessage、不播 VFX | MS |
| 訊息、VFX、「傳送已開放」 | 全由用戶端 Lua 產生（Aetheryte OnNotice notice 0，或碎片 scene 3）；伺服器要送 EventNotice 或播 scene 3 | MS（Lua）／INF（綁定） |
| 城內傳送淡出 | PrepareZoning 的 VFX 欄（用戶端自己的 warp 用 VFX 112 pop_tlep1t0h）；抵達為 ACS 200 帶 VFX 110 | MS／INF |
| 道具詠唱 | Item+0x9d × 1000 ms；藥水與食物為 0，原版就是瞬發 | MS |
| 道具冷卻 | Item+0x90 × 1000 ms，HQ −10%；冷卻組＝Action[ItemAction.Type].CooldownGroup − 1，藥水為 58 | MS |
| 道具動畫 | Action 847 → timeline 85（item_end）；Action 844（食物）→ timeline 87（item_eat） | MS |

## 1. 以太之光共鳴
### exe（MS）
- AC 分派 0xa73d80，跳躍表 0xa811a4；p1 rsp+0x70、p2 rsp+0x78、p3 rbp-0x80、p4 rbp-0x78。AC opcode 921 經 case 0x17c21d9（flag 0）進入；0x80af70 以 flag 1 呼叫（0x80b48e、0x80bd30），目標皆 0xE0000000。
- ACS（522）路徑未完整追到：case 0x17c2234 → 0x807b00 → 0x80aba0；0x807b00 到 0xa73d80 的鏈未追。ACS→分派為 INF（有 ACS 200/203 實機行為支持）。category 3 用 AC 921 或 ACS 522，實機 A1 做 A/B。
- category 3（case 0xa74b61），p1≠0、p2＝EventAction 列：0x891c10 播 start/loop timeline、cast info type 4；本機玩家再呼叫 ActionManager（0x2722d30）的 0x8a54f0：AM+0x24=2、+0x30=0、+0x34=CastTime、+0x38=target，填 CastInfo，設 Condition 0x1e（0x8a5673 呼叫 0xc871c0），開讀條。p1=0 對本機玩家直接返回。
- 詠唱結束：ActionManager.Update 0x8a012f 在 elapsed ≥ total 時清狀態、收讀條，不送封包。
- Condition 0x1e 清除點：0x8a59a9（chunk 0x8a599b–0x8a5a15）、0x8c4951（chunk 0x8c48e3–0x8c49f2），皆無直接 E8 呼叫者，觸發條件 UNK。後備：前端的 Conditions 封包（792）（INF）。
- case 15（0xa7b6f6）：p2 動作類型、p3 id，與 Sapphire 中斷 AC 15 {0x219, 4, 19, 0} 一致。
- ACS 509（0xa4c520）：設 UIState+0x19e88 的共鳴位元並刷新 agent，無 LogMessage。
- EventAction 19 共鳴（表）：圖示 61105；timeline 169/170/171＝aettouch_start／loop／end；CastTime 5。

### 用戶端 Lua（MS，nj4h96 傾印 transport/aetheryte.txt；handler type 5 與此腳本的綁定為 INF，傾印版本與執行 exe 相符未驗證）
- OnScene00000 主選單，回傳 1 返回點、2 收藏、3 安全令牌、4 城內以太之光、5 房屋、6 跨界、7 副本區、8 PS+。
- OnScene00002＝OpenTeleportTown。
- OnScene00003＝碎片共鳴完成：VFX_SYMPATHY_SUCCESS、SharedGroup timeline、LogMessage；參數 ARG_FIRST=0／SECOND=1／LAST=2。
- OnNotice：notice 0＝NOTICE_UNLOCK_AETHERYTE（VFX＋LogMessage；arg==1 另顯示 ScreenImage UNLOCK_TELEPO 與 HowTo）；2 返回點、3 收藏、4 安全令牌、5 PS+。共鳴路徑無 yield。

### Notice 封包（MS）
- opcode 484/271/189/440/982（vtable slot 375–379）共用 case 0x17c2faa → 0xa6d420 → 0xb68b20。
- 內容：+0 u32 handler id、+4 u8 notice、+5 u8 參數數、+8 起 u32 參數。哪個 opcode 對應哪個參數數 UNK；484 是最小候選。

### 參考（REF）
- Sapphire：eventActionStart(ACTION_ATTUNE=0x13)；AC CastStart(3) {1, id, 0x4000004E}，結束 {0, id}；中斷 AC 15 {0x219, 4, id}＋SetRollbackFlag 0x8A；Notice {0, 2 或 1, 1, 0}；同一事件不開選單。
- Kawari：EventAction magic 3 {1, id}，之後開選單（與 Sapphire 不同）。

### 建議順序（INF，由 MS 零件組成）
- 水晶：766 → 721 → category 3 {1, 19}（ACS 522 或 AC 921）→ 伺服器等 5 秒 → ACS 509 → Notice 484 {handler, 0, 首次 count 1 arg 1；否則 count 0} →（可選）category 3 {0, 19} → 177 EventFinish → 792。同一事件不開 scene 0 選單。
- 碎片：同上到 ACS 509，改播 EventPlay scene 3（flags 0x1，參數 [0/1/2, 0]）後結束。
- 取消（詠唱中移動）：AC 15 {0x219, 4, 19, 0}，不送 509。用戶端的取消輸入 UNK。
- 現況（MS）：event_flow.py `_aetheryte_result` 立刻送 ACS 509 → 可選 attune scene → 選單 scene 0（flags 0x2000）；所以無讀條、無 notice，直接出選單。

## 2. 城內以太之光傳送
### exe
- category 207（WarpStart）在 TC 不存在，落到預設 0xa80fc1（MS）。
- PrepareZoning：0xa87e40 → 0x820810（先 0x8206a0 再 0x81dca0）。0x8206a0 在玩家身上播 +6 的 VFX id，並依 +0xb hide 位元組（0/1/2）分支；1、2 的視覺意義 INF。Kawari 一律 hide 0，註記 2 用於復活（REF）。
- 用戶端自己的 warp 0x820890 播 VFX 112（pop_tlep1t0h，傳出）；VFX 110＝pop_tlep1t1h（傳入）；111/113 為 dejo（返回）（MS）。
- ActorSetPos 937：warp type ≠0 且 ≠0x13 時設 WarpInfo（0x2722a40）state 5 與 Condition 45；離開 state 5 未追；CT 201 由 0x81ef5c（函式 0x81ee8e，經 0xa6ed60）送出，可能是出口。
- AC 702（0x820440）＝傳送拒絕：LogMessage 727/912/1320/4000、timeline 164（telepo）或 163（dejon）、還原位置。AC 212 對本機玩家直接返回。
### 參考（REF）
- Sapphire：城內以太之光 warp type 4（TELEPO）＋ WarpStart 207（TC 無）。
- Kawari 同區 warp：PrepareZoning → WARP_DELAY → ActorSetPos {pos, rot, warp_type, arg 2}，無 InitZone；兩封包的 warp type 要一致。
### 現況（MS）
- bridge_front.py `zone_change` 用 `p_prepare_zoning` warp 1、hide 1、fade 1、flags 8、VFX 0，同區也整個 InitZone；抵達 ACS 200 只有 teleport/return 帶 VFX 110（travel_flow.after_finish_steps）。所以沒有出發與抵達 VFX。
### 提案
- 跨區（先做）：PrepareZoning VFX 112、hide 0（A/B 2）、warp type 4（A/B 1、14/15；UNK）→ 約 1 秒 → InitZone → 抵達 ACS 200 {1, 0, 0, 110}，travel_arrival='teleport'。
- 同區（獨立開關，支持最弱）：PrepareZoning → ActorSetPos 937 {pos, rot, 同 warp_type, arg 2}；逾時未收到 CT 201 就退回整個 zone_change。

## 3. 藥水與食物（未標者為 MS）
| Item | ItemAction(+0x8e) | 冷卻(+0x90) | 詠唱(+0x9d) |
|---|---|---|---|
| 4551 | 1 | 25 s | 0 |
| 4552 | 2 | 25 s | 0 |
| 4554 | 4 | 48 s | 0 |
| 4650 | 56 | 0 | 0 |
- ItemAction 列 1–3 Type 847；列 56 Type 844（食物），Data 48／173／1800（狀態 48 進食、附加 173、1800 秒）。
- Action 847：CooldownGroup 59、AnimationEnd timeline 85（item_end）。Action 844：timeline 87（item_eat）、無冷卻組。
- exe：GetSpellIdForAction type 2（0x896f51）Item+0x8e → ItemAction.Type；GetAdjustedCastTime（0x89521f）Item+0x9d × 1000；GetAdjustedRecastTime（0x895bd0）Item+0x90 × 1000、HQ −10%；GetRecastGroup（0x898dad）＝CooldownGroup − 1＝58；ACS 16（0xa75852 → 0x8a6440）{group, elapsed, total}，時間除以 100.0（RVA 0x1fdc0a8），單位 1/100 秒：25 秒藥水＝ACS 16 {58, 0, 2500}（HQ 2250）。
- 現況：`r_item_result` 送 Effect（+0x1c 動畫＝atype、+0x1f kind 2、lock 0.6），不送 ACS 16。
- 未知：原版動畫鎖定值 UNK；用戶端是否自己起算道具冷卻 INF（ACS 16 是保險作法）。

## 4. 修補提案（未套用；各自有開關）
- OF_ATTUNE_CAST：event_packets.py 加 `event_notice(handler, notice, args)`（opcode 484）與常數 EVENTACTION_ATTUNE=19、AC_EVENTACTION=3；event_flow.py `_route_Aetheryte` 送 category 3 {1, 19}、進入 'cast' 等待並設 5 秒計時；新增 `on_attune_cast_done`（ACS 509 → notice 或 scene 3 → finish，不開選單）、`on_attune_cancel`（AC 15，不送 509）；規則端 attune 結果加 `firstTeleport` 與碎片種類；bridge_front.py `_events_apply` 處理 Step.timers；'cast' 期間暫停 0x750 動作佇列與原生 MoveTo（或把 MoveTo 當取消）；`expire` 擴到 'cast'。
- OF_AETHERNET_FX：zone_change 加城內以太之光分支（VFX 112、hide 0、warp type 4），travel_arrival='teleport'；同區 ActorSetPos 路徑另設子開關。
- OF_ITEM_RECAST：r_item_result 的 Effect 之後送 ACS 16 {group−1, 0, 冷卻×100（HQ ×0.9）}；CooldownGroup 為 0（食物 844）時略過。

## 5. 零輸入實機量測計畫
- A1：category 3 {1, 19} 走 ACS 522，再走 AC 921。通過：觸碰動畫＋5 秒讀條；+6 秒回到待機（若仍循環，送 {0, 19} 或結束 timeline 再測）；讀條後用 0x750 排一個動作，收到 473 且無 579 拒絕（Condition 0x1e 已放開）。
- A2：詠唱中注入 AC 15 {0x219, 4, 19, 0}。通過：讀條中斷、動畫停止。
- A3：notice 0 走 484，count 1 arg 1。通過：VFX、LogMessage、UNLOCK_TELEPO 圖。無反應改試 271、189。
- A4：notice count 0。通過：只有 VFX 與 LogMessage。
- A5：碎片 scene 3 參數 [0]、[1]、[2]。
- A6：單送 ACS 509 無 LogMessage。
- A7：水晶與碎片整段流程含 Conditions 放開。
- B1：跨區城內傳送 VFX 112，hide 0 對 2。通過：出發 VFX、抵達 VFX 110。
- B2：同區 ActorSetPos warp type 4。通過：位置移動且收到 CT 201；否則記錄卡在 state 5。
- B3：warp type 1 對 4 對 14/15。
- C1：用 4551，不送與送 ACS 16 {58, 0, 2500}。通過：熱鍵欄與道具選單有 25 秒冷卻；記錄不送時是否也出現。

## 6. 最大未知
1. 觸碰循環動畫（timeline 170）在詠唱後如何停止。
2. Notice 各 opcode 的大小。
3. Condition 0x1e 清除點的觸發。
4. category 3 該走 ACS 522 還是 AC 921。
5. 詠唱中移動時用戶端送什麼。
6. 城內傳送的 warp type 與 hide 值；同區 ActorSetPos 後 CT 201 是否放開 state 5。
7. 道具動畫鎖定值；用戶端是否自行起算道具冷卻。
