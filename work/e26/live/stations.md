# E26-stations 實機步驟（由擁有者操作）

狀態：本檔所有內容只經過工程檢查（.NET 與 Python 測試），**沒有任何一項在遊戲裡跑過**。代理人沒有啟動遊戲、前端或規則端，也沒有送出任何輸入。
標記：MEASURED-static＝讀本機資料得到；INFERRED＝推論或參考等級；OPEN＝未知，要靠這次實機回答；implementation_choice＝本專案自行決定的做法。
規格與評審：work/e26/specs/stations-5-16.md（評審的更正優先）。工程說明：docs/original-client-play.md 的「E26-stations」。交給 Codex 的資料缺口：work/e26/live/stations-codex-requests.md。

## 0. 這一輪的開關

| 開關 | 誰讀 | 作用 | 預設 |
| --- | --- | --- | --- |
| `OF_QUEST_EOBJ=1` | 只有前端 | 點任務事件物件（調查點）：解析目標、播該物件的場景、場景結束後向規則端送 `interact` | 關 |
| `OF_QUEST_EOBJ_CAST=<秒>[:<EventAction 列>]` | 只有前端 | 上一項的子開關：播場景前先送「調查中」施法條（INFERRED 封包）。秒數由你決定（本機沒有讀到 EventAction 的時間欄，OPEN）；列號省略時用任務腳本的 `EVENT_ACTION_*` 定義，任務沒有定義就不送 | 關 |
| `OF_QUEST_EOBJ_SPAWN=1` | 只有前端 | 子開關：由伺服器送出「目前步驟」的任務物件（ObjectSpawn 786，byte 2＝0，事件編號＝任務編號）。**只有客戶端自己沒顯示物件或點不到時才開** | 關 |
| `OF_QUEST_EOBJ_SPAWN_HANDLER=0` | 只有前端 | 上一項送出的物件事件編號改成 0 | 帶任務編號 |
| `OF_QUEST_BATTLE=prompt` 或 `aid-win` | 前端與規則端都要 | 任務戰鬥的進場詢問。`prompt`：播詢問，選「是」後規則端回拒絕（任務不變）。`aid-win`：**測試輔助**，選「是」後不打就算贏，任務前進。其他值（含 `1`）＝關 | 關 |
| `OF_QUEST_EVENT_ENEMIES=1` | 前端與規則端都要 | 任務專屬敵人（K1）：規則端在該步驟生成、擊殺後記入任務；也開放 `abandon` 操作（既有行為） | 關 |
| `OF_QUEST_EMOTE=1` | 只有前端 | 對 NPC 做表情時，把目標換成規則端認得的 NPC 編號 | 關 |

共同前提：

- `OF_SCENES_NEW=1` 一定要開，否則上面全部不生效（前端記錄會有 `STATION switches ignored: the trial routes need OF_SCENES_NEW=1`）。
- 不在 playable.json 的試驗任務要用 E26-testplay 的 `OF_QUEST_TRIAL=<任務編號,...>` 安裝（前端與規則端都讀）。本輪新增的 trial 檔：65913、65915、65938、65951、66003、69389。
- 只有 `data/original-client/quests/station-trial.json` 名單上的 8 個任務會受影響，而且一個任務的**每一個**未開放能力對應的開關都開了才會開放（例如 66079 同時要 `OF_QUEST_EOBJ` 與 `OF_QUEST_BATTLE`）。
- 測試輔助：`OF_QUEST_TEST_AID=1`（聊天輸入 `/say questgrant <任務編號>` 把前置任務標成完成）、`OF_OWNER_TEST=1`（`/say setlevel <等級>`，只在 `state/original-client-runs/<名稱>` 的存檔可用）、`OF_SCENE_PROBE=1`（記錄客戶端送來的事件開始封包，建議全程開）。

## 1. 先知道的限制

| 項目 | 說明 | 標記 |
| --- | --- | --- |
| **沒有任何任務戰鬥** | 不會進副本、不會出現戰鬥。`prompt` 只驗「詢問視窗有沒有出來、選是之後客戶端回什麼」；`aid-win` 是跳過戰鬥的測試輔助，只為了讓後面的回報步驟可以試。原因：任務戰鬥的敵人名稱只有參考等級的候選、沒有等級來源，進場封包全是 OPEN | 已知缺口 |
| 物件點擊的載體 | 假設客戶端對事件物件送的是 Talk 766（和 NPC 一樣），目標＝地圖配置的實例編號、事件編號＝任務編號。從來沒有在記錄裡看過 | INFERRED |
| 客戶端會不會顯示任務物件 | 這些物件在地圖配置的任務圖層，預期客戶端在任務進行到該步驟時自己顯示（任務進度由 UpdateQuest 告知），但沒有量過 | OPEN |
| 詢問視窗的回傳 | 假設場景回傳的第一個參數＝1 代表「是」 | INFERRED |
| 施法條 | 封包是 ActorControl 類別 3 {1, EventAction 列, 0x4000004E}（參考資料，沒有量過）。之前量過「伺服器送 ActorCast 給自己的角色沒有效果」，這個是另一種封包。中途移動不會中斷 | INFERRED |
| K1 敵人出現的時機 | 接到該步驟就出現在 Level 列的位置。原版多半是調查物件後才出現 | implementation_choice |
| K1 敵人的數值 | 等級＝任務等級，HP 等由規則端依等級推算 | INFERRED |
| 試驗任務會留在存檔 | 接了、完成了都會寫進存檔；關掉 `OF_QUEST_TRIAL` 後規則端不認得它們（E26-testplay 已說明）。**一定用存檔副本** | 已知缺口 |
| 回報時的任務道具 | 65913、65938、65951 原版回報時會交出任務道具，這裡沒有事件道具，只播對話 | 已知缺口 |
| 66079 戰鬥後的場景 | 場景 4（戰鬥結束後）不會播 | 已知缺口 |

## 2. 準備

1. **重建規則端**（必須：本輪動到 `QuestHost.cs`、`Program.cs`，新增 `StationTrial.cs`）。`Play-Original.ps1` 只在 `work\original-front-build\bin\Reimagined.OriginalFront\release\Reimagined.OriginalFront.dll` 不存在時才建置，所以要先手動建置（與 work/e26/opening-live-steps.md 第 2 節、work/e26/live/ranges.md 第 2 節相同的指令）：

   ```powershell
   $root = 'D:\Download\remake'
   $env:DOTNET_CLI_HOME = "$root\work\engine_route\dotnet-home"; $env:NUGET_PACKAGES = "$root\work\engine_route\nuget"; $env:MSBuildEnableWorkloadResolver = 'false'
   & "$root\work\engine_route\dotnet\dotnet.exe" build "$root\src\Reimagined.OriginalFront\Reimagined.OriginalFront.csproj" -c Release --artifacts-path "$root\work\original-front-build" -m:1 -p:BuildInParallel=false
   ```

   沒重建的話：規則端記錄不會有 `STATION TRIAL switches on` 這一行；B 場選「是」會被回 `unknown-op`，C 場不會有敵人。A 場與 D 場只動前端，但規則端仍要認得 trial 任務，所以一樣要重建。
2. 用存檔副本：`.\Play-Original.cmd -State <副本資料夾>`（放在 `state\original-client-runs\<名稱>` 底下，`setlevel` 才能用）。
3. 每一場開始前先清掉上一場的開關（或開新的 PowerShell 視窗）：

   ```powershell
   Remove-Item Env:OF_QUEST_EOBJ, Env:OF_QUEST_EOBJ_CAST, Env:OF_QUEST_EOBJ_SPAWN, Env:OF_QUEST_EOBJ_SPAWN_HANDLER, Env:OF_QUEST_BATTLE, Env:OF_QUEST_EVENT_ENEMIES, Env:OF_QUEST_EMOTE, Env:OF_QUEST_TRIAL, Env:OF_QUEST_ALLOW_HANDOVER -ErrorAction SilentlyContinue
   ```
4. 記錄位置：`work\original-client-run\logs\`，規則端 `play-<stamp>-rules.log`，前端 `play-<stamp>-front.log` 與同場的 `lobby-b-<數字>-play.log`（事件記錄在後者，兩個都搜尋）。
5. 直接移動的測試輔助 `travel to <區> [x y z]` **只能從控制檔下**（`Program.cs` 的 TRAVEL TESTAID；前端的 `/say` 不會轉送這個指令，打在聊天欄沒有作用）。遊戲執行中，在另一個 PowerShell 視窗：

   ```powershell
   Add-Content 'D:\Download\remake\work\original-client-run\logs\play-control.txt' 'travel to 148 -127.0 4.1 -44.3'
   ```

   聊天欄回 `travel to 148 refused: ...` 或 `not served` 時記下原文，改用走的或乙太之光。`setlevel`、`questgrant` 則是在聊天欄用 `/say`。

開啟任何一個開關後，前端建立事件流程時會記：

```
STATION quest 65913 蒼月茸的威脅: closed capabilities ['eobj-interact'] waived for this session (OF_QUEST_EOBJ); steps unblocked [1]; TRIAL, never played in the client
EVENTS stations trial switches on: OF_QUEST_EOBJ=1 ...
```

規則端（只有 `OF_QUEST_BATTLE` 或 `OF_QUEST_EVENT_ENEMIES` 開著時）：

```
STATION TRIAL switches on: ...; engineering trial, never run live (no quest battle is served: prompt = refused, aid-win = TEST AID win without a fight)
```

| 看到 | 意思 |
| --- | --- |
| `STATION quest <id> is not installed: add it to OF_QUEST_TRIAL on both sides` | 忘了設 `OF_QUEST_TRIAL` |
| `STATION quest <id> stays closed: also needs OF_...` | 這個任務還缺另一個開關 |
| `STATION switches ignored: the trial routes need OF_SCENES_NEW=1` | 忘了 `OF_SCENES_NEW=1` |
| 前端完全沒有 `STATION` 開頭的記錄 | 開關沒傳到前端（不是同一個視窗啟動） |

## 3. A 場：事件物件（65913「蒼月茸的威脅」，黑衣森林中央林區 148）

這是最重要的一場：它回答「點物件時客戶端送什麼」。

```powershell
$env:OF_SCENES_NEW = '1'; $env:OF_QUEST_TRIAL = '65913,65915'; $env:OF_QUEST_EOBJ = '1'
$env:OF_QUEST_TEST_AID = '1'; $env:OF_OWNER_TEST = '1'; $env:OF_SCENE_PROBE = '1'
.\Play-Original.cmd -State <副本資料夾>
```

1. 進遊戲後：`/say setlevel 10`（已 10 級以上可略），`/say questgrant 65912`。
2. 到 148 找「歐夏・嘉布」（約 -127.0, 4.1, -44.3）。走過去，或用控制檔的測試輔助直接到位（見第 2 節第 5 點）：`travel to 148 -127.0 4.1 -44.3`。
3. 對話接下「蒼月茸的威脅」。**預期**：接任務場景播完，任務日誌出現該任務，目標是調查 4 個「蒼月茸」。
4. 四個物件的位置（MEASURED-static，npcs/148.json）：(-189.2, 30.4, -98.8)、(-164.1, 23.0, -86.2)、(-151.2, 14.4, -73.0)、(-169.3, 18.6, -72.1)。走過去，看有沒有可點的「蒼月茸」。
5. 點其中一個。

| 看到 | 記錄 | 意思／下一步 |
| --- | --- | --- |
| 物件可點，點了之後播一段訊息，任務目標變成 1/4 | 前端 `EVENTS station eobj: seq 1, plan [...]`、送出 `quest-op ... "op": "interact"`；規則端回 accepted | 載體假設成立。把四個都點完，目標應變成去找「希歐多爾」(-193.2, 56.3, -116.5) 回報；回報後任務完成。再接 65915 試第 6 步 |
| 物件可點，點了沒反應 | 前端沒有 `station eobj` | 看 `SCENEPROBE` 或 `UNHANDLED`／`C2S` 記錄客戶端送了什麼操作碼（可能是 994 或別的），**把那一行原文回報**。這代表載體不是 766 |
| 有 `station eobj: ...; started and finished` | 冒號後面是原因（`quest is not active`、`no interaction for this object at seq 1` 等） | 回報原文 |
| 有 `target type N`（N 不是 1） | 目標高位的型別和假設不同，但仍解析成功 | 記下 N |
| 點了播訊息但目標沒增加 | 規則端回 `accepted: false`，前端記 `refused: <原因>` | 回報原因 |
| 根本看不到物件 | — | 關掉遊戲，加 `$env:OF_QUEST_EOBJ_SPAWN = '1'` 重來（前端會記 `STATION object spawn '蒼月茸' ...`）。仍看不到再加 `$env:OF_QUEST_EOBJ_SPAWN_HANDLER = '0'` |
| 開了 `OF_QUEST_EOBJ_SPAWN` 後出現**兩個**重疊的物件 | — | 客戶端本來就會顯示，只是位置或時機和預期不同；關掉這個子開關 |
| 播訊息後畫面卡住不能動 | 前端最後一筆是 `EventPlay` 沒有後續 | 客戶端沒有送場景回傳；回報場景編號。重登可恢復 |

6. （選做）65915「潛入牧場的黑影」：65913 完成後找「希歐多爾」接，先和「洛茲琳」(-125.2, 4.2, -43.6) 對話，再調查「陌生的皮袋」(-95.4, 3.5, -150.8)。旁邊的「篝火的殘跡」(-98.5, 3.9, -145.3) 只播訊息不算目標。**預期**：皮袋調查後進到回報步驟。
7. （選做）施法條：關掉遊戲，加 `$env:OF_QUEST_EOBJ_CAST = '3'`，用另一個存檔副本重做第 1–5 步。

| 看到 | 意思 |
| --- | --- |
| 點物件後出現 3 秒的讀條，讀完才播訊息 | 封包假設成立。記下讀條上的文字與角色動作 |
| 沒有讀條，等 3 秒後播訊息 | ActorControl 類別 3 對自己的角色無效或參數不對（前端有 `station eobj: event-action cast bar row 1 for 3.0 s`）。回報即可，功能不受影響 |
| 角色卡在讀條姿勢 | 結束封包不對；重登，關掉這個子開關 |

## 4. B 場：任務戰鬥的進場詢問（66079「海詞石窟的潛伏者」，中拉諾西亞 134）

```powershell
$env:OF_SCENES_NEW = '1'; $env:OF_QUEST_EOBJ = '1'; $env:OF_QUEST_BATTLE = 'prompt'
$env:OF_QUEST_TEST_AID = '1'; $env:OF_OWNER_TEST = '1'; $env:OF_SCENE_PROBE = '1'
.\Play-Original.cmd -State <副本資料夾>
```

1. `/say setlevel 5`（需要時）、`/say questgrant 65999`。
2. 到 134 找「修太爾威爾恩」（約 207.3, 112.8, -222.4），接「海詞石窟的潛伏者」。
3. 到「海詞石碑」（-58.6, 27.2, -141.8）並點它。

| 看到 | 記錄 | 意思 |
| --- | --- | --- |
| 出現「是否開始任務戰鬥」之類的詢問視窗 | 前端 `station eobj: seq 1, plan [3] ..., QUEST-BATTLE PROMPT (OF_QUEST_BATTLE=prompt)` | 詢問場景可播。**記下視窗文字** |
| 選「否」→ 視窗關閉、可以移動 | 沒有 `quest-op` | 正常 |
| 選「是」→ 視窗關閉、可以移動、聊天欄出現一行說明、任務不變 | 前端送 `"op": "battle-enter", "questBattleId": 35`；規則端 `quests: quest battle 35 of quest 66079: prompt answered Yes; entry is not served`；前端 `refused: quest-battle-entry-not-served` | 回傳值假設成立。這就是 `prompt` 模式的完整預期 |
| 選「是」但沒有送 `battle-enter` | 前端記錄場景回傳的參數 | 回傳值和假設（第一個參數＝1）不同。**回報「是」與「否」各自的參數原文** |
| 選「是」後客戶端自己開始讀取或黑畫面 | — | 客戶端把場景回傳當成進場；重登並回報 |
| 沒有詢問，直接播一段文字 | — | 場景 3 不是詢問（或旗標不同）；回報 |

4. （選做）`aid-win`：關掉遊戲，把 `$env:OF_QUEST_BATTLE = 'aid-win'` 後重來。選「是」後**預期**：聊天欄出現 `TEST AID quest battle 35 ... counted as WON with no fight`，任務目標變成回報；回去找「修太爾威爾恩」可以交任務。這只驗「戰鬥之後的回報步驟」，不代表戰鬥存在。

## 5. C 場：任務專屬敵人（K1）

```powershell
$env:OF_SCENES_NEW = '1'; $env:OF_QUEST_TRIAL = '65938,69389,65951'; $env:OF_QUEST_EVENT_ENEMIES = '1'
$env:OF_QUEST_TEST_AID = '1'; $env:OF_OWNER_TEST = '1'; $env:OF_SCENE_PROBE = '1'
.\Play-Original.cmd -State <副本資料夾>
```

三個任務擇一或都做（都要 10 級）：

| 任務 | 前置（questgrant） | 發任務 | 敵人（名稱取自任務資料，MEASURED-static） | 回報 |
| --- | --- | --- | --- | --- |
| 65938「土地的希望」 | 65933 | 134「維爾克里特」(-283.7, 10.6, -249.3) | 「海岸蛞蝓」（BNpcName 962）在 134 的 (-320.9, 26.0, -526.7) | 138「利爾夫」(650.7, 7.9, 527.2) |
| 69389「其名為屈伊伯龍男爵」 | 65866 | 141「利奧弗里克」(94.5, 0.3, -272.6) | 「屈伊伯龍男爵三世」（BNpcName 328）在 141 的 (128.1, 29.6, -13.0) | 同一人 |
| 65951「不見蹤影的造船師」 | 65948；另加 `$env:OF_QUEST_ALLOW_HANDOVER = '1'` | 135「哈爾德布羅達」(-34.6, 8.9, 861.5)，再與「菲利爾斯密德」(-94.9, 2.4, 734.3) 對話 | 「盧恩族拍岸手」（BNpcName 570）在 135 的 (-147.4, 2.5, 704.9)，對話之後才出現 | 交付步驟（菲利爾斯密德）後找「阿特比爾姆」(247.4, 14.0, 611.9) |

| 看到 | 記錄 | 意思 |
| --- | --- | --- |
| 接任務（或到該步驟）後，敵人出現在上述位置，名稱正確 | 前端 `SPAWN enemy qq65938.1.3927183.1 ... BNpcName 962` | 生成成立。若人不在那一區，換區進去後才會看到 |
| 打倒後任務目標前進 | 規則端 `quest-update`；前端送 UpdateQuest | 記入成立 |
| 敵人沒出現 | 規則端沒有 `STATION TRIAL switches on` → 沒重建或變數沒傳到；有那一行但沒有 `SPAWN enemy qq...` → 回報規則端記錄裡 `quests:` 開頭的行 | — |
| 打倒後沒有前進 | 規則端 `quests:` 開頭的拒絕原因 | 回報原文 |
| 打倒同名的一般野怪 | 不應該前進 | 若前進了請回報 |
| 步驟旁的物件（65938 的「多實玉米幼苗」等、69389 的調查點） | 沒開 `OF_QUEST_EOBJ` 時點了沒反應是預期；想一起試就加 `$env:OF_QUEST_EOBJ = '1'`，它們只播訊息不算目標 | — |

65951 的 seq 2 在任務日誌有三個目標（舵輪、纜索、帆布三個物件各一），規則端在擊殺後就前進到交付步驟；物件與敵人的真正關係是 OPEN（見 codex 請求 B4）。交付步驟要交的道具沒有來源時會卡住，屬已知缺口。

## 6. D 場：表情（69393「輕快的問候」，黑衣森林東部林區 152）

```powershell
$env:OF_SCENES_NEW = '1'; $env:OF_QUEST_EMOTE = '1'
$env:OF_QUEST_TEST_AID = '1'; $env:OF_OWNER_TEST = '1'; $env:OF_SCENE_PROBE = '1'
.\Play-Original.cmd -State <副本資料夾>
```

1. `/say setlevel 21`、`/say questgrant 66251`。到 152 找「伊達」（約 22.0, -3.8, 210.0）接「輕快的問候」。
2. 依序選取「阿密希亞」(-3.8, -5.9, 217.3)、「諾蕾克希亞」(21.5, -4.6, 221.8)、「德蕾希亞」(-7.2, -8.4, 268.2)，對每一位做任務指定的表情（表情編號 11；任務日誌會寫是哪一個）。

| 看到 | 記錄 | 意思 |
| --- | --- | --- |
| 每做一次目標 +1，三位都做完後變成回報 | 前端 `STATION emote target 0x... -> ENpcBase 1000563 ...`；規則端 `quest-update` | 目標形式假設成立 |
| 角色有做表情但目標不動，前端沒有 `STATION emote target` | 前端 `CT500 emote 11 flags ... target 0x...` 那一行的目標值 | 客戶端送的目標不是實例編號；**回報那個值** |
| 有 `STATION emote target` 但不動 | 規則端 `quests:` 的拒絕原因（例如表情編號不符） | 回報原文與你用的表情 |
| 做表情後 NPC 有回應的對話場景 | — | 原版有；這裡沒有接（已知缺口） |

## 7. 回報時請附

1. 每一場的 stamp 與上面表格對到的那一列。
2. A 場：點物件當下前端記錄的前後 10 行（特別是客戶端送的操作碼與目標值）。
3. B 場：詢問視窗的文字、選「是」與「否」時場景回傳的參數。
4. 施法條有沒有出現。
5. 任何畫面卡住的情況：最後一筆送出的封包名稱。

## 8. 還原

關閉遊戲後執行第 2 節第 3 點的 `Remove-Item`。所有開關都關時，前端與規則端的封包、訊息與記錄和這一輪之前相同（工程檢查證明）。例外：試驗中接下或完成的任務、`setlevel`、`questgrant` 都已寫進那份存檔副本；不要把副本當成正式存檔。
