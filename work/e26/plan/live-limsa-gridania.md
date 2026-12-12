# 利姆薩・羅敏薩（181）與格里達尼亞（183）開場與冒險者入門 實機清單（擁有者操作）

寫於 2026-12-12，只讀本機資料與既有文件整理而成。**代理人沒有啟動遊戲、前端或規則端，也沒有送出任何輸入。本檔每一個「應該看到」都是預期，不是已知的客戶端行為。**
仿照 2026-12-12 烏爾達哈兩場實機（docs/original-client-play.md「E26-live1」「E26-live2」，記錄 work/original-client-run/logs/play-1797094550-front.log 與 -rules.log）。
標記：MEASURED-live＝烏爾達哈那場記錄或擁有者畫面證實；MEASURED-static＝讀本機資料（檔名：行）；INFERRED＝推論或類推烏爾達哈；OPEN＝要靠這次實機回答。
**181 與 183 沒有任何一項是 MEASURED-live。** 烏爾達哈的樣本只當類比，不能當結論。

## 0. 先看這幾個與烏爾達哈不同的地方（摘要，細節在第 5 節）

1. 利姆薩第一個任務 65643「歡迎來到海洋之都」**不在 playable.json**，要設 `OF_QUEST_TRIAL=65643`（`Play-Trial.cmd` 沒有設）。中段場景順序 INFERRED（work/e26/specs/limsa-65643-testplay.md）。
2. 利姆薩「冒險者入門」只有 65644（斧術士）。**巴術士（65645）沒有**，巴術士只能做到 65643。
3. 試驗 65643 與 `OF_QUEST_INTRO=1` 兩個開關一起開，沒有任何工程檢查（docs/original-client-play.md:4445）；`Play-Trial.cmd` 本身就設了 `OF_QUEST_INTRO=1`。
4. 格里達尼亞回報 NPC **繆恩（132，1000100）是任務圖層 NPC（quest-gated）**；烏爾達哈的莫莫蒂（130，1001353）與利姆薩的巴德龍（128，1000972）是常駐（standing）。伺服器預設不送 NPC 生成（`OF_NPC_SPAWN` 預設 0），客戶端會不會自己顯示繆恩是 OPEN。
5. 格里達尼亞交 65575 時**預期沒有過場動畫**（過場 29 掛在事件物件 2001659 上，前端沒有服務）；烏爾達哈 66130 交任務有過場 188。
6. 利姆薩交 65643（過場 202、場景 11）沒有旗標表的列，場景以 `OF_QUEST_CUTSCENE_FLAGS=0` 播放，**HUD 不會像烏爾達哈 66130 場景 4（0xC02）那樣被隱藏**，這不算錯。

## 1. 烏爾達哈已量到的基準（MEASURED-live，本檔類比的對象）

| 項目 | 烏爾達哈量到的 | 出處 |
| --- | --- | --- |
| 進開場區 | 新角色在 182，約 (40.2, 4.0, -151.4)；EnterTerritory 的 arg＝區域編號時客戶端才送 Talk | 前端記錄 1894 `opening-enter mode arg: arg 182`；規則端記錄 22 `OPENING start`；docs:4507 |
| 前端啟動行 | `EVENTS flow for territory 182: 13 placed NPCs`（資料檔 182 也是 13 個） | 前端 260 |
| 第一個任務 | 維蒙德接 66130：`quest 66130 seq 0: SceneRun over interaction actor 1003987 (structure), plan [0, 1, 2]`，之後 `UpdateQuest` | 前端 2086、2535 |
| 拒絕 | 接受詢問按 Esc ＝ 回 [0]；舊版仍播場景 1、2，已修成立即結束（只有工程檢查） | docs:4508、4518 |
| 交第一個任務 | 莫莫蒂：場景 4（過場 188，旗標 0xC02，HUD 隱藏）→5，`QuestCompleteFlag`，Lv2 | 前端 3049–3050、3238–3239；docs:4509 |
| 接入門任務 | `intro: quest 66105 offer scene 0 (accept scene 50 follows on [1])` → 規則端 `OPENING exit: quest 66105 冒險者入門 accepted in 182 (issuer 1003988 @182, receiver 1001353 @130) -> city 130 at (21.54,7.00,-80.79)` | 前端 3616；規則端 32 |
| 到主城後 | 座標與在開場區站的位置相同、人在建築物內（`OF_OPENING_EXIT` 未設） | docs:4510 |
| 乙太之光 | `intro: quest 66105 aetheryte 9 on the quest handler (target 0x1003b47ed): attune, scenes [1, 2], then credit UI8BL`，`aetheryte credited; seq 1 vars [...]` | 前端 5573、5688 |
| 行會 | `intro: quest 66105 guild NPC 1001286 (伽伽魯納): scenes [3]`，`guild credited` | 前端 6467、6487 |
| 商人 | `intro: quest 66105 merchant NPC 1003908 (塞塞羅加): scenes [4]`，`NpcTrade scene 4 returned [1] on the scene-return carrier: handed over`，`merchant credited; seq 255` | 前端 10135、10156、10200 |
| 報告 | `quest 66105 seq 255: SceneRun over interaction actor 1001353 (structure), plan [8]`，Lv3 | 前端 12875、12912–12913 |
| 換區線 | 130→131 等五條成功；`OF_ZONELINE_RESCUE=1` 從未觸發 | docs:4511 |

沒有量到的：取消交道具、NpcTrade 以外的回傳載體、模式 2（一般對話隱藏 HUD）、救援本身。

## 2. 共同準備

1. **重建規則端**（`Play-Original.ps1` 只在 dll 不存在時才建置）。照 work/e26/live/00-merged-checklist.md 第 0 節第 1 點的 PowerShell 指令建一次。利姆薩的 `trial move` 要用重建後的規則端（舊的會回 `unknown command trial move 65643`）。
2. 每一場開新的 PowerShell 視窗。**新建測試角色**。利姆薩那場建議用存檔副本：`.\Play-Trial.cmd -State <副本資料夾>`（`Play-Trial.cmd` 會把參數傳給 `Play-Original.cmd`；試驗 65643 會在角色任務記錄留下規則端日後不認得的任務，見 work/e26/live/testplay.md 第 1 節）。
3. 角色名單段即可（live1 已放寬，繁中版只送單段名字）。
4. 記錄：work\original-client-run\logs\ 的 play-<stamp>-rules.log、play-<stamp>-front.log、同場 lobby-b-<數字>-play.log。每場結束照第 7 節回報。
5. 測試輔助都從控制檔下（`work\original-client-run\logs\play-control.txt` 末尾加一行；做法同 00-merged-checklist.md 第 0 節第 6 點）。**這些是測試輔助，不算驗收：** `travel openmode arg`、`travel rezone`、`trial move 65643`、`travel to <區> x y z`、`travel evfinish`。
6. 一般預期：`Play-Trial.cmd` 已設 `OF_OPENING=1`、`OF_SCENES_NEW=1`、`OF_QUEST_CUTSCENE_FLAGS=0`、`OF_QUEST_INTRO=1`、`OF_QUEST_SCENE_FLAGS=1`（Play-Trial.cmd 第 4–8 行）。

### 2a. 規則端啟動行（兩城共同；缺一行＝先停下來）

```
OPENING territory 181 (limsa, bg s1t1) served as its own map: ... new-career start (-46.98,20.00,-0.06) ...
OPENING territory 183 (gridania, bg f1t1) served as its own map: ... new-career start (124.68,-12.83,144.76) ...
OPENING switch on (OF_OPENING=1): 3 opening territories; code only, never run live
INTRO switch on (OF_QUEST_INTRO=1): 7 quests with per-ToDo rules: 65621,65644,65659,65660,66104,66105,66106; code only, never run live
QUEST switches: OF_QUEST_INTRO=1 OF_OPENING=1 OF_SCENES_NEW=1 ... OF_QUEST_CUTSCENE_FLAGS=0 ...
```
（前三行的形狀取自 play-1797094550-rules.log 第 2–5 行，座標取自該檔第 3–4 行。）

### 2b. 前端啟動行

進區後每次換區一組（形狀同烏爾達哈前端 259–261）：`intro: OF_QUEST_INTRO=1 serves 7 quests through intro_tour ...`、`EVENTS flow for territory <區>: <N> placed NPCs ...`、`EVENTS sceneflags: OF_QUEST_SCENE_FLAGS=1 applies 29 of 84 table rows ...`。
N（MEASURED-static，data/original-client/npcs/*.json 的 `counts.npcs`）：181＝18、183＝16。進入其他區的 N 不核對。

## 3. 利姆薩・羅敏薩（開場區 181；主城 128 上層甲板、129 下層甲板）

### 3a. 這一場的啟動

只做斧術士（要走完入門）。巴術士可以另開一場，只驗到 65643 完成，65644 預期被擋（第 5 節）。

```powershell
$env:OF_ZONELINE_RESCUE = '1'
$env:OF_QUEST_TRIAL     = '65643'
$env:OF_SCENE_PROBE     = '1'      # 只為了 scenetest goto / finish 救援，不要在這場做其他試播
.\Play-Trial.cmd -State <副本資料夾>
```

額外要確認的啟動行（缺＝規則端 dll 沒重建或變數沒傳到；此時接 65643 會被拒，規則端 `quests: accept 65643 refused: unknown-quest`）：
- 規則端：`QUEST TRIAL: 65643 歡迎來到海洋之都 added (INFERRED scene order, OF_QUEST_TRIAL); never played in the client` 與 `QUEST TRIAL: rules load ...quest-trial\playable.json (188 quests = playable.json + 65643); playable.json itself is unchanged`（work/e26/live/testplay.md 第 4 節）。
- 前端（進區後）：`TRIAL quest 65643 歡迎來到海洋之都 added to the offer list (OF_QUEST_TRIAL=65643): scene order INFERRED, ...` 與 `SCENEPROBE on (OF_SCENE_PROBE=1): TEST AID. ...`。
- 前端若有 `TRIAL OF_QUEST_TRIAL=65643 ignored: trial quests need OF_SCENES_NEW=1`＝`OF_SCENES_NEW` 沒傳到。

### 3b. NPC 與地點（已逐一核對 data/original-client/npcs/*.json 與 data/story/opening/limsa.json）

| 名稱（TC 原文） | ENpcBase | 區 | 位置 (x, y, z) | 用途 | 來源檔 |
| --- | --- | --- | --- | --- | --- |
| 利斯弗洛 | 1001028 | 181 | (-39.84, 20.00, -4.95) | 發 65643 | npcs/181.json；opening/limsa.json firstQuest.offerLevel |
| 古雷海法爾（守梯人） | 1002732 | 181 | (11.19, 21.00, 13.35) | 65643 seq 1，場景 5 乘坐／不乘坐 | npcs/181.json；scenes/65643.json |
| 巴德龍 | 1002697 | 181 | (20.30, 40.20, -6.10) | 65643 seq 255 回報；65644 發任務 | npcs/181.json |
| 巴德龍（沉溺海豚亭總管） | 1000972 | 128 | (20.30, 40.20, -6.10) | 65644 回報 | npcs/128.json（standing，層 QST_ENPC01） |
| 布拉烏托塔（行會接待員） | 1000926 | 128 | (-10.04, 45.00, -245.78) | 斧術士行會 | npcs/128.json；intro-tour.json |
| 斯沃茲佈雷特 | 1001217 | 129 | (-140.86, 18.17, 17.01) | 商人（交道具、說明） | npcs/129.json；intro-tour.json |
| 乙太之光 id 8（實例 3693860） | — | 129 | (-84.00, 20.78, 0.03) | 目標一 | npcs/129.json aetherytes；intro-tour.json |

起始位置 (-46.98, 20.00, -0.06)（規則端 OPENING start，來自 limsa.json defines.POS_SEQ_1_CLOSED_RETURN_1）。事件物件 2001679（-57.40, 18.00, 0.06）、2001680（-35.06, 20.00, -0.01）是無名的開場區方盒，起始位置夾在兩者之間（npcs/181.json）。
開場區其他 NPC（DefaultTalk，可順便點）：阿爾德斯奇夫 1000886、阿比爾法爾 1003273、芙・茲密伊 1001030、絲・赫茱碧 1000988、坎特南 1000975、斯凱恩雷爾 1000969（opening/limsa.json defines，npcs/181.json）。
換區線（data/original-client/travel/zone-lines.json，MEASURED-static 存在；客戶端是否接受 OPEN）：128→129 出口 2210364 (-10.69, 42.15, -25.81)、2210368 (-75.31, 42.60, -120.01)、2210376 (-96.91, 37.42, 100.18)；129→128 出口 2210411 (-83.99, 21.49, -30.95)、2210427 (-9.58, 24.53, 26.62)、2210434 (-89.98, 25.80, 116.90)。

任務名稱與目標文字（verbatim，playable.json）：65643「歡迎來到海洋之都」；65644「冒險者入門」，目標「接觸城內下層甲板的乙太之光」「聽斯沃茲佈雷特介紹關於商店街的情況」「拜訪斧術士行會」「向沉溺海豚亭的巴德龍報告」。

### 3c. 步驟

| 步驟 | 操作 | 應該看到（預期） | 記錄檔要找的字 | 結果的意義 |
| --- | --- | --- | --- | --- |
| L-1 | 新建斧術士（Lv1）登入 | 人在 181 的 20 層甲板，約 (-47.0, 20.0, -0.1)，不黑屏，腳在地面；NPC 有名牌；按空白鍵會跳 | 規則端 `OPENING start: new career ... (limsa) -> territory 181 at (-46.98,20.00,-0.06) facing ...`；前端 `OPENING select: new character -> opening territory 181 (OF_OPENING=1; the rules host decides)`、`EVENTS flow for territory 181: 18 placed NPCs`、`EVENTS opening-enter mode arg: arg 181 (INFERRED territory id)` | 沒有最後那行＝預設沒有走 arg 模式：先用控制檔 `travel openmode arg`，再 `travel rezone`（烏爾達哈前端 1833、1835 的做法），讀完再繼續。其他啟動行見 2a、3a |
| L-2 | 點 **利斯弗洛** 一次（走近約 7 公尺） | 客戶端自己送 Talk（不是測試輔助觸發）。烏爾達哈 arg＝0 時全區都沒有 Talk，這裡也是第一個要看的點 | 前端 `quest 65643 seq 0: SceneRun over interaction actor 1001028 (structure), plan [0, 1, 2]` | 點選了但完全沒有 `766`／`SceneRun` 行＝181 也不送 Talk，原因 OPEN，回報 506 回答那幾行 |
| L-3 | 在接受詢問先按 Esc 拒絕一次，再對話，這次選接受 | 拒絕：事件立刻結束、日誌沒有任務。接受：場景 0→1（五句對話，結尾淡出）→2（任務開始），任務進日誌，目標「和烏鴉之梯前的古雷海法爾對話」（**目標文字未在本機核對，以日誌實際顯示為準**）。HUD 不隱藏（旗標 0） | 前端 `offer scene 0 declined (return [0 ...]): no accept, remaining plan scenes skipped`（拒絕）；接受後 `UpdateQuest`、一個 `EventFinish`；規則端沒有 `refused` | 拒絕後仍播場景 1、2＝live2-fix 在此無效，回報。黑屏停在場景 1 之後＝淡出旗標問題（OPEN），按 `travel evfinish`；仍黑就重登 |
| L-4 | 走向 **古雷海法爾**（約 57 公尺，往 +x 方向走到 (11.2, 21.0, 13.3)） | 能不能走到、有沒有被拉回出生點附近（開場封閉範圍 ERANGE_SEQ_1_CLOSED_1 位於 (-46.67, 22.33, -0.36)，半徑 9.34，limsa.json defines） | 前端 `unhandled-event ... kind WithinRange?/OutsideRange?` 行；若點到事件物件：`nothing to do with NPC None` | 被拉回＝開場腳本沒接（OPEN，記錄座標），用 `scenetest goto 11.2 21.0 15.3` 繼續。`nothing to do with NPC None`＝客戶端對無名方盒 2001679／2001680 送了事件，與「場景 11 由巴德龍開始」的推論衝突（INFERRED），把前後 20 行交回 |
| L-5 | 對 **古雷海法爾** 對話：**先選不乘坐**，再對話選**乘坐** | 「乘坐／不乘坐」選單。不乘坐：任務不變、人不動。乘坐：目標改為和沉溺海豚亭的巴德龍對話（**文字待日誌確認**），人到上層升降梯口約 (10.2, 40.0, 14.5)，站在地面上、不黑屏 | 不乘坐：`talk scene 5 returned [...]: not a Yes, step not advanced` 或 `TRIAL guard quest 65643 scene 5: empty return ... not a Yes`。乘坐：前端 `TRIAL quest 65643 after seq 1: asked the rules host for the move to PopRange 4127803`、規則端 `QUEST TRIAL move: quest 65643 at seq 255: ... location saved`、前端 `WARP player -> (10.234, 40.0, 14.455) (trial move quest 65643 PopRange 4127803 (INFERRED mechanism))` | 乘坐不是 1 開頭（也回空）＝seq 1 推不動，做到這裡為止並回報該回傳行。掉下去、卡住、跳回下層＝原地 ActorSetPos 不夠（OPEN；參考實作是換區請求），用控制檔 `trial move 65643` 或 `scenetest goto 10.2 40.0 14.5`。聊天欄 `unknown command trial move 65643`＝規則端沒重建 |
| L-6 | （可選）關遊戲，同樣開關重開、登入同一角色 | 回到上層升降梯口，不是下層出生點 | 規則端 `CHARAMAKE selected ... territory 181 ... existing` | 回到下層＝移動沒存檔，回報 |
| L-7 | 走到 **巴德龍**（約 20.3, 40.2, -6.1，距升降梯口約 21 公尺）對話 | 過場動畫 202（沉溺海豚亭的登記場景，**內容未在本機核對**）→ 報酬視窗（103 金幣與經驗值），正常畫面；完成後 Lv2。**HUD 預期不隱藏**（見 0-6） | 前端 `quest 65643 seq 255: SceneRun over interaction actor 1002697 (reference), plan [11, 12]`、`SCENE hold on (quest cutscene)`、`SCENE hold off`；規則端沒有 `refused` | 過場沒播＝旗標問題：關遊戲，`$env:OF_QUEST_CUTSCENE_FLAGS='0xC01'`（既有開關只收 0 或 0xC01）重來。報酬入帳兩次＝停止回報。**不論順利與否，場景 11 由誰開始仍是 INFERRED**（兩種假設下都會成功） |
| L-8 | 再對 **巴德龍** 對話 | 預期（INFERRED）出現「冒險者入門」接受詢問 | **分支 A（供應）**：前端 `intro: quest 65644 offer scene 0 (accept scene 1 follows on [1])`。**分支 B（被擋）**：前端 `quest 65644 not available (level/prerequisites)`。**分支 C（接了卻怪）**：接受後黑屏、位置不對或卡住 | 預期是 A：前端 `_available` 只看 mirror 完成清單與等級（event_flow.py:377-407），規則端 AcceptBlock 只看任務記錄、等級、起始職業（ClientQuests.cs:299-308），`OF_QUEST_INTRO=1` 在記憶體內拿掉 65644 的 `attune`（intro_tour.py:85-95）。**這個組合沒有工程檢查**。B 在斧術士上＝兩邊判斷不一致，記下規則端是否有 `refused: ...`。巴術士一定是 B（65645 沒有，且 65644 是斧術士變體） |
| L-9 | 分支 A：按接受，等場景結束，不要按鍵 | 巴德龍的說明場景（接任務場景是 scene 1，**INFERRED：利姆薩所有場景編號都沒有 SEQ 定義**），之後換到 128 上層甲板同一座標（約 20.3, 40.2, -6.1），有畫面、能操作；日誌有三個目標加報告 | 前端 scene 0 的 `EventReturn` 帶 `[1, ...]`、scene 1 的 `EventPlay`／`EventReturn`、`UpdateQuest`、`EventFinish`；規則端 `OPENING exit: quest 65644 冒險者入門 accepted in 181 (issuer 1002697 @181, receiver 1000972 @128) -> city 128 at (...)`；前端換區後 `EVENTS flow for territory 128: <N> placed NPCs ...` | 烏爾達哈沒有黑屏（MEASURED-live，docs:4510）；這裡黑屏但已換區＝淡出問題被換區蓋過，記下是否自己恢復。停在 181 且黑屏＝scene 1 沒回傳，交回 `EventPlay` 之後 40 行。座標不在建築內也不算錯，只記下 |
| L-10 | 乙太之光：走 128→129 換區線（任一條），到 129 下層甲板 (-84.0, 20.8, 0.0)，點乙太之光 | 情況 A（任務 handler）：兩段說明場景後第一個目標打勾；情況 B（乙太之光自己的 handler）：直接出現選單，目標同樣打勾 | A：`intro: quest 65644 aetheryte 8 on the quest handler (target 0x100385d24): attune, scenes [2, 3], then credit UI8BL`，`aetheryte credited; seq 1 vars [...]`。B：`intro: aetheryte 8 on its own handler 0x50008 while quest 65644 waits for it ...`。再點一次：其他目標不變 | 記下是 A 還是 B。換區線沒反應或黑屏＝記下出口編號，用控制檔 `travel to 129 -84 20.8 0`（測試輔助）救援；`OF_ZONELINE_RESCUE=1` 的救援本身仍是 OPEN。烏爾達哈是 A（前端 5573） |
| L-11 | 在 129 找 **斯沃茲佈雷特** 對話。**先在交道具視窗按取消，再對話交出道具** | 取消：目標不變。交出：播市場說明，第二個目標（聽斯沃茲佈雷特介紹）打勾 | `intro: quest 65644 merchant NPC 1001217 (斯沃茲佈雷特): scenes [4]`；交出 `NpcTrade scene 4 returned [1] on the scene-return carrier: handed over`，`merchant credited`；取消 `returned [] ... not handed over`（或 `intro: YIELD ...`） | 利姆薩沒有「取消後」的場景（資料 tradeCancel＝[]，INFERRED），取消那一次要記下封包行。出現 `intro: YIELD handler ... logged only`＝回傳走 yield（M2），30 秒內沒有回傳前端會自己結束事件。交不出（視窗沒有道具）＝記下，改用 `$env:OF_QUEST_INTRO_TRADE_AID='1'` 重來（測試輔助，不算驗收） |
| L-12 | 回 128，找 **布拉烏托塔**（約 -10.0, 45.0, -245.8，離巴德龍約 240 公尺）對話 | 行會介紹，第三個目標（拜訪斧術士行會）打勾；三個都完成後目標變為「向沉溺海豚亭的巴德龍報告」 | `intro: quest 65644 guild NPC 1000926 (布拉烏托塔): scenes [6]`，`guild credited`；最後一個完成時 `seq 255 vars [0, 0, 0, 0, 0, 0]` | 出現的是加入行會對話（他同時掛 65715「如何加入斧術士行會」、65846／65847）＝選了別的 handler，再點看選項。順序可換：另開一個角色做不同順序 |
| L-13 | 回 128 找 **巴德龍**（1000972）報告 | 報酬視窗（107 金幣與經驗值），完成，**預期 Lv3**（同烏爾達哈 66105 的 107 金幣、經驗係數 400；INFERRED） | 前端 `quest 65644 seq 255: SceneRun over interaction actor 1000972 (structure), plan [7]`；規則端沒有 `complete 65644 refused` | `not-ready`＝還有目標沒打勾。黑屏＝場景 7 的淡出（資料列 0xC02，但入門場景走 intro_tour 的旗標 0），回報 |
| L-14 | 再和巴德龍對話；看有沒有 65998「前往盛夏農莊」 | **不會**出現（需要 Lv4，資料 playable.json） | — | 完成後不重複給報酬 |
| L-15 | 登出再登入 | 回到主城存檔位置，任務狀態不變 | 規則端 `quest-state` | — |

## 4. 格里達尼亞（開場區 183；主城 132 新街、133 舊街）

### 4a. 這一場的啟動

不需要試驗開關。三個職業各有一個變體；先做一個，另外兩個時間允許再做。

```powershell
$env:OF_ZONELINE_RESCUE = '1'
.\Play-Trial.cmd
```

### 4b. NPC 與地點（已逐一核對）

| 名稱（TC 原文） | ENpcBase | 區 | 位置 (x, y, z) | 用途 | 來源檔 |
| --- | --- | --- | --- | --- | --- |
| 貝爾特南 | 1001148 | 183 | (117.13, -12.51, 143.66) | 發 65575 | npcs/183.json；opening/gridania.json firstQuest |
| 繆恩（魔女咖啡館總管） | 1001140 | 183 | (23.79, -8.00, 115.86) | 65575 回報；65621／65659／65660 發任務 | npcs/183.json |
| 繆恩（魔女咖啡館總管） | 1000100 | 132 | (23.85, -8.00, 115.92) | 三個入門任務回報；**任務圖層 NPC（quest-gated，層 QST_PUB_ONLY_ENPC）** | npcs/132.json |
| 吉莉安（行會接待員） | 1000251 | 133 | (147.08, 15.50, -267.99) | 槍術士行會（65621） | npcs/133.json |
| 艾塞麗娜（行會接待員） | 1000197 | 132 | (201.31, -0.02, 43.93) | 弓術士行會（65659） | npcs/132.json |
| 瑪代勒（行會接待員） | 1000323 | 133 | (-234.03, -4.00, -11.06) | 幻術士行會（65660） | npcs/133.json |
| 帕瑟蒙特雷 | 1000768 | 133 | (172.35, 15.50, -89.92) | 商人（三個變體相同） | npcs/133.json |
| 乙太之光 id 2（實例 3693652） | — | 132 | (32.94, 2.70, 30.03) | 目標一（三個變體相同） | npcs/132.json aetherytes；intro-tour.json |

起始位置 (124.68, -12.83, 144.76)（規則端 OPENING start）。開場區其他 NPC（DefaultTalk）：烏爾塔 1001815（154.80, -12.85, 160.09）等（npcs/183.json）。
**事件物件（資料有，前端不服務）**：2001659 在 (104.71, -9.70, 132.74)（65575 場景 4 的過場 29，order-dp），2001660 在 (147.02, -12.24, 157.45)（場景 9，空）。來自 npcs/183.json 的 `levelOnlyEobjs`（只有 Level 表，沒有烘焙的標記）；前端不載入它們（grep 非測試的 work/original-client-run/*.py 沒有 `levelOnlyEobjs`）。2001659 在貝爾特南與繆恩之間的路上；客戶端自己會不會放置它、點了會不會送事件，是 OPEN。
換區線：132→133 出口 1317554 (110.75, 7.51, 3.45)、1317556 (16.08, 3.62, -28.46)、1317558 (-109.01, 4.02, -5.96)；133→132 出口 1317533 (129.19, 12.61, -10.63)、1317535 (4.02, 9.47, -75.67)、1317540 (-113.88, 5.98, -34.21)。

任務名稱：65575「歡迎來到森林之都」；65621／65659／65660「冒險者入門」；目標「接觸城內的乙太之光」、「拜訪槍術士行會」／「拜訪弓術士行會」／「拜訪幻術士行會」、「從帕瑟蒙特雷處聽取商店街的說明」、「向魔女咖啡館的繆恩報告」；65575 回報目標「和魔女咖啡館的繆恩對話」。

### 4c. 步驟

| 步驟 | 操作 | 應該看到（預期） | 記錄檔要找的字 | 結果的意義 |
| --- | --- | --- | --- | --- |
| G-1 | 新建槍術士（或弓術士、幻術士，Lv1）登入 | 人在 183，約 (124.7, -12.8, 144.8)，面前約 8 公尺是 **貝爾特南**；不黑屏 | 規則端 `OPENING start: new career ... (gridania) -> territory 183 at (124.68,-12.83,144.76) facing ...`；前端 `OPENING select: new character -> opening territory 183 ...`、`EVENTS flow for territory 183: 16 placed NPCs`、`EVENTS opening-enter mode arg: arg 183 (INFERRED territory id)` | 同 L-1（`travel openmode arg` + `travel rezone` 備援） |
| G-2 | 點 **貝爾特南**，先拒絕一次，再接受 | 同 L-3：拒絕即結束；接受後場景 0→1→2，任務進日誌 | 前端 `quest 65575 seq 0: ... plan [0, 1, 2]`（可能是 SceneRun 路徑，也可能是舊的場景清單路徑：65575 結尾有淡出，工程檢查 test_opening.py:245 認為走舊路徑，**兩種都記下**）；規則端可能有一行 `quests: accept 65575 refused: already-active`（舊路徑的第二次 accept，工程檢查預期有，**無害**，任務維持已接） | 拒絕後仍播後續場景＝舊路徑沒套用 live2-fix（該修正寫的是 SceneRun；舊路徑本來就是拒絕即結束，docs:4518），回報 |
| G-3 | 走向 **繆恩**（約 100 公尺，往 (23.8, -8.0, 115.9)），沿路經過 (104.7, -9.7, 132.7) | 能不能走到、有沒有被拉回；路上有沒有可點的物件 | 前端 `nothing to do with NPC None`、`unhandled-event ... WithinRange?/OutsideRange?` | 被拉回＝開場封閉範圍（gridania.json ERANGE_SEQ_1_CLOSED_1／_2 在 (106.42, -10.95, 136.54)、(142.96, -13.20, 153.56)，ERANGE_ALWAYS_CLOSED_1／_3）沒接，用 `travel to 183 23.8 -8.0 117` 之類控制檔救援並回報座標 |
| G-4 | 對 **繆恩** 對話交 65575 | 只播繆恩的場景 5：報酬視窗（103 金幣與經驗值）、系統訊息「關於介紹遊戲基本操作的新手教學到此結束。」與「在森林之都格里達尼亞完成了註冊，終於邁出了作為冒險者的第一步。」（文字取自 data/story/scenes/65575.json 場景 5）、Lv2。**預期沒有過場動畫、HUD 不隱藏**（過場 29 manfst00110 在場景 4＝事件物件 2001659；scene-flags.json 的 65575 場景 4 列 0x2C02 屬於那個物件） | 前端 `quest 65575 seq 255: SceneRun over interaction actor 1001140 (structure), plan [5]`；`UpdateQuest`、`QuestCompleteFlag`；一個 `EventFinish` | 若實際看到了過場 29＝客戶端自己走了事件物件，記下位置與 handler。沒有過場、直接報酬＝符合預期，記為與烏爾達哈的差異。空白鍵仍能跳＝無自動對話殘留 |
| G-5 | 再對 **繆恩**（183）對話，接「冒險者入門」 | 接受詢問（scene 0），按接受後播 scene 50（MEASURED-static：data/original-client/quests/intro-tour.json 的 Gridania 場景編號來自任務腳本定義），再換到 132 新街約同一座標 (23.8, -8.0, 115.9) | 前端 `intro: quest 65621 offer scene 0 (accept scene 50 follows on [1])`（弓術士 65659、幻術士 65660）；規則端 `OPENING exit: quest 65621 冒險者入門 accepted in 183 (issuer 1001140 @183, receiver 1000100 @132) -> city 132 at (...)`；前端 `EVENTS flow for territory 132: <N> placed NPCs` | 沒有接受詢問、記錄是 `quest 65621 not available`＝65575 沒完成或職業不符（65621 槍術士、65659 弓術士、65660 幻術士；規則端 `refused: class`）。**抵達點就是繆恩 1000100 該站的位置：看她在不在**（OPEN：quest-gated，伺服器預設不送；客戶端若自己放置就看得到）。黑屏同 L-9 |
| G-6 | 乙太之光：走到 (32.9, 2.7, 30.0) 點它 | 情況 A（任務 handler）：奈奈巴露之類的說明場景（**角色名未核對，烏爾達哈是奈奈巴露**），目標打勾；情況 B：直接乙太之光選單 | A：`intro: quest 65621 aetheryte 2 on the quest handler (target 0x100385c54): attune, scenes [51, 1], then credit UI8AL`；B：`intro: aetheryte 2 on its own handler 0x50002 while quest 65621 waits ...` | 同 L-10。場景 51→1 的結尾有淡出，黑屏就 `$env:OF_QUEST_INTRO_FADE_FLAGS='0xC02'` 重試（INFERRED 值） |
| G-7 | 行會：槍術士到 133 找 **吉莉安**；弓術士到 132 找 **艾塞麗娜**；幻術士到 133 找 **瑪代勒** | 行會介紹，第二個目標打勾 | `intro: quest 65621 guild NPC 1000251 (吉莉安): scenes [2]`（65659 艾塞麗娜 1000197、65660 瑪代勒 1000323） | 出現的是加入行會的對話＝選了別的 handler（三位都掛行會加入任務） |
| G-8 | 到 133 找 **帕瑟蒙特雷**。**交道具視窗先取消，再交出** | 取消：目標不變。交出：播商店街說明，第三個目標打勾 | `intro: quest 65621 merchant NPC 1000768 (帕瑟蒙特雷): scenes [3]`；交出 `NpcTrade scene 3 returned [1 ...]`（資料：確認後 100、取消後 99，MEASURED-static；intro.md 預期回傳多三個值 `[1, a, b, c]`，INFERRED），`merchant credited` | 這是兩個有「取消後場景」的城（Gridania 99），取消那一次的封包行要交回 |
| G-9 | 回 132 找 **繆恩**（1000100）報告 | 報酬視窗（107 金幣與經驗值），完成，預期 Lv3；再對話不重複給報酬 | `quest 65621 seq 255: SceneRun over interaction actor 1000100 (structure), plan [5]` | **繆恩不可見＝無法報告**（65564「前往烤餅練兵所」也由她發）：記下區域與座標，第二輪加 `$env:OF_NPC_SPAWN='1'` 重來；該開關會讓其他常駐 NPC 重複出現（E13 MEASURED：docs/original-client-event-packets.md:397、docs/original-client-play.md:1276–1278），只用來驗「伺服器生成的繆恩能不能報告」，不算正式路徑 |
| G-10 | 看繆恩頭上有沒有 65564「前往烤餅練兵所」 | **不會**出現（需要 Lv4，playable.json） | — | 同 L-14 |
| G-11 | 登出再登入 | 回到 132，任務狀態不變 | 規則端 `quest-state` | — |

## 5. 與烏爾達哈的已知差異（檢查表）

| # | 項目 | 烏爾達哈（已量） | 利姆薩 | 格里達尼亞 |
| --- | --- | --- | --- | --- |
| 1 | 第一個任務 | 66130 在 playable.json | 65643 **不在**；`OF_QUEST_TRIAL=65643`，順序 INFERRED（參考實作 Sapphire 3.3，work/e26/specs/limsa-65643-testplay.md A2） | 65575 在 playable.json（能力 cutscene、scene-zone-move） |
| 2 | 第一個任務的中段 | 無 | 古雷海法爾乘坐＋升降梯移動（原地 ActorSetPos，OPEN） | 無（事件物件 2001659／2001660 前端不服務） |
| 3 | 交第一個任務的過場 | 場景 4＝過場 188，旗標 0xC02，HUD 隱藏 | 場景 11＝過場 202（巴德龍，INFERRED），旗標 0（無表列），HUD 預期不隱藏 | 預期沒有過場（過場 29 在事件物件上），只播場景 5 |
| 4 | 回報 NPC 在入門任務完成時的可見性 | 莫莫蒂 1001353（130）常駐，看得到（MEASURED-live） | 巴德龍 1000972（128）常駐 | 繆恩 1000100（132）**quest-gated**，OPEN |
| 5 | 入門任務變體 | 三個（劍、格、咒） | 一個（65644 斧術士）；65645 巴術士未列入 | 三個（65621 槍、65659 弓、65660 幻） |
| 6 | 入門任務的場景編號 | 接任務 50（MEASURED-static，live2 驗過 scene 50） | 接 1、乙太之光 2→3、行會 6、交道具 4→確認 5（取消無）、報告 7：**全部 INFERRED**（任務腳本沒有 SEQ 定義） | 接 50、乙太之光 51→1、行會 2、交道具 3→確認 100／取消 99、報告 5：MEASURED-static |
| 7 | 目標分布 | 130＋131 | 128＋129：乙太之光在 129、行會在 128、商人在 129 | 132＋133：乙太之光在 132、行會 133（弓術士在 132）、商人 133 |
| 8 | 入門任務到主城的換區 | 182→130，座標同開場區站的位置（`OF_OPENING_EXIT` 未設） | 181→128，預期同座標（20.3, 40.2, -6.1）；`OF_OPENING_EXIT=1` 才用 PopRange 4127823（INFERRED candidate，docs:3917） | 183→132，預期同座標；`OF_OPENING_EXIT=1` 才用 PopRange 2280858 |
| 9 | 完成後下一站 | 66131 需 Lv4 | 65998 需 Lv4 | 65564 需 Lv4 |
| 10 | 開關組合的檢查 | `Play-Trial.cmd` 已實機 | 試驗＋INTRO 無工程檢查 | 同烏爾達哈 |

## 6. 未核對、不要在回報中當成已知

- 日誌裡「和烏鴉之梯前的古雷海法爾對話」等目標文字、過場 202 與 29 的畫面內容、乙太之光說明場景的角色名：本機資料有引擎事件名，但**沒有逐字核對畫面**，以實機為準。
- 事件道具 2000104（利姆薩）、2000074／2000119／2000120（格里達尼亞三職）的 TC 名稱：沒有查，記下視窗所見。
- 乙太之光的 TC 名稱：npcs/*.json 的 `aetherytes[].name` 皆 null，沒有核對。
- 開場腳本（封閉範圍、操作教學、三段開場過場）沒有接；利姆薩 `ERANGE_SEQ_1_CLOSED_1` 與格里達尼亞 `ERANGE_SEQ_1_CLOSED_1／_2` 是否把人拉回、是否看得到過場，是 OPEN。
- 救援（`OF_ZONELINE_RESCUE=1`）本身仍只有工程檢查（docs:4511）；128↔129、132↔133 的換區線客戶端是否接受是 OPEN（烏爾達哈只量到 130↔140、130→131、131→141 等）。
- 模式 2（一般對話隱藏 HUD，擁有者的意見，docs:4512）尚未實機。

## 7. 回報時請附

- 每場的 stamp、設的環境變數、做到第幾步（L-n／G-n）。
- 兩個記錄檔，與第 3c、4c 表格「記錄檔要找的字」那幾行的前後各 20 行；卡住時兩個前端記錄的最後 40 行。
- 利姆薩：L-5 的三行（`TRIAL quest 65643 after seq 1` / `QUEST TRIAL move` / `WARP player`）、L-5 不乘坐的回傳行、L-7 誰開始過場、L-8 走分支 A／B／C、L-11 取消與確認各一行。
- 格里達尼亞：G-3 路上有無事件物件反應、G-4 有沒有過場、G-5 抵達 132 後繆恩看不看得到（附畫面）、G-8 取消與確認各一行。
- 畫面與預期不同的地方一句話即可；刪去個人路徑與帳號資訊。

## 8. 本檔核對了什麼（可重跑）

- 名稱與編號：data/original-client/npcs/181.json、183.json、128.json、129.json、132.json、133.json（enpcBaseId、name、position、layer、spawn.policy）；data/story/opening/limsa.json、gridania.json（firstQuest、secondQuestByStartingClass、defines）；data/original-client/quests/playable.json（65575、65621、65644、65659、65660 的 issuer／receiver／todos／rewards／previous／capabilities）；data/original-client/quests/intro-tour.json（場景編號、計數器、事件道具、乙太之光實例）；data/original-client/quests/trial/65643.json；data/original-client/travel/zone-lines.json 與 territories.json（區名）。
- 前端與規則端的判斷：event_flow.py:377-407、scene_flow.py、intro_tour.py:85-209、quest_trial.py、ClientQuests.cs:96-125、299-308、QuestTrial.cs。以上全部是讀碼，**不是客戶端行為**。
- 烏爾達哈基準的行號取自 work/original-client-run/logs/play-1797094550-front.log 與 -rules.log（2026-12-12）。
