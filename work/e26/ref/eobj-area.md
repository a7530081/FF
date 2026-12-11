# eobj-area：事件物件、區域觸發、表情、乙太之光、交付、事件 NPC 顯示條件（2026-12-12）

離線研究。沒有啟動遊戲、伺服器或任何監聽，沒有改 src／tests／data／work/original-client-run。
參考資料夾（下稱 R10）只讀，沒有執行其中任何程式；讀 `.gz` 用 `work/e26/ref/tools/eobj-area_probe.py`。
靜態反組譯用專案自己的 `work/event-re/d.py`（讀唯讀的執行檔複本）。

狀態標籤：**CONFIRMED-local** = 本機 TC 7.3 資料、執行檔或實機紀錄一致；**INFERRED** = 只有線索；**CONTRADICTED** = 本機證據相反。

## 0. 結論

1. **434 是進入範圍、364 是離開範圍，本機靜態已可確定**（R10 沒有這項，是這次交叉查出來的）。TC 執行檔 434 的送出函式把事件類型設為 10，364 的設為 11；本機 Quest 表的範圍監聽列也只用 10 與 11。`event_packets.py` 的問號可以拿掉。實機還沒看過這兩個封包。
2. **Quest 表監聽列的 `QuestUInt8A` 欄就是事件類型**（1 對話、2 表情、5 擊殺、8 對物件用任務道具、10 進入範圍、11 離開範圍、15 進入地區、18 對目標用技能）。本機 481 個任務的分布與 TC 執行檔各送出點的類型常數逐一對上。步驟類型可以直接讀這一欄，不必靠 ToDo 文字的正則。
3. **66728 seq 2 的觸發範圍是 Level 列 4502916（腳本變數 EVENTRANGE0；本機 Level 表：類型 49、Object 5000000、EventId 66728、140 區、半徑 5.0），不是專案現在用的 Level 列 4502966（類型 51、半徑 202，那是地圖標記）**。R10 與本機 `msq-arr.json` 的原始監聽列完全一致，位置與半徑本機都有。
4. **任務物件的 ObjectSpawn 第 2 位元組目前送 1**：`event_flow.py:494`（乙太之光）與 `:511`（任務物件）沒有傳 `targetable`，吃到 `event_packets.py:127` 的預設值 1。若該位元組是「不可選取」（Kawari 的說法；副本路徑在 E24 依此改成 0），這兩處生成的物件點不到。位元組的意義仍是 INFERRED：送 0 之後還沒有人實際點過。
5. **點物件送什麼**：實機只看過點「客戶端自己擺的」NPC 與乙太之光，都是 766，目標是（版面實例編號，類型 1）。客戶端自己擺的任務物件很可能相同，但 `event_flow.py:319-330` 的 `resolve_target` 只查 NPC 表，物件會落到「未處理」。
6. R10 對本主題**沒有** TC 版的 C2S 事件開始封包（766／994／434／364／506）或 ObjectSpawn 的原生證據。它有的是：全球版 Kawari 7.58h1 的結構名稱（只能當形狀線索）、TC EObj 欄位名、Questionable 路線、Quest 監聽列的布林欄、原生 Lua 函式註冊表。

## 1. 事件類型：三方對照（本次最有用的一張表）

| 類型 | Kawari 名稱（全球版，R10 `modules/tw_protocol/source/kawari/core/src/ipc/zone/server/event_start.rs:12-43`） | TC 執行檔送出點（`work/event-re/d.py` 反組譯） | C2S opcode | 本機 Quest 監聽列 `QuestUInt8A`（481 個任務） | 實機 |
|---:|---|---|---:|---|---|
| 1 | Talk | 0xb718ec 選 1（專案已記） | 766 | ENpc 3696、EObj 906、5010000 共 81 | 有（61 筆，4 個紀錄檔） |
| 2 | Emote | 0xb63906 `mov r9b, 2` | 994 | ENpc 29、EObj 5、5010000 共 1 | 沒看過 994 |
| 5 | BattleReward | — | — | BNpcBase 454 | — |
| 8 | EventItem | — | — | EObj 46、ENpc 2、BNpc 1 | — |
| 9 | Drop | — | — | BNpcBase 75 | — |
| 10 | WithinRange | 0xb64605 `mov r9b, 0xa`；0xb64682 佇列項目類型 0xa；同函式 0xb647e1 opcode 0x1b2 | **434** | 5000000 共 90 列 | 沒看過 |
| 11 | OutsideRange | 0xb64b2f、0xb64c8a `mov r9b, 0xb`；0xb64c03、0xb64cf8 佇列類型 0xb；同函式 0xb64f3b opcode 0x16c | **364** | 5000000 共 1 列（66002） | 沒看過 |
| 15 | EnterTerritory | 0xb65754 opcode 0x1fa（沒找到類型常數） | 506 | 5020000 共 31 列 | 有（42 筆，進副本，處理器 0x80030004，內容 `0400038000000000`） |
| 18 | ActionResult | 0xb66245 `mov r9b, 0x12` | 953 | EObj 59、ENpc 6、BNpc 2 | 沒看過 |
| 23 | Say | 0xb66fef `mov r9b, 0x17` | 246 | （ARR 沒有） | 沒看過 |

- 各列的證據強度不同：
  - **434／364：CONFIRMED-local（靜態）**。類型常數寫進佇列項目，同一函式讀回後送出，跳轉也追過（見下）。
  - 994／953／246：函式裡有一處 `mov r9b, N`，沒有逐路徑追到送出點。INFERRED（偏強）。
  - 506：這次沒找到類型常數。15 來自 Kawari 的名稱加上實機「進副本時送、處理器是導演」的用法。INFERRED。
  - 766：專案原本就量過（類型 1）。
- 名稱（WithinRange 等）來自 Kawari 與 R10 `modules/quest_dispatch/data/event_constants.json`（EVENT_WITHIN_RANGE 10、EVENT_OUTSIDE_RANGE 11、EVENT_EMOTE 2、EVENT_EVENT_ITEM 8、EVENT_ACTION_RESULT 18…，Sapphire 系常數），屬參考。本機佐證：10／11 只出現在監聽者 5000000 且條件值是 Level 類型 49 的列；2 出現在表情步驟的 ENpc。
- 特殊監聽者只有三個編號：5000000（類型 10 共 90 列、類型 11 共 1 列，條件類型都是 3）、5010000（類型 1 共 81 列；類型 2 加條件類型 4 共 1 列）、5020000（類型 15 共 31 列）。
- 重跑：`python -I -B work/e26/ref/tools/eobj-area_listeners.py data/original-client/quests 66728`。
- 364 的函式起點不是專案文件寫的 0xb64df4（那是函式中段，前一個位元組是提早返回的 ret），真正起點是 0xb64890（`push r12`）。該函式在 0xb64d79、0xb64d90 跳進 0xb64df4，所以送 364 的區塊確實屬於排入類型 0xb 的那個函式。`docs/original-client-event-packets.md:156` 可以順手更正。
- 兩個函式送出前都從同一個全域佇列項目（0x2728c78，項目 +0x28）讀回類型位元組再呼叫本地的 0xb67ff0；類型是排入時寫的 0xa 或 0xb。
- 封包形狀：Kawari 的 `StartWalkInEvent`／`WalkOutsideEvent`（`.../zone/client/mod.rs:209-214、392-397`）是 `event_arg u32, handler u32, pos 3×f32, pad 4` = 24 位元組，和專案量到的 434／364 相同（形狀 CONFIRMED-local；Kawari 的名稱與 opcode 屬全球版，不採用）。
- `arg` 欄（+0）取自 `[r15+0x1c]`。推測是範圍的 Level 列編號（如 4502916）。INFERRED，要實機看。
- 506 的 8 位元組形狀與 Kawari `EnterTerritoryEvent`（handler u32 + pad 4）相同，實機 42 筆一致：CONFIRMED-local。0x130003／182 那一題仍未量。

## 2. 區域觸發（R2／R11）

| 聲明 | 來源 | 狀態 |
|---|---|---|
| 66728 有 5 個範圍監聽列：監聽者 5000000、條件類型 3、條件值 4502916／18／19／20／21，分別在 seq 2／3／4／5／6 | R10 `modules/quest_execution/data/quest_progress_execution.jsonl.gz`（quest_id 66728 的 raw_listeners slot 1、6、14…）；本機 `data/original-client/quests/msq-arr.json` 的 `listenerParamsRaw` 與 `EVENTRANGE0..4` | **CONFIRMED-local**（逐值相同） |
| 範圍監聽列的事件類型是 10 | 本機同上（`questUInt8A: 10`） | CONFIRMED-local |
| 範圍由客戶端判定並送 434，伺服器不必自己算距離 | 靜態：434 的函式先查處理器再送封包；R10 原生 Lua 註冊有 `IsInEventRange`（0x140c70990）、`EnableEventRange`、`DisableEventRange`（`legacy/r7/protocol/data/native_lua_function_registrations.jsonl.gz`） | INFERRED，要實機 |
| Questionable 路線在 66728 seq 2 沒有任何「到點」步驟，只有兩個換區物件（2001717、2001716） | R10 `objective_gates.jsonl.gz` | INFERRED（與「走到就自動觸發」相容，不是證明） |
| 範圍本身是 Level 列：4502916 = 類型 49、Object 5000000、EventId 66728、140 區 (-459.17, 24.43, -371.37)、半徑 5.0；4502918／19／20／21 同型，半徑 5.6／6.2／7.8／5.5；66002 的 3929588 在 134 區、半徑 9.39 | 本機 Level 表（`work/e26/ref/tools/eobj-area_level.py`） | **CONFIRMED-local**。Level 類型 49 = 事件範圍；`EventId` 欄就是任務編號 |
| 專案把 seq 2 綁在 Level 列 4502966（類型 51，半徑 202） | `data/original-client/quests/definitions-e25d.json`（66728 seq 2 `areaRows`）；`work/e25d/for-A.md:94` | 這是 ToDo 的地圖標記，**不是**觸發範圍。以 4502916（半徑 5）為準；兩者中心相差不到 1 m（高度差 11 m） |

專案可以改的：

- `work/quest-data/build_quest_steps.py:283-286`：enter-area 的判定改成「該 seq 有監聽者 5000000 且 `questUInt8A` = 10」，並把 `conditionValue` 指到的 Level 列（類型 49：區域、座標、半徑）寫進步驟（例如 `areaRange`）。現在的註解把 5000000 叫「敵群假監聽」，不對，它是範圍監聽。
- `work/original-client-run/event_packets.py:153-154`：`'WithinRange?'`、`'OutsideRange?'` 去掉問號，註記改成「類型常數 MEASURED-static，名稱 REFERENCE」。安全網（`event_flow.py:560-570`）回的類型 10／11 本來就對。
- `work/original-client-run/event_flow.py:1178-1183`：434 到達時，若 `handler` 是進行中任務、`arg` 等於該步驟的範圍 Level 列（待實機確認 `arg` 的內容），就送規則端 `quest-op interact`（或新的 `enter-area` op），再照原樣回 EventStart＋EventFinish。這樣 R2 的 IC-QAREA-1（伺服器自己算半徑）可以降為備援。
- 規則端 `QuestRules.Interact` 需要 EObj id（`work/e25d/for-A.md:95`）：改成也接受範圍的 Level 列。
- 伺服器備援（R2 的 IC-QAREA-1）若保留，半徑改用類型 49 那一列的值（5 m 上下），不要用 202。Level 表只有半徑，範圍的實際形狀（圓或方）在版面檔，這次沒查。
- `docs/original-client-event-packets.md:61` 已記 EventFinish 對類型 0xa、結果 0x3c 有特例。回 434 時用哪個結果值要實機試。

要實機量的：帶著 66728 seq 2（或 66002 seq 2，同一範圍同時有 10 與 11 兩列）走進範圍，看 434 的 `arg`、`handler`、座標；走出去看 364。

## 3. 事件物件

### 3a. EObj 表欄位

| 聲明 | 來源 | 狀態 |
|---|---|---|
| TC EObj 20 欄；`Target` 是原始第 14 欄（packed bool 位元 2，位移 18），依位移排序後是第 16 欄 | R10 `legacy/r6/catalog/schema/EObj.json`（fields 的 Target 項）；本機 `素材提取/named_tables/exd/eobj.exh`（probe `exh` 模式：orig 14 = type 27 off 18，排序 16 → orig 14） | **CONFIRMED-local**。與 `bridge_front.py:2506` 的「TC EObj Column16」一致 |
| 欄名 `Data`、`SgbPath`、`PopType`、`Invisibility`、`EyeCollision`、`DirectorControl`、`Target` | 同上（ffxiv-tc-port/EXDSchema，社群命名） | 欄位位置 CONFIRMED-local；語意 INFERRED |
| 專案的 `tools/territory/npcs/schemas_src/EObj.yml` 是全球版 21 欄，`Targetable` 在第 15 欄 | 本機 | 與 TC 20 欄差一欄。任務物件的產生器若用這份 schema 讀 Target 會讀錯欄，要用 TC 的第 16 欄（排序後） |
| 本機 108 個副本物件：PopType 1 且可選取 98 個、PopType 2 不可選取 5 個 | `data/original-client/duties/eobj-gimmicks.json` | 本機統計 |

### 3b. ObjectSpawn 786

| 聲明 | 來源 | 狀態 |
|---|---|---|
| 第 2 位元組是 `not_targetable`（1 = 不可選取） | R10 Kawari `.../zone/server/spawn_object.rs:18-21`（全球版） | INFERRED。本機：E24 批次 8 送 1 時擁有者點不到退出圈（`docs/original-client-play.md:3170`）；改 0 之後沒有擁有者點擊紀錄 |
| 其餘欄位順序（index、kind、hidden、base、entity、layout、handler、owner、bind layout、radius、rotation、fate、event state、args、pos） | 同上 :13-58 | 與 `event_packets.py:126-134` 的位移一致（專案是從 0xa84570 量的）：CONFIRMED-local |
| 786 的分派分支在 0x1417c2402 | R10 `legacy/r4/runtime_protocol/evidence/s2c_dispatch_slots.csv:687` | 專案文件這格是空的（`docs/original-client-event-packets.md:65`），可補。同檔 721 → 0x1417c3085、177 → 0x1417c30ba 與專案量的相同：CONFIRMED-local |
| 786／721／177 不在 19 個要先解混淆的 S2C opcode 裡 | R10 `modules/protocol_predispatch/README.zh-TW.md`（清單 136…985） | INFERRED（專案實機一直明文送這三個且客戶端有反應，相容） |

**可以改的地方（位元組意義仍是 INFERRED）**：`event_packets.py:127` 的參數名叫 `targetable`、預設 1；`docs/original-client-event-packets.md:116` 也把 +2 記成 targetable。若 Kawari 的說法對，1 是「不可選取」，名稱與預設都反了。

- `event_flow.py:511`（任務物件）與 `:494`（乙太之光）沒傳這個參數 → 送 1 → 不可選取。這條路徑預設關（`OF_NPC_EOBJ`、`OF_NPC_AETHERYTE`，`bridge_front.py:792`），所以還沒咬到人，但第 4 包要開它。
- `duty_flow.py:130` 的 `door_object_spawn` 也沒傳。
- 建議：先在 `event_flow.py:511` 明確傳值（依 EObj 表的 Target 欄，可選取送 0）並留開關；等實機點到物件後，再把參數改名 `not_targetable`、預設 0，並同步改文件第 116 行。
- `event_flow.py:511` 另外帶 `event_id=q`（任務編號）。副本那邊 E25 改成處理器 0（讓客戶端用物件自己的 Data）後視窗才出來（`bridge_front.py:2505`）。任務物件的 Data 多半是 0 或別的處理器，帶任務編號是否正確要實機試，兩種都留開關。

### 3c. 點物件時客戶端送什麼

| 觀察 | 來源 | 狀態 |
|---|---|---|
| 點客戶端自己擺的 NPC：766，目標 =（版面實例編號，類型 1），處理器由客戶端選（任務 0x100b7、SwitchTalk 0x1f000b、商店 0x40047…） | `logs/lobby-b-1796655011-play.log` 等 4 檔 61 筆；實例編號對到 `data/original-client/npcs/130.json` 的 5 個 NPC | CONFIRMED-local（專案已知，`event_flow.py:319-322`） |
| 點客戶端自己擺的乙太之光：同樣是 766、類型 1、處理器 0x5xxxx（130 區的 34 號 → 0x50022；140 區的 17 號 → 0x50011） | 同上；實例 0x3f9ac0、0x3c8222 對到 npcs/130.json、140.json 的 aetherytes | CONFIRMED-local。乙太之光不必由伺服器生成 |
| 點伺服器生成的副本物件：沒有任何 766 | e24-dsasexit、e25-dsas25、e25-dsasdir2 三類紀錄檔 766 計數都是 0（那些批次是零輸入） | 未量 |
| 點客戶端自己擺的任務物件 → 766（實例編號，類型 1），處理器 = 任務 | 由上兩列類推；本機 Quest 表 EObj 監聽列 906 個是類型 1 | INFERRED，要實機 |
| 對物件用任務道具（類型 8，46 列）、對物件用技能（類型 18，59 列）、對物件做表情（類型 2，5 列）不是 766 | 本機監聽列分布＋第 1 節 | 類型 CONFIRMED-local；封包（953 對應 18；8 沒找到送出點）INFERRED |

專案可以改的：

- `event_flow.py:319-330` `resolve_target`：類型 1 的編號也查 `table.doc['eobjs']` 的 `instanceId`，回 `('eobj', o)`；`_route_Quest`（:914 起）對 eobj 目標送 `quest-op interact`（規則端已有，`src/Reimagined.OriginalFront/QuestHost.cs:96`）。
- `event_packets.py:51` 的說明「Client-local ENpc: (ENpcBase id, 1)」過時，實機是版面實例編號。
- 「客戶端會不會自己畫任務物件」R10 沒有答案。R10 的 Quest 監聽列有 `VisibleBool`、`CanTargetBool` 等欄（第 6 節），暗示顯示與可選取由客戶端依任務狀態決定，但這只是線索。

## 4. 表情步驟（R4）

| 聲明 | 來源 | 狀態 |
|---|---|---|
| 65886 seq 2：對 1002300、1002301、1002302 做 `/cry` | R10 `objective_gates.jsonl.gz`（3 個 emote_complete，Questionable 路線）；本機 Quest 表同三個 ENpc 的監聽列類型 = 2、seq 2 | 目標與類型 **CONFIRMED-local**；表情是哪一個（cry）來自路線，與專案 playable.json 的 `emoteIds` 要再對一次 |
| 客戶端做表情時送 ClientTrigger 500：`+4` 表情編號，`+0x18` 是目標 u64 | 實機 1 筆（`hex=f4010000 05000000 … b8010000 000000e0 00000000`，無目標時 0xE0000000）；Kawari `client_trigger.rs:790-796`（24 位元組後接目標）形狀相同 | CONFIRMED-local（只有 1 筆，無目標的情況）。`+0x14` 的 0x1b8 意義不明 |
| R10 說 119 的共用建構函式 0xa6ed60 在 `+24..31` 寫 0 | R10 `legacy/r7/protocol/README.zh-TW.md` 第 5 節 | 範圍註記，不算矛盾：實機選目標（CT 3）的 `+0x18` 確實是 0（目標放在 +4／+8），傳送（CT 202）專案也量過走這個函式；表情那筆 `+0x18` 是 0xE0000000，表示表情不走這個函式或另帶目標。R10 的 119 編碼器不涵蓋表情 |
| 對有表情監聽的 NPC 做表情時，客戶端另送 994（目標 u64、處理器 u32、表情 u16） | 靜態：994 的函式類型 = 2；本機監聽列 34 列是類型 2 | INFERRED，沒有實機樣本 |

專案可以改的：

- `bridge_front.py:1926` 把 CT 500 的目標轉成規則端角色編號再送。客戶端自己擺的 NPC 目標會是（版面實例編號，類型 1），`rules_id` 查不到。改成先用 `resolve_target` 換成 ENpcBase，再送 `emote`（`QuestHost.OnEmote` 要 ENpcBase，`work/e25b/for-A.md:164`）。
- `event_flow.py:1178`：994 到達時直接走表情規則（封包自己帶目標、處理器 = 任務、表情編號），比從 CT 500 推目標可靠。兩條都接，先到的算。
- 規則端 emote 步驟的判定可加「該 ENpc 的監聽列類型 = 2」當資料來源。

要實機量的：在 65886 seq 2 對商人 `/cry`，看 (a) 有沒有 994、(b) CT 500 的 `+0x18` 是什麼、(c) 兩者先後。

## 5. 乙太之光共鳴、交付

### 5a. 共鳴

| 聲明 | 來源 | 狀態 |
|---|---|---|
| ActorControlSelf 509 = LearnTeleport {id, unlocked} | R10 Kawari `actor_control.rs:675-681`（全球版） | 與 `event_packets.py` 的 `ACS_LEARN_TELEPORT = 509`、`event_flow.py:1123` 相同。專案註記該類別存在於 TC 的 switch。名稱 INFERRED，行為要看實機畫面 |
| 互動載體是 766（類型 1 的實例編號、處理器 0x5 類） | 實機（第 3c 節） | CONFIRMED-local |
| Questionable 有 146 個 AttuneAetheryte、162 個 AttuneAethernetShard 步驟 | R10 `quest_progress_execution.jsonl.gz`（互動類型統計） | 只能當「哪些任務路線會順路共鳴」的清單，不是任務條件。專案 7 個共鳴任務已另行核對（commit 8faef36） |

R10 對共鳴沒有新的可用事實。

### 5b. 交付（M2）

| 聲明 | 來源 | 狀態 |
|---|---|---|
| `NpcTrade`、`CancelNpcTrade`、`SetNpcTradeItem`、`SetIsOnlyNonStackItemNpcTrade` 是註冊在場景 Lua 的原生函式（0x1416c7480 等，註冊者 0x140b4fa90） | R10 `legacy/r7/protocol/data/native_lua_function_registrations.jsonl.gz` | INFERRED（位址沒有在本機重驗）。意思是交付視窗由場景腳本在客戶端開，不是獨立的開始封包 |
| 場景回傳有一個特殊變體 512：8 個參數 + `+0x28` 起 32 位元組 | R10 `modules/tw_protocol/README.zh-TW.md` 第 6 節；專案 `event_packets.py:141`（MEASURED） | 形狀 CONFIRMED-local。**R10 沒有把 512 和 NpcTrade 連起來**。「交付結果走 512」是我的推測，INFERRED |
| 交付 UI 的回傳值是物品編號（HQ 加 1,000,000），不是選項序號 | R10 `modules/quest_execution/README.zh-TW.md`（講的是獎勵選擇 0x140a08620，不是交付） | 不適用於交付，別混用 |

R10 沒有解決 M2。實機量法不變：開 `OF_QUEST_ALLOW_HANDOVER=1` 做 65839，按「交出」與「取消」各一次，看回來的是一般回傳（710 家族）還是 512，以及 32 位元組區塊的內容。`decode_client` 已經會把 512 的區塊存進 `extra`。

## 6. 事件 NPC 的顯示條件（R10）

| 聲明 | 來源 | 狀態 |
|---|---|---|
| Quest 監聽列每列另有 8 個布林欄與 1 個運算子欄：VisibleBool、ConditionBool、ItemBool、AnnounceBool、BehaviorBool、AcceptBool、QualifiedBool、CanTargetBool、ConditionOperator | R10 `modules/quests/finalize.py:86-89`、`modules/quests/data/listener_raw_field_bindings.jsonl.gz`、`legacy/r6/catalog/schema/Quest.json:834-954`；本機 `tools/territory/npcs/schemas_expanded/Quest.yml:102-119` 有同樣的欄名 | 欄位存在 CONFIRMED-local；語意是社群命名，INFERRED |
| 專案的匯出只留了 8 欄（index、listener、conditionType、conditionValue、actorSpawnSeq、actorDespawnSeq、questUInt8A、behavior） | `work/quest-data/build_quest_steps.py:202-215` | 本機事實。布林欄沒匯出 |
| 66728 的布林值（例如範圍監聽列 visible、condition、qualified 為真） | R10 `quest_progress_execution.jsonl.gz` | **沒有在本機重驗**。專案的全球版 Quest schema 是 1485 欄，TC 是 1525 欄，`local_excel` 套 schema 會失敗；R10 的 `raw_column` 編號和專案讀表工具的欄序也不同，不能直接套 |

專案可以做的：`build_quest_steps.py:211-214` 加匯出這 9 欄（用專案自己能正確讀 TC Quest 表的那條路徑，不要抄 R10 的欄號），再和 R10 的值比一次。比對一致後，`event_flow.py:304-317` 的顯示判斷（現在是「任務可接／進行中／可回報」的自訂規則）才有表內依據可換。R10 那兩個只有 Level 列的 ENpc（1002027、1006676，`work/e25d/for-A.md:69-75`）R10 沒有新資料。

## 7. R10 在本主題不能用的東西

- `legacy/r4/runtime_protocol/evidence/s2c_dispatch_slots.csv` 裡的 434／364／506／994／766 是 **S2C 方向**的槽，和客戶端送的同號封包無關。
- Kawari 的 opcode、`Trade`（玩家交易）、`LOBBY_GAME_VERSION 7500` 都是全球版 7.58h1。只取結構形狀。
- `objective_gates` 的 13,974 個條件是 Questionable 路線（玩家該做什麼），不是封包，也不是伺服器推進規則。它自己也標 `server_transition_proven: false`。
- R10 的事件回覆（`legacy/r5/event_reply`、`legacy/r7/event_receive`）與請求（`legacy/r7/protocol`）講的是 Yield／Return 家族，對事件開始與物件生成沒有內容。
- `modules/quest_dispatch`（`quest_adapter.py:71` 有 onWithinRange／onOutsideRange／onEmote／onEventItem 的對應）是 Sapphire 系腳本的轉接層，只提供回呼名稱與類型常數，沒有 TC 封包證據。
- `ENTITY_INDEX.sqlite`（唯讀開啟）只有 files／entities／relations 三張表，是檔案與實體的索引；查 4502916、WithinRange、EventRange 都沒有列。

## 8. 實機待量清單（依價值排序）

1. 走進 66728 seq 2 或 66002 seq 2 的範圍：434 是否出現，`arg` 是否等於範圍編號；走出是否送 364。
2. 開 `OF_NPC_EOBJ=1` 且第 2 位元組送 0，點任務物件：是否送 766，目標是實體編號（類型 0）。另外不生成，看客戶端會不會自己畫任務物件，點了是否送 766（實例編號，類型 1）。
3. 65886 seq 2 對商人 `/cry`：994 有沒有、CT 500 的目標欄。
4. 65839 交付：回傳是 710 家族還是 512，區塊內容。
5. 副本退出圈：第 2 位元組 0 之後擁有者實際點一次，看 766。
6. 對物件用任務道具（類型 8）的送出封包：這次沒找到送出點。

## 9. 這次留下的工具

- `work/e26/ref/tools/eobj-area_probe.py`：讀 R10 的 `.jsonl.gz`／sqlite（唯讀）與本機 `.exh` 欄位表。
- `work/e26/ref/tools/eobj-area_listeners.py`：本機 Quest 監聽列依監聽者類別 × 事件類型 × 條件類型統計。
- `work/e26/ref/tools/eobj-area_level.py`：用專案的讀表工具讀指定的本機 Level 列。
