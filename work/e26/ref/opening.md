# 開場流程：R10 參考資料夾對照（topic: opening）

日期：2026-12-12。唯讀比對；沒有啟動遊戲、伺服器或任何監聽程式，沒有執行、匯入或複製參考資料夾內的程式。
參考根目錄（以下簡稱 R10）：`D:/Download/FINAL FANTASY XIV TC/FFXIV_TW73_R10_2026-12-10`。
輔助腳本（只讀 gz/json）：`work/e26/ref/tools/opening_dump.py`、`opening_vm.py`、`opening_vm2.py`、`opening_diff.py`、`opening_route.py`。

標記：**CONFIRMED-local**＝本機 TC 7.3 資料或專案紀錄與參考一致；**INFERRED**＝只有參考或外版來源，當線索；**CONTRADICTED**＝與本機量到的不符。
「實機」一律指擁有者在原版用戶端操作後的紀錄。用 `opening_logscan.py` 掃過 `work/original-client-run/logs` 與 `work/e26` 共 2,396 個文字紀錄檔（對照字串 `EventPlay` 75 檔、`InitZone` 631 檔有命中，掃描有效）：

- `evopen`、`0x13000[123]`／`124518[567]`、`OPENING start|select|exit|territory`、`territory 181|182|183`、`WithinRange?`／`OutsideRange?`：**0 檔**。開場 handler、開場區進場、範圍事件都**沒有實機證據**。
- `DIRECTOR intro: client EnterTerritory 0x80030004`：30 檔；`kind EnterTerritory? type 15`：12 檔。台版用戶端會為**副本導演**送 506，且專案回的 EventStart 類型 15 已在實機用過。這只證明 506 的解碼與類型 15 這條路存在，不證明開場 handler 會走同一條。
- 注意：Grep 工具會略過 `.gitignore:241` 的 `**/logs/`，對這個資料夾查不到東西，不能用它下「沒有紀錄」的結論。

## 1. 結論摘要

1. R10 對開場最有用的是兩份「以台版 build 2026.11.05 的原始 Lua 位元碼跑出來的」資料：`opening_parameter_bindings.json` 與 `opening_scene_vm_native_constants.jsonl.gz`。兩者與專案自己的解碼（`data/story/opening/*.json`）**逐項一致**（71 個定義 71 個相同），可當第二來源；但它們沒有比專案多出伺服器端的事實。
2. 交叉比對時發現三處 **`docs/opening-flow.md` 與專案自己的資料不一致**（R10 與資料同一邊），見第 3 節。
3. 交叉比對時在**本機任務腳本定義**找到離開開場區的目的地：66104／66105／66106 有 `TERRITORYTYPE0=130`、`POPRANGE0=4110794`；65621／65659／65660 有 `TERRITORYTYPE0=132`、`POPRANGE0=2280858`；場景編號 `SEQ_0_ACTOR0_LQ=50`。這比目前「換到主城同一座標」的推論更有依據，也與 R10 內 Sapphire 的流程（場景 0 → 場景 50 → 換區）相符。見第 4 節。
4. R10 的伺服器行為來源是 Sapphire（自述 Global 3.3）與 Kawari（全球版 7.58h1），**不是台版**。封包欄位、旗標、場景參數只能當線索。InitZone 在 R10 沒有任何台版證據。
5. `modules/host_integration` 的示範是合成的 32 步，角色用 `local_post_opening_fixture`（`tests/test_host.py:171,208`），直接跳過開場；`modules/quest_execution` 對這幾個任務只有「需要 sequence dispatch／scene 參數」的待辦清單。兩者對開場沒有可用內容。

## 2. 可用項目對照表

| # | 參考說法 | 參考出處 | 本機核對 | 狀態 |
|---|---|---|---|---|
| A1 | Opening 表列號：1245185＝OpeningLimsaLominsa（首任務 65643）、1245186＝OpeningGridania（65575）、1245187＝OpeningUldah（66130）；即 0x130001／2／3 | `modules/quest_dispatch/data/opening_parameter_bindings.json` rows[0..2] | `data/story/opening/{limsa,gridania,uldah}.json` 的 `openingRow`／`openingLabel`／`firstQuest` 完全相同（`opening_diff.py`）。 | CONFIRMED-local |
| A2 | 三城 Opening 定義值（ERANGE／POS／ENPC／NCUT／BGM） | 同上，`parameter_bindings` | 利姆薩 30／30、格里達尼亞 20／20、烏爾達哈 21／21 相同，無多無少。 | CONFIRMED-local |
| A3 | 場景 0：兩個分支都播 4 段過場。一般：2 → 城市 1 → 城市 2 → 城市 3；`IsWarriorOfLight()` 為真：2 → 147 → 光之戰士版 2 → 城市 3。烏爾達哈 2,186,139,187／2,147,145,187；格里達尼亞 2,3,53,226／2,147,146,226；利姆薩 2,200,132,201／2,147,138,201 | `opening_scene_vm_native_constants.jsonl.gz` L48–L53（烏）、L26–L31（格）、L1–L6（利） | `data/story/opening/*.json` `openingScenes.OnScene00000` 的 PlayCutScene 順序與條件相同（NCUT_LIGHT_ALL 兩個分支都有，NCUT_*_3 兩個分支都有）。 | CONFIRMED-local（與 docs 不一致，見 3.1） |
| A4 | 場景 0 與場景 40 先跑 `onLogin(序列)`：序列 ≤1 啟用「第一任務前」的範圍，否則停用；永遠啟用常駐範圍與教學範圍。場景 30 只做停用（＝`onQuestAccepted`） | 同上 L48–L69；序列常數 `OPENING_SEQ_0/1/2 = 0/1/2`：`native_lua_constants.jsonl.gz` 第 403–405 列（台版 exe 註冊點 0x1418d940e 等） | 本機 `openingHooks.onLogin`／`onQuestAccepted` 結構相同（條件 `p2 <= OPENING_SEQ_1`）。常數數值本機解碼只有名稱沒有數字。 | 呼叫順序 CONFIRMED-local；數值 0／1／2 INFERRED（可靜態複核）；**伺服器實際放進場景參數的值仍未知** |
| A5 | 「第一任務前」的範圍種類三城不同：烏爾達哈、利姆薩用事件類型 11（離開範圍，圓心在出生點旁）；格里達尼亞用類型 10（進入範圍，兩個出口） | 同上：烏 `EnableEventRange(11, 4101587)`、利 `(11, 4101785)`、格 `(10, 2351918, 2351919)` | 本機 hooks：烏、利是 `EVENT_OUTSIDE_RANGE`＋`OUTSIDE_RANGES_SEQ_1`，格是 `EVENT_WITHIN_RANGE`＋`WITHIN_RANGES_SEQ_1`。類型數字 10／11 與 `work/original-client-run/event_packets.py:33` 相同。 | CONFIRMED-local（與 docs 不一致，見 3.2） |
| A6 | 場景 10 的參數是「觸發的範圍編號」；場景 20 沒有參數。場景 10 對教學範圍只做 `EndEventRollback`，對常駐範圍是 NPC 說話＋走回 | 同上 L57–L63 | 本機 `OnScene00010` 以範圍編號分支，內容相同。 | 內容 CONFIRMED-local；「參數由伺服器帶範圍編號」INFERRED |
| A7 | 場景 1 的操作模式選擇：`GetSelectControlModeType()` 為 0 不問；1 或 2 顯示選單並呼叫 `SetPadMode(true/false)` | 同上 L54–L56 | `data/story/scenes/system/opening_opening.json` 的 `SelectControlMode` 有相同的 `SetPadMode` 分支。 | CONFIRMED-local（docs 寫「未知」，見 3.3） |
| A8 | 開場事件以 EventStart 類型 15（EnterTerritory）、handler 0x130003、flags 0、arg 182 開始；隨後 EventPlay 場景 0，旗標合計 0x004BAC05，參數 [0] | Kawari 測試：`modules/tw_protocol/source/kawari/core/src/ipc/zone/server/event_start.rs:32,95-98`、`event_scene.rs:151-166` | 專案已記在 `docs/claude/handbook.md:1231-1238` 與 `work/original-client-run/test_event_packets.py:97,108`；測試輔助 `travel evopen` 在 `bridge_front.py:1598-1611`。沒有實機紀錄。 | INFERRED（全球版擷取；R10 沒有新增內容） |
| A9 | 用戶端先送「進入區域事件」：`EnterTerritoryEvent { handler_id u32, 4 位元組空白 }`＝8 位元組 | `.../ipc/zone/client/mod.rs:398-401` | `event_packets.py:155` 把 506 記為 `EnterTerritory?` 8 位元組。副本導演走同一條路（`bridge_front.py:2848-2874`），實機紀錄有 30 檔收到 `client EnterTerritory 0x80030004`（例：`e24-dsas6-1796773382-stdout.log`）。開場 handler 沒有紀錄。 | 506＝進入區域事件：CONFIRMED-local（副本導演）；「用戶端會不會為 0x13000x 送」INFERRED，要實機 |
| A10 | 最終場景回傳 opcode：≤2 個值 710、≤4 個值 486、≤8 個值 702…；本體 `<IHBB>`＋u32 陣列 | `modules/tw_protocol/README.zh-TW.md:120-134` | `bridge_front.py:1632-1634` 與 `docs/original-client-event-packets.md:355` 用同一組 710（16 位元組）／486（24 位元組）與 `<IHBB>`。 | CONFIRMED-local（710／486 與專案程式一致；本次沒有另外去翻實機封包）；其餘長度未用到 |
| A11 | 第一任務接受後把開場序列設為 2；格里達尼亞在場景 2 回來後以巢狀事件啟動 0x130002 並播場景 30（0x1E） | Sapphire：`modules/quest_dispatch/source/sapphire/src/scripts/quest/mainquest/gridania/ManFst001.cpp:47,71-72`、`uldah/ManWil001.cpp:89`、`limsa/ManSea001.cpp:137`；`data/cross_namespace_opening_dispatch.json` | 本機三城都有 `OnScene00030`（只呼叫 `onQuestAccepted`）。這份 Sapphire 只有格里達尼亞有巢狀場景 30，烏爾達哈與利姆薩只改序列。 | INFERRED（3.3 版腳本；場景 30 存在是 CONFIRMED-local） |
| A12 | 第二任務：場景 0（詢問）回傳 1 → 場景 50（旗標 FADE_OUT｜CONDITION_CUTSCENE｜HIDE_UI＝0xC02）→ 回來後設序列 1、UI8CH＝1（拿到關鍵物品）、換到 130／132 | Sapphire：`uldah/ManWil002.cpp:130-134,254-266`、`gridania/ManFst002.cpp:91-94,150-162`（`TERRITORYTYPE0 = 132` 在 :65，`SEQ_0_ACTOR0_LQ = 50` 在 :56） | 本機 `data/story/scenes/66104.json`／`65621.json`：場景 50 存在且內含 `QuestAccepted`，結尾 FadeOut；defines 有 `SEQ_0_ACTOR0_LQ=50`、`TERRITORYTYPE0=130／132`、`POPRANGE0=4110794／2280858`。 | 場景 50 與目的地區域 CONFIRMED-local；旗標 0xC02、UI8CH、時機 INFERRED |
| A13 | 利姆薩第二任務：場景 0 → 場景 1（0xC02）→ 序列 1；**沒有換區** | `limsa/ManSea002.cpp:122-143` | 本機 65644／65645 的 defines **沒有** `TERRITORYTYPE0`／`POPRANGE0`；`QuestAccepted` 在場景 1。發任務的巴德龍在 181、收任務的在 128（playable.json）。 | 參考對利姆薩離開開場區**沒有任何支持**；怎麼到 128 仍是 OPEN |
| A14 | 利姆薩第一任務的電梯：對 1002732 交談（場景 5）選「是」→ UI8AL＝1、BitFlag8(1)、結束事件、在 181 內移到 (9, 40, 14)；`Poprange0 = 4127803`；序列 255 再交談是場景 13，同樣移動；交任務是巴德龍場景 11＋12 | `limsa/ManSea001.cpp:158,229` 與常數區（`Poprange0`、`OpeningEventHandler = 1245185` 在 :47） | 本機 `data/story/scenes/65643.json` defines：`POPRANGE0=4127803`、`TERRITORYTYPE0=181`；`state/conversion-cache/territories/s1t1/scene/markers.json` 的 PopRange 4127803（層 EVT_OP_ONLY_ENPC）在 (10.23, 40.00, 14.46)。 | 目的點 CONFIRMED-local；場景編號與旗標 INFERRED（供 `work/codex/takeover/scene-order-65643.md` 當線索） |
| A15 | InitZone 結構（Kawari `ZoneInit`）：territory @2、instance @4、CFC @6、pop_range @0xC、weather @0x10、flags @0x12、位置在節慶陣列之後；`INITIAL_LOGIN = 0x001` | `.../ipc/zone/server/zone_init.rs:19,52-100` | 專案量到的台版是 112 位元組、位置 @0x50、0x15–0x18 是混淆模式與種子（`data/original-client/opcodes-tc-7.3.json:16-21`、`zone_c.py:84-91`、`travel_packets.py:235-245`）。Kawari 這份有 8 格節慶；R10 沒有附 `FestivalId` 的定義，假設它是 u16 時算出 136 位元組、位置 @0x68，改成 5 格才剛好 112／0x50（推算，非量測）。前 0x14 的欄位位置兩邊相同。登入旗標專案用 0x0002（`zone_c.py:69`）。 | 前段欄位位置一致；總長、位置偏移、0x15 的意義 **CONTRADICTED（版本差異）**，以專案量到的為準 |
| A16 | 事件 handler 種類 Opening＝0x13；腳本名取自 Opening 表 | Sapphire `src/world/Event/EventHandler.h:96`、`Manager/EventMgr.cpp:71-76` | 與 A1 的列號高 16 位一致。 | CONFIRMED-local（由列號推得） |
| A17 | PrepareZoning：LogMessage u32、區域 u16、VFX u16、載入畫面 VFX u16、warp 種類 u8、隱藏 u8、淡出長度 u8、旗標 u8、2 位元組空白。註解：warp 種類要和 ActorSetPos 一致，否則進入區域事件會失敗 | Kawari `.../ipc/zone/server/prepare_zoning.rs:68-90`（註解在 :80） | `travel_packets.py:221-226` 量到的 474（16 位元組）欄位順序與大小完全相同。 | 版面 CONFIRMED-local；「warp 種類不一致會讓進入區域事件失敗」INFERRED（L1 沒收到 506 時先查這裡） |
| A18 | 用戶端的範圍封包有兩種，本體都是 arg u32＋handler u32＋位置 3×f32＋4 位元組空白＝24 位元組（`StartWalkInEvent`、`WalkOutsideEvent`） | Kawari `.../ipc/zone/client/mod.rs:209-214,392-397` | `event_packets.py:153-154`：434 `WithinRange?`、364 `OutsideRange?` 都是 24 位元組；`test_event_flow.py:764` 用同樣的 `<II3f>`＋4。實機紀錄 0 檔。 | 長度與欄位 INFERRED 一致；opcode 與 arg 的意義要實機 |

## 3. `docs/opening-flow.md` 與專案自己資料不一致的三處

這三處不需要參考資料就能從 `data/story/opening/*.json` 看出來；R10 的 VM 軌跡是第二來源。

1. **過場段數（:33、:41、:52）。** 文件寫「三段過場」，並寫只有重練角色才播 `NCUT_LIGHT_ALL`。資料是：兩個分支都先播 `NCUT_LIGHT_ALL`（2，manfst00000），一般角色接城市 1、2、3，共 4 段；`IsWarriorOfLight()` 為真時是 2 → `NCUT_LIGHT_*_1` → `NCUT_LIGHT_*_2` → 城市 3，也是 4 段。
2. **第一任務前的範圍（:44、:54）。** 文件寫「進入」`ERANGE_SEQ_1_CLOSED_1` 會被叫回。烏爾達哈與利姆薩是「離開範圍」事件（類型 11），圓心在出生點旁（烏爾達哈半徑 7.18），走出去才觸發場景 20；只有格里達尼亞是「進入範圍」（類型 10，兩個出口）。
   - 對出生點的含意：烏爾達哈、利姆薩的出生點必須在這個圓內。專案目前用的 `POS_SEQ_1_CLOSED_RETURN_1` 在圓內（烏爾達哈距圓心約 1 公尺），沒有問題；備案 PopRange 4101669（42.70, 4, -149.34）距圓心約 2.5 公尺，也在圓內。
3. **操作模式選擇的效果（:42、:63）。** 文件寫未知。共用腳本 `opening_opening.json` 的 `SelectControlMode` 會呼叫 `SetPadMode(true/false)`，是用戶端本機設定，不需要伺服器處理回傳值。

## 4. 離開開場區：比現行規則更有依據的做法

現況（只有工程檢查）：`Program.cs:726-727` 在 quest-op accept 成功後立刻呼叫 `OpeningExitOnAccept`（`Program.cs:2365-2375`），以玩家當下的座標到主城。`playable.json` 內 66104／65621 的接受步驟只有場景 0，場景 50 不在播放計畫裡。

本機資料加上參考線索指出的順序：

| 步驟 | 烏爾達哈 66104／5／6 | 格里達尼亞 65621／65659／65660 | 依據 |
|---|---|---|---|
| 詢問 | 場景 0 | 場景 0 | 本機 `QuestOffer` 在場景 0 |
| 接受後的對話 | 場景 50（含 `QuestAccepted`，結尾 FadeOut） | 場景 50 | 本機 scenes；define `SEQ_0_ACTOR0_LQ=50`；Sapphire 同序 |
| 換區 | 130，PopRange 4110794（22.20, 7.00, -82.88，層 QST_ENPC_001，距莫莫蒂約 4 公尺） | 132，PopRange 2280858（28.85, -8.00, 115.08，層 LVD_zone_01，距繆恩約 5 公尺） | 本機 defines `TERRITORYTYPE0`／`POPRANGE0`；位置取自 `state/conversion-cache/territories/{w1t1,f1t1}/scene/markers.json` |

標記：目的地區域與 PopRange 編號是 CONFIRMED-local（資料存在）；「伺服器在場景 50 回來後用這個 PopRange 換區」是 INFERRED。理由：

- `POPRANGE0`／`TERRITORYTYPE0` 在 `data/story/scenes/66104.json`、`65621.json`、`65643.json` 都只出現在 defines，沒有任何場景步驟引用，所以是留給伺服器用的常數。
- 同一對常數在 65643 的用法有旁證（A14）：Sapphire 把玩家移到 181 內的 (9, 40, 14)，本機 `POPRANGE0=4127803` 的位置是 (10.23, 40.00, 14.46)，`TERRITORYTYPE0=181`。
- Sapphire 這一版的第二任務只指定區域（130／132），沒有用 PopRange。

可以改的地方（都在 `OF_OPENING=1` 開關後面）：

1. `data/original-client/quests/playable.json` 的產生器：66104／66105／66106、65621／65659／65660 的接受步驟補上場景 50（緊接場景 0，`accepted` 標在場景 50 而不是場景 0）。目前場景 50 被對應成序列 1 的對話，所以接受時只播場景 0（`work/e26/review/result.json` territory 調查已指出，並把「要不要在換區前串場景 50」列為 OPEN；本檔的 defines 與 Sapphire 線索支持要串）。
2. `src/Reimagined.OriginalFront/Program.cs:726-727`：換區改在「接受互動的最後一個場景回傳之後」觸發，而不是 quest-op accept 當下。第 1 點與這一點**兩個都要**：前端是在「詢問場景」回傳 1 時就送 quest-op accept（`work/original-client-run/scene_flow.py:204-208`，角色 `offer`），不是在標了 `accepted` 的場景；所以只補場景 50 的話，規則端會在場景 0 回來時就送出換區，與場景 50 的 EventPlay 撞在一起。做法二選一：規則端收到 accept 先記下「待離開」，等前端回報該互動結束（EventFinish 之後）再 `ArriveTravel`；或前端在 SceneRun 結束時另送一則訊息。
3. `src/Reimagined.OriginalFront/Program.cs:2372-2373` 與 `OpeningData.cs:49-60`：到達點改讀任務 defines 的 `TERRITORYTYPE0`＋`POPRANGE0`（查 markers 的 PopRange 位置與朝向），沒有這兩個定義時才退回「同一座標」。這仍然不用寫死任務編號。
4. 換區的 InitZone 可以把 PopRange 編號放在 @0xC（`travel_packets.py:235-245` 已支援 `pop_range`；`travel_flow.py:93-101`）。是否必要要實機量。
5. 場景 50 的旗標：參考是 0xC02（淡出＋過場狀態＋隱藏介面），專案過場旗標候選是 `OF_QUEST_CUTSCENE_FLAGS`（0／0xC01）。列為實機比較項，不直接採用。
6. 利姆薩 65644／65645：沒有 `TERRITORYTYPE0`／`POPRANGE0`，參考的 Sapphire 也沒有換區。現行「發任務者在開場區、收任務者在主城」的推導對利姆薩是唯一依據，維持 INFERRED，並在 `work/e26/opening-live-steps.md` 標明利姆薩的離開方式未知。

## 5. 開場 handler（0x13000x）若要接上，必須整組一起

依本機腳本（A4–A6）與參考線索（A8、A9、A11），一次要做齊，否則「第一任務前」的範圍會一直開著把玩家拉回去：

1. 進區：用戶端送進入區域事件（台版疑為 506，8 位元組）→ 伺服器回 EventStart（類型 15，handler＝該城列號，arg＝區域編號）＋EventPlay。
   - 還沒看過開場（序列 0）：場景 0，參數 [序列]；回來後播場景 1（Sapphire 旗標 0x2001，Kawari 直接播），再結束事件。
   - 已看過（重登）：場景 40，參數 [序列]，回來即結束。
2. 第一任務接受：序列改為 2，並播開場 handler 的場景 30（巢狀事件，類型 7）或等下次進區由場景 40 停用。Sapphire 只有格里達尼亞有巢狀場景 30；烏爾達哈與利姆薩是否需要，要實機看接受後走出圓圈會不會被拉回。
3. 範圍事件：用戶端走出／走進範圍會送「離開範圍／進入範圍」封包（專案已解 434＝進入範圍、364＝離開範圍，各 24 位元組，都標 INFERRED，`event_packets.py:153-154`；長度與 Kawari `WalkOutsideEvent` 的 u32＋handler＋位置＋4 位元組空白相同）。離開「第一任務前」範圍 → 場景 20；進入常駐範圍 → 場景 10，參數 [範圍編號]。教學範圍（HOWTO）由用戶端 `OnPreWithinRange` 自己處理並回傳 false，伺服器應該不會收到。
4. 序列要存檔（0：沒看過開場；1：看過、未接第一任務；2：已接）。Kawari 不存、用推算；專案有任務紀錄，可由「是否持有或完成第一任務」推 2，另存一個「看過開場」旗標分 0／1。

可以放的位置：`work/original-client-run/event_flow.py` 新增 Opening handler 類別（比照 `bridge_front.py:2848-2874` 的副本導演 EnterTerritory 處理）；規則端在 `Program.cs` 的 `OpeningSelect`（:2335）旁存序列。`event_packets.py:155` 的 506 仍是 INFERRED，接之前要先有一筆實機封包。

## 6. InitZone（開場區）

R10 沒有台版的 InitZone 證據（`modules/tw_protocol/patches/tw73.rs` 只有四個任務 opcode）。Kawari 的 `ZoneInit` 是全球版 7.58 的 136 位元組版本，與專案量到的台版 112 位元組不同（A15）。**不建議依參考改任何 InitZone 欄位。**

可記下的線索（都要實機或靜態複核）：

- 開場區進場不需要特殊旗標：Kawari 的旗標清單裡沒有「開場」專用位元；開場是由用戶端依區域用途（TerritoryIntendedUse 6）自己送進入區域事件。INFERRED。
- Kawari 註解寫新角色的位置要在送 InitZone 之前就設好（`docs/claude/handbook.md:1234` 已記）；專案的 `OpeningSelect` 在 select 時就存位置，順序相符。
- 登入旗標：Kawari `INITIAL_LOGIN = 0x001`，專案 `INITZONE_FLAG_LOGIN = 0x0002`（`zone_c.py:69`）。專案值有實機使用紀錄，這裡只列為「可再靜態複核一次」的問題，不是修正建議。
- PopRange @0xC：兩邊位置一致，可用於第 4 節的到達點。

## 7. 仍須實機量的項目

| # | 要量什麼 | 怎麼量（擁有者操作） |
|---|---|---|
| L1 | 以 182／183／181 進場時，用戶端會不會送 506，handler 是不是 0x130003／2／1 | `OF_OPENING=1` 新角色進場，看 lobby-b 紀錄的用戶端封包 |
| L2 | EventStart 類型 15＋EventPlay 場景 0（旗標 0x004BAC05、參數 [0]）台版用戶端是否接受並播 4 段過場 | 先用測試輔助 `travel evopen 0x130003 0 0x4BAC05`，再接正式流程 |
| L3 | 場景 0 回傳的值、場景 1 需要的旗標、場景 1 結束後能否操作 | 同上，看 710／486 回傳 |
| L4 | 走出烏爾達哈圓圈（半徑 7.18）時用戶端送的封包（預期 364）與內容；場景 20 能否把角色走回去 | 需要 L2 先成功（範圍由場景 0／40 啟用） |
| L5 | 第二任務場景 50 的旗標（0、0xC01、0xC02）與換區時機；到 PopRange 4110794／2280858 後畫面是否正常淡入 | 需要 `attune` 能力先開（`opening-live-steps.md` 第 1 節的已知限制） |
| L6 | 利姆薩怎麼從 181 到 128（接受後換區？電梯？） | 沒有資料；先讓 65643 可玩再看 |
| L7 | 65643 電梯：場景 5 選「是」後移到 PopRange 4127803 是否就是原版行為 | 需要場景順序先定 |
| L8 | `OPENING_SEQ_*` 數值 0／1／2 | 可在本機 exe 靜態複核（R10 給的字串位址 0x142233ba8 附近），不必實機 |

## 8. 沒有用到或不採用的部分

- `modules/host_integration`：合成示範，跳過開場。
- `modules/quest_execution`：對 66104／65643 等只列出「還缺場景編號、旗標、參數」，沒有答案；路線步驟來自 Questionable（玩家端自動化外掛），不是伺服器行為。
- R10 內的交接文件、下一步指示、可執行程式與修補檔：依規定未採用、未執行。
- Sapphire 的場景旗標與任務變數寫法（UI8AL、BitFlag8、UI8CH）：3.3 版，只當線索；台版任務槽位格式以專案量到的為準。
