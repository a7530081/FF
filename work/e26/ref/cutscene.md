# 過場動畫：參考包（R10）對照結果

日期 2026-12-12。只讀參考包，沒有執行、匯入或複製其中任何程式；沒有開遊戲、沒有連線。
工具（自寫，唯讀）：`work/e26/ref/tools/cutscene_sceneflags_peek.py`、`cutscene_sceneflags_peek2.py`、`cutscene_ref_peek.py`、`cutscene_ref_irflags.py`。
參考包根目錄以下寫成 `R/`（= `D:/Download/FINAL FANTASY XIV TC/FFXIV_TW73_R10_2026-12-10`）。

標籤：**CONFIRMED-local** = 本專案的執行檔副本、表格或實機記錄一致；**INFERRED** = 只是線索；**CONTRADICTED** = 與本機證據不符。

## 0. 結論

1. 參考包對「任務過場要送什麼旗標、等多久、0x35 怎麼處理」沒有直接答案。它的過場模組（`R/legacy/r7/cutscene`）只涵蓋副本導演（InstanceContentDirector），不是任務場景。
2. 最有用的收穫是間接的：照它指出的位置，我從專案自己的執行檔副本（SHA 與參考包相同）讀出全部 `SCENE_FLAGS_*` 數值。專案原本標成「REFERENCE Kawari」的旗標值，現在是本機靜態量測。
3. 參考包收錄的 Sapphire 任務腳本裡，過場場景 272 處有 250 處用 `FADE_OUT|CONDITION_CUTSCENE|HIDE_UI` = **0xC02**，不是專案候選的 0xC01。`event_flow.cutscene_flags()` 目前只准 0 或 0xC01，M1 實驗組應該放寬。
4. 副本過場開始時用戶端會送 ClientTrigger 808（p2=0x40000001、p3=過場編號）。參考包的說法與專案既有 6 次以上實機記錄逐位元組相同，它代表導演 Lua 走到 OnStartCutscene；參考包說單段過場被跳過時也會送，所以不能單獨當成「畫面真的播了」的證明。
5. 跳過過場時，EventReturn 的 status 與 count 和看完時相同（都是 0、0；跳過只有 1 個樣本）。伺服器照一般回傳處理即可。
6. 回傳 opcode 表、狀態位元組位置、65886 回傳個數，參考包與專案一致；專案在 quest 尾巴兩個 dword 與非零 status 的處理上比參考包完整，不需採用它的解碼器。

7. 「過場中不能動」的機制專案自己已有靜態結論：EventPlay 旗標 0x400 讓用戶端自己設 condition 35，EventFinish 一律清掉。參考包沒有新增內容。風險在專案這邊：792 會覆寫全部伺服器條件，而保留遮罩沒有 condition 35 的位元。
8. Sapphire 把過場旗標也用在沒有 PlayCutScene 的場景（66130 scene 1、65643 scene 1）；專案只對 `isCutscene` 場景套旗標與世界暫停，可能涵蓋不足（線索）。

## 1. 專案目前的狀態（對照基準）

| 項目 | 現況 | 位置 |
|---|---|---|
| 任務過場旗標 | 預設 0；`OF_QUEST_CUTSCENE_FLAGS` 只接受 0 或 0xC01（OPEN，M1 未量到） | `work/original-client-run/event_flow.py:548-552`、`scene_flow.py:46-48,155` |
| 旗標值來源 | `SCENE_FLAGS` 5 個值，標 REFERENCE Kawari | `event_packets.py:36-38` |
| 回傳等待 | 過場場景 150 s 記 watchdog，1800 s 硬上限才 EventFinish | `event_flow.py:541-545,715-731` |
| 非零 status | 直接結束事件（result 0）、不進規則、不播下一場景 | `event_flow.py:774-781` |
| 世界暫停 | 過場場景送規則 `scene on/off` | `bridge_front.py:837-850,2784-2792` |
| 副本開場 | 導演 scene 1、flags 0xC53A401（REF Kawari），等用戶端回傳才 EventFinish | `bridge_front.py:2450,2862-2881` |
| 副本過場 175／176 | 不播，只記錄 | `bridge_front.py:2657-2658` |
| M1 實機 | e16-m1 無法判定：存檔沒有進行中的 66130，場景 71／108 ms 就結束 | `docs/original-client-play.md:1862` |

## 2. 逐項對照

| # | 參考包說法（檔案:行） | 本機核對 | 結果 |
|---|---|---|---|
| A | C2S 場景回傳 8＋1 個變體：710/486/702/921/522/791/589/872，extra 512；body `<IHBB>` = event、scene、Lua status、count（`R/modules/tw_protocol/README.zh-TW.md:120-135`；`R/legacy/r4/runtime_protocol/README.zh-TW.md:66-80`） | `event_packets.py:139-141,196-203` 完全相同；實機記錄 `04000380 0100 00 00`（op 710） | CONFIRMED-local（專案早已有） |
| B | 正常結束 status = 0；非零走錯誤／取消（同上 :135,166-167） | 專案 quest-wire P2（`work/lane-wf/quest-wire/verified.md:43-47`）：status = handler+0x94；0x35 = framework+0x3c50 非零 | CONFIRMED-local；參考包沒有列任何非零碼的意義 |
| C | 65886：scene 0 回 1 個值、scene 13 回 1 個、scene 14 回 2 個（`R/modules/quest_execution/data/native_scene_contracts_65886.json`） | 專案實機：接受 = count 3 `[1,f,f]`、報酬 = count 4（Lua 個數＋2 個 quest 尾巴，`verified.md:105,114`） | CONFIRMED-local（個數相符）；參考包的解碼器沒有尾巴概念，照用會把尾巴當參數 |
| D | EventPlay：502/221/647/588/764/349/626/946；+0 物件 u64、+8 event、+12 scene u16、+16 flags u64、+24 count、+28 參數（`R/legacy/r4/action_native/README.zh-TW.md:41-43`） | `event_packets.py:58-59,82-93` 相同 | CONFIRMED-local（專案早已有） |
| E | 副本過場開始時用戶端送 C2S 119，body 前五個 u32 = `0x328, 導演 eventId, 0x40000001, cutsceneId, 0`（`R/legacy/r7/cutscene/README.zh-TW.md:52-60`；`R/legacy/r7/protocol/README.zh-TW.md:106`） | 實機 `e25-dsasdir4-1796794659-stdout.log:607`：`CT 808 p1 0x80030004 p2 0x40000001 p3 0xae p4 0`，raw `28030000 04000380 01000040 ae000000`；0xae = 174 = `cfc-4.json:60` 的 InstanceContent.Cutscene。至少 7 次進本記錄都相同 | **CONFIRMED-local（實機）** |
| F | SceneFlag 列舉（全球版 FFXIVClientStructs，`R/legacy/r5/event_reply/sources/ffcs_EventHandler.cs:568-609`）；台服註冊 `SCENE_FLAGS_DISABLE_SKIP`=524288、`INVIS_EOBJ`=8、`SET_INVIS_BASE`=0xF8400FFF（`R/legacy/r7/progression/provenance/ARMY_LUA_NATIVE_CONSTANT_REGISTRATIONS.json:723,757,791`） | 自己從 `work/original-client-run/game/ffxiv_dx11.exe`（SHA d0a0673b… 相符）0x140b510e6–0x140b5146a 讀出 40 個 `SCENE_FLAGS_*` 註冊值，見第 3 節。名稱另見專案既有 `work/lane-store-re/luareg_b4fa90.txt:229-261` | **CONFIRMED-local（靜態）**：證明名稱對應數值，不證明伺服器該送哪一組 |
| G | Sapphire 任務腳本的過場旗標（`R/modules/quest_dispatch/data/community_quest_ir.jsonl.gz`，439 個腳本）：0xC02 ×250、0x80C02 ×14、0x2C02 ×3。66130 scene 1 = `FADE_OUT|CONDITION_CUTSCENE|DISABLE_SKIP|HIDE_UI`、scene 4 = 0xC02；65575 scene 4 = 0x2C02；65643 scene 1／11 = 0xC02 | 五個場景中三個與專案的過場場景一致（`data/original-client/quests/scenes/66130.json` seq 255 scene 4 播 188；65575 scene 4 播 29；65643 scene 11 播 202）。另外兩個（66130 scene 1、65643 scene 1）在專案是 seq 0 的 `talk`、`isCutscene` false。旗標本身沒有本機證據；Sapphire 是舊版他區伺服器 | 三個場景號 CONFIRMED-local；旗標 INFERRED（M1 的新候選）；「非 PlayCutScene 場景也帶過場旗標」INFERRED |
| H | 任務戰鬥開場旗標（Sapphire）：`NO_DEFAULT_CAMERA|CONDITION_CUTSCENE|SILENT_ENTER_TERRI_*|HIDE_HOTBAR|DISABLE_STEALTH|0x100000|LOCK_HUD|LOCK_HOTBAR|DISABLE_CANCEL_EMOTE`（`R/modules/enemies/provenance/sapphire/src/scripts/instances/questbattles/ChasingShadows.cpp:316-321`） | 用台服數值換算 = 0x753A401。專案用的 0xC53A401 換算是 bit 0、10、13、15–17、20、22、26、27（沒有 LOCK_HUD／LOCK_HOTBAR，多了 INVIS_AOE）。0xC53A401 實機可播 174 並正常回傳 | 0xC53A401 可用：CONFIRMED-local（實機）；兩者差異是版本線索，INFERRED |
| I | 導演 Lua 的六個 scene：1＝Wait(60) 後播單段；3＝單段或多段、回傳 p3；4＝p3≠0 播單段，否則 CLEAR；6＝淡出後播單段或 FAILED（`R/legacy/r7/duties/README.zh-TW.md:103-116`） | 本機只看得到順序：EventPlay 後 3.00–3.01 s 出現 CT 808（7 次），過場編號 174。專案送的參數是 `[0,0,0,5,14400,…]`，沒有任何一個是 174，所以參考包「p3≠0 就播 p3」無法解釋這次播放；場景表的參數語意未驗證 | INFERRED（含 Wait(60)≈3.0 s 與 scene 3／4／6）。本機可確定的只有：`InstanceContent.Cutscene`=174 是進場過場（可結掉 `cfc-4.json:182` 的待查註記） |
| J | 過場被跳過時仍會呼叫 OnStart／OnEnd／OnFinish（單段）；多段全跳過沒有 OnStart（`R/legacy/r7/cutscene/README.zh-TW.md:72-74`；`R/legacy/r7/duties/README.zh-TW.md:96-99`） | 來源是 Lua VM 重播加合成輸入，不是實機。專案沒有對應記錄 | INFERRED |
| K | 「案例 26：175 不可播、176 可播」（`R/legacy/r7/REPORT.zh-TW.md:128-145`） | 參考包自己寫明 175／176 是測試輸入（`R/legacy/r7/duties/README.zh-TW.md:196`）。與專案沙斯塔夏的 175／176（`director-4.json:39-40`）無關 | 不可當成沙斯塔夏的證據 |
| L | 事件回覆 gate：handler+0x90 bit0，設定後才收 Yield 回覆；送出包裝不論有沒有真的送出都會設 bit0（`R/legacy/r5/event_reply/README.zh-TW.md:10-21`；`R/legacy/r7/protocol/README.zh-TW.md:9-17`） | 與專案 `event_packets.py:100-101`（Resume 只在 +0x90 mask 0x01 時作用）一致。這是 Yield／Resume 路徑，不是場景回傳 | CONFIRMED-local（靜態，專案早已有）；對過場無新用途 |

## 3. 台服 7.3 的 SCENE_FLAGS（本機靜態量測）

`cutscene_sceneflags_peek.py` 輸出（執行檔副本 SHA256 d0a0673b3869f208b786fdc4741174b8ea27e6604d441df82c6b5fcd2d1ead10）。

| 名稱 | 值 | 名稱 | 值 |
|---|---|---|---|
| NO_DEFAULT_CAMERA | 0x1 | DISABLE_SKIP | 0x80000 |
| FADE_OUT | 0x2 | HIDE_FESTIVAL | 0x200000 |
| INVIS_ENPC | 0x4 | DISABLE_STEALTH | 0x400000 |
| INVIS_EOBJ | 0x8 | ROLLBACK_HIDE_UI | 0x800000 |
| INVIS_BNPC | 0x10 | LOCK_HUD | 0x1000000 |
| INVIS_OTHER_PC | 0x20 | LOCK_HOTBAR | 0x2000000 |
| INVIS_PARTY_PC | 0x40 | DISABLE_CANCEL_EMOTE | 0x4000000 |
| INVIS_GATHERING_POINT | 0x80 | INVIS_AOE | 0x8000000 |
| INVIS_AETHERYTE | 0x100 | INVIS_PARTY_BUDDY | 0x10000000 |
| INVIS_TREASURE | 0x200 | INVIS_ALLIANCE_PC | 0x20000000 |
| CONDITION_CUTSCENE | 0x400 | INVIS_ALLIANCE_BUDDY | 0x40000000 |
| HIDE_UI | 0x800 | INVIS_COMPANION | 0x80000000 |
| AUTO_LOC_CAMERA | 0x1000 | INVIS_WEAPON | 0x100000000 |
| HIDE_HOTBAR | 0x2000 | FIX_STANDOBJECT | 0x200000000 |
| INVINCIBLE | 0x4000 | FADE_OUT_AFTER_EMOTE | 0x400000000 |
| SILENT_ENTER_TERRI_ENV／BGM／SE | 0x8000／0x10000／0x20000 | INVIS_HOBJ | 0x1000000000 |

組合常數：`INVIS_ALL` 0xF80003FC、`SILENT_ENTER_TERRI_ALL` 0x38000、**`SET_BASE` 0xF8400EFB**、`SET_INVIS_BASE` 0xF8400FFF、`SET_EOBJ_BASE` 0xF8400EF3。

- NONE（xorps，0）、NO_DEFAULT_CAMERA（0x140b510aa，1.0）、FADE_OUT（0x140b510c8，2.0）的註冊指令形狀不同（先載入 xmm10／xmm9 再搬到 xmm3），另以 `cutscene_sceneflags_peek2.py` 讀出，同樣是本機靜態量測。
- bit 20（0x100000）在台服沒有註冊名稱；0xC53A401 含這個 bit。
- 專案 `event_packets.py:37-38` 的 5 個值全部相符（0x1、0x400、0x800、0x2000、0x80000）。
- `SET_BASE` 是用戶端自己註冊給 Lua 的「標準場景旗標組」，含 CONDITION_CUTSCENE、HIDE_UI、FADE_OUT、NO_DEFAULT_CAMERA、各種隱形與 DISABLE_STEALTH。誰在什麼場景用它，本機沒有證據（INFERRED 候選）。

## 4. 實機時間（專案既有記錄，重新整理）

沙斯塔夏開場（導演 0x80030004 scene 1，flags 0xC53A401）：

| 量測 | 數值 | 來源 |
|---|---|---|
| EventPlay → CT 808（過場開始） | 3.001–3.014 s，7 次 | `work/original-client-run/logs/e25-dsasdir4-1796794659-stdout.log:584,607` 等 |
| EventPlay → EventReturn，看完 | 29.25–29.38 s，6 次 | 同檔 :650-656 |
| EventPlay → EventReturn，擁有者跳過 | 18.54 s，1 次 | `e24-dsas6-1796775484-stdout.log:461,513` |
| 回傳內容，看完 | `04000380 0100 00 00`＋未初始化尾巴 | `e25-dsasdir4…:651` |
| 回傳內容，跳過 | `04000380 0100 00 00`＋零 | `e24-dsas6…:514` |

看完與跳過的 status、count 相同；未宣告的尾巴位元組不同（各只看了 1 筆，尾巴在 count 0 時不屬於參數）。另有一筆 `CT 808 p1 0x110001 p2 0x80000000`，在 EnterTerritory 之前 30 ms，意義不明（OPEN）。

## 5. 專案可以改什麼

以下都只是建議，本輪沒有改任何專案檔。

| # | 位置 | 建議 | 依據強度 |
|---|---|---|---|
| 1 | `work/original-client-run/event_packets.py:36-38` | `SCENE_FLAGS` 補齊第 3 節全表（含 FADE_OUT、SET_BASE 等），註解由「REFERENCE Kawari」改為台服執行檔靜態量測（0x140b510e6 起）。`docs/original-client-event-packets.md:134-139` 同步 | CONFIRMED-local（靜態） |
| 2 | `event_flow.py:548-552` `cutscene_flags()` | 白名單由 `(0, 0xC01)` 放寬為可列舉的實驗組：0、0x401、0xC01、0xC02、0x80C02、0xF8400EFB。預設仍為 0。`test_codex_cutscene.py:30-32` 要跟著改 | 候選值 INFERRED；放寬本身是實驗需要 |
| 3 | `scene_flow.py:139,155` | 已有 `scene_flags`（每場景覆寫）參數但 `event_flow.py:626` 沒有傳。量到結果後，若各場景旗標不同，可由此帶入 | 設計備註 |
| 4 | `bridge_front.py:2367-2376` `_duty_client_trigger` | 認得 `CT 808 p2 == 0x40000001`：記錄「導演 OnStartCutscene，編號 p3」。可用來 (a) 確認 EventPlay 的場景走到過場段落、(b) 把 watchdog 起算點改成這一刻。不能單獨當成畫面有播的證明 | 封包格式 CONFIRMED-local（實機）；用途是建議 |
| 5 | `bridge_front.py:2657-2658`（175／176 不播） | 實驗：對導演 handler 送 EventStart＋EventPlay scene 3（鄧恩前）與 scene 4 或 6（通關），參數帶過場編號。成功條件是畫面有播、回傳耗時合理；CT 808 p3=0xaf／0xb0 與 scene 3 回傳帶 1 個值只是輔助 | INFERRED，偏弱：參數語意未驗證，必須實機 |
| 6 | `event_flow.py:541-545` 等待時間 | 不用改。參考包沒有過場長度資料；「等用戶端回傳才結束」與實機一致 | CONFIRMED-local |
| 7 | `event_flow.py:774-781` 非零 status | 不用改。參考包沒有 0x35 的任何資料；專案自己的結論仍是唯一依據，「0x35 重送該場景」仍未實作（`docs/original-client-play.md:3024`） | 參考包無貢獻 |
| 8 | 跳過處理 | 不需要伺服器邏輯。若某場景要禁止跳過，旗標加 0x80000（值已確認，效果未量） | 值 CONFIRMED-local；效果 INFERRED |
| 9 | `bridge_front.py:83` `COND_HELD_MASK`、`:800-817` `_conditions_release` | 帶 0x400 的場景開著時，每個 792 都保留 condition 35（伺服器位元 10 = byte 1 的 0x04），EventFinish 後才放掉。目前遮罩 byte 1 只有 0x02，過場中若送出 792（詠唱結束、戰鬥開始／結束等路徑）會把 35 清掉 | 專案自己的靜態結論（`work/lane-e15-re/FINDINGS.txt:8-14`、`cond_server_bits.txt:36`）；是否真的會解鎖移動要實機 |
| 10 | `scene_flow.py:155`、`event_flow.py:699-713` | 旗標與世界暫停目前只看 `isCutscene`。Sapphire 對 66130 scene 1、65643 scene 1（接受任務後的演出，無 PlayCutScene）也用過場旗標。量完 M1 後再決定是否擴大到這類場景 | INFERRED |

## 6. 仍須實機量測

1. **M1 任務過場旗標。** 條件：存檔要有進行中的任務且位於會播過場的那一步（e16-m1 就是敗在這裡）。同一場景分別用 0、0x401、0xC01、0xC02、0xF8400EFB，各記錄：過場有沒有播、介面是否隱藏、角色能不能動、能不能跳過、回傳的 status 與耗時、結束後畫面是否正常（有 FADE_OUT 時特別注意有沒有停在黑畫面）。
2. **用副本開場當旗標試驗台（便宜）。** 開場已確定會播 174。改 `DUTY_INTRO_FLAGS`（`bridge_front.py:2450`）做對照：0x401、0xC01、原值加 0x80000（看是否不能跳過）、0x753A401（去掉 bit 27、加上 bit 24／25，看 HUD 是否鎖住）。每格看 CT 808 是否仍在 3.0 s 出現、回傳時間、畫面。
3. **過場期間不能移動。** 靜態上是用戶端自己處理（0x400 設 condition 35）。要量：flags 0 與帶 0x400 時角色能不能動、能不能出招；過場中收到一個不含 byte 1 0x04 的 792 後是否變成可動（對應第 5 節 #9）。
4. **175／176 的導演場景號與參數位置**（第 5 節 #5）。
5. **Wait 單位。** Wait(60) 對應 3.0 s 只有一個資料點，且可能以畫格計；要另一個 Wait 值（例如 scene 4 的 150）才能定。
6. **第一筆 CT 808（p1 0x110001、p2 0x80000000）** 是什麼。

## 7. 參考包沒有的東西

- 任務過場該送哪些旗標的台服證據（只有 Sapphire 舊腳本）。
- 回傳 status 各數值（0x35、0x39、0x4e…）的意義。我查過的範圍：七份相關說明文件與 `scene_return_after_lua_instructions.json`；全包搜尋 `3c50` 只命中雜湊字串。
- 過場長度或逾時建議。
- 792 Conditions 與過場的關係（只有全球版 `Conditions.cs` 的欄位名：35 OccupiedInCutSceneEvent、58 WatchingCutscene、78 WatchingCutscene78，`R/modules/native_index/source/ffcs/FFXIVClientStructs/FFXIV/Client/Game/Conditions.cs:46,70,91`；專案 `cond_server_bits.txt` 已有台服對應）。
- 任務過場的跳過處理。
- 任務場景回傳尾巴兩個 dword（專案已量到，參考包的解碼器沒有）。
- 沙斯塔夏 175／176 的觸發方式。

## 8. 注意事項

- 參考包的原生結論多數來自 CPU 模擬器跑單一函式加合成輸入，自己也寫明不是實機。位址可與專案反組譯直接對照（同一個執行檔），但「位址相同」不等於「說法已驗證」。
- `R/legacy/r7/cutscene` 的 OnStart／OnEnd／OnFinish 順序只適用副本導演。任務過場在任務場景的 Lua 內播放，伺服器只看得到 EventReturn，不要把導演那套搬到 `event_flow`。
- 參考包內的交接文件與「下一步」指示一律沒有採用。
