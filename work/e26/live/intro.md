# E26-intro 實機步驟（由擁有者操作）

狀態：本檔所有內容都只經過工程檢查（.NET 與 Python 測試），**沒有任何一項在遊戲裡跑過**。代理人沒有啟動遊戲、前端或規則端，也沒有送出任何輸入。
標記：MEASURED-static＝讀本機資料得到；INFERRED＝推論；OPEN＝未知，要靠這次實機回答；implementation_choice＝本專案自行決定的做法。

**E26-live2（2026-12-12 第二場，docs/original-client-play.md「E26-live2」）**：烏爾達哈格鬥士線 66105 已走完（MEASURED-live）：接受視窗回 [1]、換到 130、乙太之光 9 共鳴打勾、行會伽伽魯納打勾、131 塞塞羅加的 NpcTrade 回 [1] 打勾（第一個值 1＝已交出的假設與本場一致；取消沒有試）、回 130 報告、Lv3。

## 0. 這一輪會動到什麼

開關：環境變數 `OF_QUEST_INTRO=1`（規則端與前端讀同一個變數，預設關）。關閉時兩邊都走原本的程式路徑（test_intro_tour.py 與 Reimagined.IntroTour.Checks 有逐位元組比對）。

開啟後，七個「冒險者入門」（66104／66105／66106 烏爾達哈、65621／65659／65660 格里達尼亞、65644 利姆薩）可以：

1. 在開場區向莫莫蒂／繆恩／巴德龍接任務：先播 scene 0（接受視窗），按接受後播接任務場景（烏、格 scene 50；利 scene 1），場景結束才向規則端送 accept。規則端回覆後前端送 UpdateQuest 與 EventFinish，接著規則端的開場區→主城換區（E26-opening）才送出。
2. 在主城做三個目標，順序不限，各自打勾：接觸城內的乙太之光、拜訪行會、向商人交出任務道具。三個都完成才進到「報告」。
3. 向主城的莫莫蒂／繆恩／巴德龍報告（沿用原本的報告流程）。

`attune` 能力只在記憶體中對這七個任務放行；event_flow.SUPPORTED_CAPABILITIES 與 playable.json 都沒有改。

需要同時開的開關：`OF_OPENING=1`（新角色出生在開場區、接任務後換到主城）、`OF_SCENES_NEW=1`（第一個任務 66130／65575 需要）。

## 1. 先知道的限制

| 項目 | 原因 | 標記 |
| --- | --- | --- |
| 利姆薩 65644 這一輪做不到 | 前置任務 65643 不在 playable.json，巴德龍不會發。65645（巴術士變體）未列入、未實作。 | MEASURED-static |
| 交道具視窗（NpcTrade）的回傳方式 | 從未量過（M2）。前端假設回傳走一般的場景回傳、第一個值 1＝已交出。若實際走 yield，前端記錄 `intro: YIELD ...` 一行、不回應；E26-fix：之後 30 秒內沒有場景回傳，前端會自己結束這個事件（記錄 `intro: quest ... trade session ... released`，目標不打勾，可以再對話）。秒數可用 `OF_QUEST_INTRO_YIELD_RELEASE_S` 改。請回報這兩行記錄。 | INFERRED／OPEN |
| 任務道具是否出現在背包 | 規則端只把道具數量計數器 UI8CH 設為 1（客戶端 GetEventItems 讀它），沒有送任何「重要物品」容器封包。客戶端會不會因此顯示道具、交易視窗能不能放入道具，未知。 | OPEN |
| 場景結束後畫面是否恢復 | 接任務場景、乙太之光說明、交道具後的場景、報告場景，最後一個淡入淡出動作都是淡出、之後沒有淡入。前端以 flags 0 播放。可能黑畫面。 | OPEN（M3） |
| 點乙太之光時客戶端送哪個 handler | 可能是任務本身（播兩段說明場景後打勾），也可能是乙太之光自己的 0x5000x（前端改成：共鳴＋打勾，略過說明場景，再開一般選單）。兩條都有做。 | OPEN |
| 長場景沒有世界暫停與過場旗標 | 這些只存在 SceneRun 路徑；本模組用舊的場景清單路徑。場景播放中怪物與時間不會暫停（主城內沒有怪，影響小）。 | MEASURED-static |
| 完成後接不到下一站 | 66131／65564 需要等級 4；兩個等級 1 主線做完是等級 3（規則端實測：等級 3、金幣 210）。要先打怪或做等級 1 職業任務升到 4。 | MEASURED（規則端工程檢查） |
| 接任務場景中的操作教學、任務接受橫幅 | 是否顯示未知；橫幅會在規則端確認之前就由場景播出。 | OPEN |

建議用**新建的測試角色**，並用存檔副本（`.\Play-Original.cmd -State <副本資料夾>`）。任務卡在 seq 1 時沒有放棄任務的操作。

## 2. 準備

1. **重建規則端**。`Play-Original.ps1` 只在 `work\original-front-build\bin\Reimagined.OriginalFront\release\Reimagined.OriginalFront.dll` 不存在時才建置，所以要照 work/e26/opening-live-steps.md 第 2 節第 1 點的方式（平常核准的重建方式）先重建。Play-Original.ps1 自己用的建置指令是這一行（在 PowerShell、專案根目錄執行；代理人依規定沒有碰 `work/original-front-build`）：

   ```powershell
   $root = 'D:\Download\remake'
   $env:DOTNET_CLI_HOME = "$root\work\engine_route\dotnet-home"; $env:NUGET_PACKAGES = "$root\work\engine_route\nuget"; $env:MSBuildEnableWorkloadResolver = 'false'
   & "$root\work\engine_route\dotnet\dotnet.exe" build "$root\src\Reimagined.OriginalFront\Reimagined.OriginalFront.csproj" -c Release --artifacts-path "$root\work\original-front-build" -m:1 -p:BuildInParallel=false
   ```

   沒重建的話：規則端記錄不會有 `QUEST switches:` 與 `INTRO switch on` 兩行，接任務的回覆不帶道具計數，`intro-todo` 會被回 `unknown-op`，三個目標都不會打勾。

2. 在**同一個 PowerShell 視窗**設定環境變數再啟動：

   ```powershell
   $env:OF_OPENING = '1'
   $env:OF_SCENES_NEW = '1'
   $env:OF_QUEST_CUTSCENE_FLAGS = '0'
   $env:OF_QUEST_INTRO = '1'
   .\Play-Original.cmd
   ```

   不要設 `OF_TEST_TERRITORY`、`OF_TEST_TOWN_POS`、`OF_QUEST_INTRO_TRADE_AID`（最後一個是第 5 節的備用測試輔助，第一次不要開）。

3. 記錄位置：`work\original-client-run\logs\`，規則端 `play-<stamp>-rules.log`，前端 `play-<stamp>-front.log` 與同場的 `lobby-b-<數字>-play.log`（事件記錄以 `EVENTS ` 開頭，兩個檔都搜尋）。

4. 啟動後先確認兩邊都有**同一行**（值相同）：

   ```
   QUEST switches: OF_QUEST_INTRO=1 OF_OPENING=1 OF_SCENES_NEW=1 OF_QUEST_ALLOW_HANDOVER=- OF_QUEST_CUTSCENE_FLAGS=0 OF_QUEST_TEST_AID=- OF_QUEST_LOCK_INTERIM=- OF_QUEST_EXP_V0=- OF_NO_QUESTS=- OF_EVENTS=-
   ```

   規則端另外要有：

   ```
   INTRO switch on (OF_QUEST_INTRO=1): 7 quests with per-ToDo rules: 65621,65644,65659,65660,66104,66105,66106; code only, never run live
   ```

   | 看到的情況 | 意思 |
   | --- | --- |
   | 兩邊都有且相同 | 可以繼續 |
   | 前端有、規則端沒有 `QUEST switches:` | 規則端 dll 是舊的，停下來重建 |
   | 兩邊的值不同 | 兩個程序不是從同一個視窗啟動，或變數設在啟動之後 |
   | 規則端有 `INTRO data: ...` | 資料檔 data/original-client/quests/intro-tour.json 讀不到，停下來回報 |

## 3. 烏爾達哈（主要驗證）：新建咒術士

選咒術士的原因：行會的 **雅雅凱** 與乙太之光同在 130，只有商人 **塞塞羅加** 在 131，換區最少。（劍術士的 **露露茨** 在 131，格鬥士的 **伽伽魯納** 在 130，也可以。）

| 步驟 | 操作 | 應該看到 | 記錄檔要找的字 | 各種結果的意思 |
| --- | --- | --- | --- | --- |
| 1 | 新建咒術士登入，照 opening-live-steps.md 第 3 節步驟 3–4 完成「歡迎來到沙漠之都」（66130） | 與上一輪相同 | 同上一輪 | 這一步失敗＝不是本輪的問題，先回報 |
| 2 | 再和開場區的 **莫莫蒂**（約 21.1, 7.5, -78.8）對話 | 莫莫蒂頭上有任務標記；出現「冒險者入門」接受視窗 | 前端 `intro: OF_QUEST_INTRO=1 serves 7 quests ... OF_QUEST_INTRO_FADE_FLAGS=- OF_QUEST_INTRO_TRADE_AID=- ...`（每次進區一行，這一行沒有 `EVENTS ` 前綴；同時列出第 5 節兩個備用開關的值）、`EVENTS intro: quest 66106 offer scene 0 (accept scene 50 follows on [1])` | 沒有視窗、記錄是 `quest 66106 not available`＝前端沒讀到開關或 66130 未完成。完全沒有 766（Talk）＝客戶端自己不認為可接（回報） |
| 3 | 按「接受」 | 播放莫莫蒂的說明場景（scene 50，約一分鐘），之後畫面換到烏爾達哈現世回廊（130）同一位置；任務日誌有「冒險者入門」與三個目標：接觸城內的乙太之光、拜訪咒術士行會、從塞塞羅加處聽取國際市場的說明 | 前端：scene 0 的 `EventReturn` 帶 `[1, …]`，scene 50 的 `EventPlay`／`EventReturn`，然後 `UpdateQuest`、`EventFinish`。規則端：**沒有** `quests: accept 66106 refused`，接著 `OPENING exit: quest 66106 冒險者入門 accepted in 182 ... -> city 130` | 黑畫面但已換到 130＝M3 的淡出問題被換區蓋過，記下是否自己恢復。停在 182 且黑畫面＝scene 50 沒有回傳，回報 scene 50 `EventPlay` 之後 40 行。規則端有 `refused: level/prerequisite/class`＝角色條件不符 |
| 4 | 打開重要物品／任務道具欄與日誌 | OPEN：是否有一件任務道具（EventItem 2000388）；日誌三個目標未打勾 | 規則端記錄不印 vars。第一個目標打勾時前端的 `intro: quest 66106 ... credited; seq 1 vars [...]` 第三個數字應為 16（UI8CH=1，尚未交出）；交出道具後變 0 | 沒有道具＝只送計數器不夠（記下，步驟 7 會受影響） |
| 5 | 走到城內的乙太之光（約 -144.5, -1.4, -169.7）點它 | 情況 A（任務 handler）：短暫等待後播放 **奈奈巴露** 的說明（有圖示與操作教學），結束後第一個目標打勾。情況 B（乙太之光 handler）：直接出現乙太之光選單，目標同樣打勾 | A：`EVENTS intro: quest 66106 aetheryte 9 on the quest handler (target 0x1003b47ed) ...`，scene 1、scene 2，`intro: quest 66106 aetheryte credited; seq 1 vars [...]`。B：`EVENTS intro: aetheryte 9 on its own handler 0x50009 while quest 66106 waits for it ...` | 記下是 A 還是 B 以及 766 的 target 值。`quest 66106 seq 1: nothing to do with NPC None`＝target 不是預期的 0x1003b47ed（回報該值）。A 之後黑畫面＝scene 2 的淡出（M3）：關遊戲，第 5 節用 `OF_QUEST_INTRO_FADE_FLAGS` 重試 |
| 6 | 走到咒術士行會櫃台的 **雅雅凱**（約 -196.9, 18.5, 60.0）對話，選「冒險者入門」 | 一段行會介紹的對話，結束後第二個目標打勾，仍是三個目標（未跳到報告） | `EVENTS intro: quest 66106 guild NPC 1002279 (雅雅凱): scenes [3]`、`intro: quest 66106 guild credited; seq 1 ...` | 出現的是加入行會的對話而不是任務＝客戶端選了別的 handler，再點一次看有沒有選項。對話內容不像行會介紹＝scene 3 的對應錯（INFERRED，回報） |
| 7 | 走換區線到**烏爾達哈來生回廊（131）**，找國際市場的 **塞塞羅加**（約 138.0, 4.0, -41.1）對話 | 他要求交出道具，出現交道具視窗。放入道具按確認後播放市場說明（scene 5），第三個目標打勾，日誌目標變成「向流沙屋的莫莫蒂報告」 | `EVENTS intro: quest 66106 merchant NPC 1003908 (塞塞羅加): scenes [4]`；確認後 `intro: quest 66106 NpcTrade scene 4 returned [1] on the scene-return carrier: handed over ...`，再 `intro: quest 66106 merchant credited; seq 255 vars [0, 0, 0, 0, 0, 0]` | **這一步最需要記錄**：請對「確認」與「取消」各做一次，回報那一刻前端記錄的封包行（opcode、status、params；`quest return tail [...] stripped` 那行是去尾前的最後兩個值）。出現 `intro: YIELD handler ... logged only`＝回傳走 yield（M2 的答案），視窗會卡住，按 Esc 後回報。`returned [] ... not handed over`＝取消或回傳形狀不同。視窗裡沒有道具可放＝步驟 4 的 OPEN 成立，改用第 5 節的測試輔助 |
| 8 | 三個目標改用別的順序（另一個新角色，例如先商人、再行會、最後乙太之光） | 每做一個只打一個勾，第三個做完才變成報告 | 每次 `credited; seq 1`，第三次 `seq 255` | 第一或第二個就跳到報告＝規則端不是新版（檢查 `INTRO switch on`） |
| 9 | 回 130 的流沙屋找 **莫莫蒂**（1001353，位置同開場區的那一位）報告 | 報酬視窗（107 金幣與經驗值），完成；任務道具消失 | scene 8 的 `EventPlay`／`EventReturn [1, …]`，規則端沒有 `complete 66106 refused` | `not-ready`＝還有目標沒完成。完成後黑畫面＝scene 8 的淡出（M3，這一段是原本的報告流程，旗標重試不涵蓋） |
| 10 | 完成後看莫莫蒂、看角色等級 | 等級應為 3；「前往烏爾達哈調車庫」（66131，等級 4）**不會**出現 | — | 等級不是 3＝記下實際值。升到 4 之後再和莫莫蒂對話，應能接 66131 |
| 11 | 重登一次（在任務進行到一半時） | 回到主城存檔位置，日誌打勾狀態不變 | 規則端 `quest-state` 的 active 內 66106 的 vars 不變 | 打勾消失＝回報 |

## 4. 格里達尼亞：新建弓術士（選做）

弓術士行會的 **艾塞麗娜**（約 201.3, 0.0, 43.9）與乙太之光（約 32.9, 2.7, 30.0）同在 132；商人 **帕瑟蒙特雷** 在 133（約 172.4, 15.5, -89.9）。槍術士找 **吉莉安**、幻術士找 **瑪代勒**，都在 133。

流程同第 3 節，差異：

- 第一個任務是「歡迎來到森林之都」（65575），發任務的是開場區（183）的 **繆恩**（約 23.8, -8.0, 115.9）。
- 場景編號（MEASURED-static，來自任務腳本的定義）：接任務 0→50；乙太之光 51→1（**尼希亞** 的說明）；行會 2；交道具 3，確認後 100、取消後 99；報告 5。
- 交道具的回傳預期多三個值（`[1, a, b, c]`）。
- 報告對象是 132 的 **繆恩**（1000100）。這位只在任務進行中才由伺服器端顯示（quest-gated）；若看不到她，回報（預設不送 NPC 生成，客戶端是否自己顯示是 OPEN；前端的生成清單在任務可接／進行中／待報告時有列入她，但只有 `OF_NPC_SPAWN=1` 才會送出，而那個開關會讓其他常駐 NPC 重複出現，E13 實測過，所以這一輪不建議開）。看不到她＝格里達尼亞三個變體在實機上無法報告，下一站 65564 也由她發放，同樣受影響。
- 記錄裡把 66106 換成 65659，aetheryte 9 換成 2，handler 0x50009 換成 0x50002。

## 5. 重試用的開關（只在對應的情況出現後才用）

| 情況 | 設定 | 作用 | 標記 |
| --- | --- | --- | --- |
| 本模組播的場景結束後黑畫面（接任務場景、乙太之光說明、交道具後的場景） | `$env:OF_QUEST_INTRO_FADE_FLAGS = '0xC02'`（或其他要試的值） | 只改「最後一個淡入淡出是淡出」的那些場景的 EventPlay flags，其餘仍為 0 | INFERRED，數值未量過 |
| 交道具視窗沒有道具可放、或確認不了 | `$env:OF_QUEST_INTRO_TRADE_AID = '1'` | **測試輔助**：交道具場景不論回傳什麼都當作已交出，記錄會有 `intro: TEST AID ...`。E26-fix：若客戶端回的是 yield 而不是場景回傳，也當作已交出（直接打勾並結束事件，不播後面的市場說明）。只為了讓這一場能走到報告，不算驗收 | implementation_choice |

兩個都只讀前端，改完重新啟動即可，不用重建規則端。

## 6. 還原

1. 關閉遊戲。
2. 在啟動用的視窗執行 `Remove-Item Env:OF_QUEST_INTRO`（以及用過的 `OF_QUEST_INTRO_FADE_FLAGS`、`OF_QUEST_INTRO_TRADE_AID`），或開新的 PowerShell 視窗。
3. 關閉後：七個任務不再發放；`intro-todo` 回 `unknown-op`。
4. **注意**：已接「冒險者入門」、停在三個目標中途的角色，在開關關閉的場次裡沒辦法繼續（前端對這一步回 `nothing to do`），也不會壞掉；再開開關即可繼續。已經到「報告」的角色，開關關閉也能報告（原本的流程）。
5. 程式面：新行為都在 `OF_QUEST_INTRO` 之後。唯一在開關關閉時也會多出的是兩邊啟動時各一行 `QUEST switches: ...` 記錄。未提交任何 git 變更。

## 7. 回報時請附

- 本場 stamp、兩邊的 `QUEST switches:` 行、規則端的 `INTRO switch on` 行。
- 步驟 4：任務道具有沒有出現（截圖）。
- 步驟 5：情況 A 或 B，766 的 handler 與 target。
- 步驟 7：確認與取消兩次的封包行（opcode、status、params、去尾前的值），或 YIELD 那一行。
- 每個「最後是淡出」的場景結束後畫面有沒有恢復（接任務、乙太之光說明、交道具後、報告）。
- 三個目標是否各自打勾、第三個之後才變成報告。
- 報告後的等級與金幣。
- 失敗時間點前後各 20 行的規則端與前端記錄（刪去個人路徑與帳號資訊）。
