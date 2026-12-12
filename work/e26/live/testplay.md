# E26-testplay 實機步驟（由擁有者操作）

狀態：本檔所有內容只經過工程檢查（.NET 與 Python 測試），**沒有任何一項在遊戲裡跑過**。代理人沒有啟動遊戲、前端或規則端，也沒有送出任何輸入。
標記：MEASURED-static＝讀本機資料得到；INFERRED＝推論或參考等級；OPEN＝未知，要靠這次實機回答。
規格與評審：work/e26/specs/limsa-65643-testplay.md（評審的更正優先）。工程說明：docs/original-client-play.md 的「E26-testplay」。

## 0. 這一輪有兩個開關，分兩場做

| 開關 | 誰讀 | 作用 | 預設 |
| --- | --- | --- | --- |
| `OF_SCENE_PROBE=1` | 只有前端 | 測試輔助「場景試播」：`scenetest` 指令（/say 或控制檔），以及把客戶端每一個事件開始／場景回傳／yield 連同原始參數記下來 | 關 |
| `OF_QUEST_TRIAL=65643` | 前端與規則端都要 | 利姆薩第一個任務 65643「歡迎來到海洋之都」以**試驗**身分發出。中段場景順序是 INFERRED（參考等級），**不在** playable.json | 關 |

兩者都還需要 `OF_OPENING=1`（角色才會在 181）與 `OF_SCENES_NEW=1`（帶過場動畫的任務只走 SceneRun 路徑）。

**順序：先做 A 場（只開試播），看完結果再做 B 場（試驗任務）。** A 場第 4 步（古雷海法爾「乘坐／不乘坐」的回傳值）決定 B 場的 seq 1 能不能信。

## 1. 先知道的限制

| 項目 | 說明 | 標記 |
| --- | --- | --- |
| scene 11（過場動畫 202）由誰觸發 | 產生器的對位是 seq 1 的事件物件 2001680，參考實作是 seq 255 的巴德龍、接在 scene 12 之前。試驗採用後者。**就算 B 場 11→12 播得很順，這一點仍是 INFERRED**：場景是伺服器選的，兩種假設下都會成功。唯一能反駁的觀察是「客戶端在 seq 1 對 2001679／2001680 送出事件開始」（見 A-1、B-2 要找的記錄） | INFERRED |
| 升降梯移動方式 | 目的地 PopRange 4127803（10.234, 40.000, 14.455）是 MEASURED-static。移動方式是本專案的第一個嘗試：原地 ActorSetPos。參考實作是對 181 的換區請求。角色可能掉落或卡住。E26-fix：移動改由規則端執行（前端送 `trial move 65643`，規則端移動自己的位置、存檔、再回 `warp`），所以在上層重新登入會回到上層 | OPEN |
| 「不乘坐」的回傳形狀 | INFERRED：乘坐＝第一個值 1。不乘坐可能是 0、空的、或非零狀態。空回傳由試驗的防護擋住（不推進），但若**乘坐也回空的**，seq 1 就推不動 | OPEN（A-4 回答） |
| scene 1 結尾淡出 | scene 1 最後是 FadeOut，目前以 flags 0 播放。之後畫面是否維持黑的 | OPEN（A-3、B-1） |
| 開場的封閉範圍 | 接任務後走 57 公尺到升降梯，客戶端會不會把角色拉回 | OPEN（B-2） |
| 完成後**不會**接到下一個任務 | 65644「冒險者入門」帶 `attune` 能力，這個試驗不提供；65645 未列入。完成 65643 後角色留在 181。（`OF_QUEST_INTRO=1` 是另一個階段的開關，見 work/e26/live/intro.md；本檔的步驟不開它） | MEASURED-static |
| seq 255 再搭升降梯（scene 13） | 沒有提供。到上層後如果從上層掉下去：在控制檔下 `trial move 65643`（任務還在 seq 255 時規則端會再移一次並存檔；E26-fix），或用 `scenetest goto 10.2 40.0 14.5`（所以 B 場也開著 `OF_SCENE_PROBE=1`） | 已知缺口 |
| 兩個事件物件 2001679／2001680 | 試驗不處理。若客戶端對它們送出對話，前端只會開始後立刻結束 | 已知缺口 |
| 試播是測試輔助 | 試播的報酬／接受場景**不會**送任何規則端操作，任務狀態不變。`scenetest journal` 只改客戶端的任務日誌封包，規則端不知道。兩者都不算驗收證據 | — |
| 存檔殘留 | B 場會把 65643 寫進角色的任務記錄。之後關掉開關，該角色的日誌裡會有一個規則端不認得的任務（接了沒交時）或一個已完成的記錄。**請用新建的測試角色與存檔副本** | MEASURED（規則端工程檢查：關掉開關後 `talk` 回 `unknown-quest`） |

## 2. 準備（兩場相同）

1. **重建規則端**（B 場必須；A 場只用前端，但一起重建比較不會搞混）。`Play-Original.ps1` 只在 `work\original-front-build\bin\Reimagined.OriginalFront\release\Reimagined.OriginalFront.dll` 不存在時才建置，所以要照 work/e26/opening-live-steps.md 第 2 節第 1 點的方式（平常核准的重建方式）先重建。Play-Original.ps1 自己用的建置指令是這一行（在 PowerShell、專案根目錄執行；代理人依規定沒有碰 `work/original-front-build`）：

   ```powershell
   $root = 'D:\Download\remake'
   $env:DOTNET_CLI_HOME = "$root\work\engine_route\dotnet-home"; $env:NUGET_PACKAGES = "$root\work\engine_route\nuget"; $env:MSBuildEnableWorkloadResolver = 'false'
   & "$root\work\engine_route\dotnet\dotnet.exe" build "$root\src\Reimagined.OriginalFront\Reimagined.OriginalFront.csproj" -c Release --artifacts-path "$root\work\original-front-build" -m:1 -p:BuildInParallel=false
   ```

2. 用存檔副本：`.\Play-Original.ps1 -State <副本資料夾>`，並在角色列表**新建**斧術士或巴術士（利姆薩）。
3. 記錄位置：`work\original-client-run\logs\`。規則端 `play-<stamp>-rules.log`；前端 `play-<stamp>-front.log` 與同一場的 `lobby-b-<數字>-play.log`（事件與場景記錄，兩個都搜尋）。
4. 指令輸入方式（兩種都可以）：
   - 遊戲內 `/say scenetest ...`（前端會把聊天文字轉成小寫，十六進位寫 `0xc02` 即可）。
   - 在 `work\original-client-run\logs\play-control.txt` 末尾加一行 `scenetest ...`。

## 3. A 場：只開場景試播

```powershell
$env:OF_OPENING = '1'
$env:OF_SCENES_NEW = '1'
$env:OF_QUEST_CUTSCENE_FLAGS = '0'
$env:OF_SCENE_PROBE = '1'
Remove-Item Env:OF_QUEST_TRIAL -ErrorAction SilentlyContinue
Remove-Item Env:OF_QUEST_INTRO, Env:OF_QUEST_INTRO_FADE_FLAGS, Env:OF_QUEST_INTRO_TRADE_AID -ErrorAction SilentlyContinue   # 沿用 intro 那一場的視窗時要清掉
.\Play-Original.ps1 -State <副本資料夾>
```

進入 181 後，前端記錄應有一行 `SCENEPROBE on (OF_SCENE_PROBE=1): TEST AID. ...`（收到客戶端第一個封包時印出）。沒有這行＝開關沒傳到前端，不要繼續。

指令一覽：

```
scenetest play <任務編號或 handler> <scene[,scene…]> [flags=<值[,值…]>] [target=<ENpcBase｜0x物件 id｜player>] [type=<事件類型>] [hold]
scenetest journal <任務編號> <seq> [slot]        只送任務日誌封包（預設第 29 格），規則端不知道
scenetest journal clear [slot]
scenetest goto <x> <y> <z> [rot]                 把角色放到本區座標（ActorSetPos）
scenetest finish [all]                           結束試播開啟的事件（all：所有開啟的事件），畫面卡住時用
scenetest status
```

每次試播，前端記錄會有：`SCENEPROBE play handler 0x1006b (65643) scenes [...] flags [...] target 0x... (...)`，客戶端每個回覆一行 `SCENEPROBE return op=<n> handler=0x1006b scene=<s> status=0x<..> params=[...] session=probe dt=<秒>`。**請把這些行原樣交回**；`params` 是去掉任務尾值之前的原始值，`status` 非 0 表示客戶端自己中止了場景。

| 步驟 | 操作 | 要看什麼 | 記錄檔要找的字 | 各種結果的意義 |
| --- | --- | --- | --- | --- |
| A-1 | 登入後先不要動，再在出生點附近走幾步（兩個無名事件物件在 (-57.4, 18.0, 0.1) 與 (-35.1, 20.0, 0.0)，出生點在兩者之間） | 有沒有任何提示或互動 | `SCENEPROBE start kind=...` 的每一行；特別是 `= eobj 2001679` 或 `= eobj 2001680`、`kind=WithinRange?`、`kind=OutsideRange?`、`kind=EnterTerritory?` | 出現 eobj 2001680 的事件開始＝產生器的對位（事件物件觸發 scene 11）有依據，B 場的 seq 255 順序要重想；完全沒有＝與試驗的假設相容（仍是 INFERRED）。範圍／進區類的開始屬於開場腳本，記下 handler 與 arg 供另一階段使用 |
| A-2 | 和 **利斯弗洛** 對話一次（這一場沒開試驗） | 不會發任務 | `quest 65643 has no plan (not in playable.json): started and finished` | 這是關閉試驗時的既有行為 |
| A-3 | 站在利斯弗洛旁，依序：`scenetest play 65643 1 target=1001028`、看完後 `scenetest play 65643 1 flags=0x2 target=1001028`、再 `scenetest play 65643 1 flags=0xc02 target=1001028` | scene 1 是利斯弗洛的五句對話，結尾淡出。每次看完：畫面是否維持黑的？能否操作？ | 每次一行 `SCENEPROBE return ... scene=1 status=... params=[...]`，之後 `CONDITIONS 792 sent` | status 0、畫面恢復＝flags 0 可用。status 0 但黑屏＝需要旗標或後續場景（B 場接任務時緊接 scene 2，可能自己恢復）；輸入 `scenetest finish`，仍黑就重登。**status 0x40**＝客戶端不認得「不在日誌裡的任務」的場景：先 `scenetest journal 65643 0` 再重試，並記下這個結果（決定以後試播是否一律要先 journal） |
| A-4 | 走到 **古雷海法爾**（約 11.2, 21.0, 13.3；被拉回或走不到就 `scenetest goto 11.2 21.0 15.3`，卡在物件裡再換附近座標）。`scenetest journal 65643 1`，然後 `scenetest play 65643 5 target=1002732` 選 **乘坐**；再播一次選 **不乘坐** | 兩句對話＋「乘坐／不乘坐」選單。試播不會移動角色 | 兩行 `SCENEPROBE return ... scene=5 status=... params=[...]` | **乘坐 `params=[1, x, y]`**＝符合推論。**不乘坐**：`[0, x, y]`＝正常不推進；`status` 非 0＝當作中止，不推進；`[x, y]`（只有兩個尾值）或 `[]`＝空回傳，B 場靠試驗防護擋住（會印 `TRIAL guard`）。**若乘坐不是 1 開頭（例如也是空的）**：B 場的 seq 1 推不動，做到 B-2 為止並回報 |
| A-5 | `scenetest goto 10.2 40.0 14.5`（上層升降梯口），走到 **巴德龍**（約 20.3, 40.2, -6.1）。`scenetest journal 65643 255`，`scenetest play 65643 11 flags=0 target=1002697 hold` | 過場動畫 202 是否播放？內容是否為沉溺海豚亭巴德龍的登記場景？播完畫面是否正常？ | `SCENEPROBE play ... scenes [11] flags ['0x0'] ... hold`、`SCENE hold on (scenetest)`、`SCENEPROBE return ... scene=11 status=... dt=<秒數>`、之後 `SCENE hold off (scenetest probe closed)` | 播放且 status 0＝flags 0 可播。沒播、立刻回傳＝記下 status；再試 `flags=0xc01` 與 `flags=0xc02`（同一行指令換數值）。黑屏不回來＝`scenetest finish`，不行就重登。動畫內容若明顯不是巴德龍的登記場景，B 場的 seq 255 順序有問題，請回報內容 |
| A-6 | `scenetest play 65643 11,12 flags=0,0 target=1002697`（把 A-5 測到可用的旗標填在第一個值） | scene 11 之後接報酬視窗（scene 12）。視窗裡按完成或取消都可以，**不會**真的給報酬 | 兩行 return（scene=11、scene=12）與一個 `EventFinish`；scene 12 的 `params` | scene 12 按完成的 `params=[1, ...]`＝符合既有規則。報酬視窗在黑畫面上＝scene 11 需要不同旗標 |
| A-7 | `scenetest journal clear`，關閉遊戲 | — | `SCENEPROBE journal clear slot 29` | 日誌封包只在客戶端，重登也會消失 |

畫面卡住時：`scenetest finish`（或 `scenetest finish all`）；`scenetest status` 會列出還開著的事件。都沒用就重登。

## 4. B 場：試驗任務 65643

A-4 的結果符合「乘坐＝1 開頭」才做完整流程；否則只做到 B-2。

```powershell
$env:OF_OPENING = '1'
$env:OF_SCENES_NEW = '1'
$env:OF_QUEST_CUTSCENE_FLAGS = '0'      # A-5 若量到 0xC01 才能播，這裡改成 0xC01（既有開關只接受 0 或 0xC01）；若只有 0xC02 才能播，這一輪的試驗播不了 scene 11，做到 B-4 並回報
$env:OF_SCENE_PROBE = '1'               # 留著：記錄原始回傳，並保留 scenetest goto / finish
$env:OF_QUEST_TRIAL = '65643'
Remove-Item Env:OF_QUEST_INTRO, Env:OF_QUEST_INTRO_FADE_FLAGS, Env:OF_QUEST_INTRO_TRADE_AID -ErrorAction SilentlyContinue   # 沒清掉的話 B-6 可能變成發出 65644 並換到 128（這個組合沒有任何檢查）
.\Play-Original.ps1 -State <副本資料夾>
```

可以沿用 A 場的角色（A 場沒有改到規則端的任務狀態），或再新建一個。

啟動後先確認兩邊都拿到開關：

- 規則端記錄：`QUEST TRIAL: 65643 歡迎來到海洋之都 added (INFERRED scene order, OF_QUEST_TRIAL); never played in the client` 與 `QUEST TRIAL: rules load ...\quest-trial\playable.json (188 quests = playable.json + 65643); playable.json itself is unchanged`。
- 前端記錄（進區後）：`TRIAL quest 65643 歡迎來到海洋之都 added to the offer list (OF_QUEST_TRIAL=65643): scene order INFERRED, ...`。
- 規則端沒有這兩行＝dll 沒重建或變數沒傳到；此時接任務會被拒絕，規則端記錄 `quests: accept 65643 refused: unknown-quest`。停下來重建。
- 前端出現 `TRIAL OF_QUEST_TRIAL=65643 ignored: trial quests need OF_SCENES_NEW=1`＝忘了設 `OF_SCENES_NEW`。

| 步驟 | 操作 | 應該看到 | 記錄檔要找的字 | 各種結果的意義 |
| --- | --- | --- | --- | --- |
| B-1 | 和 **利斯弗洛** 對話，接受任務 | scene 0（接受視窗）→ scene 1（對話，結尾淡出）→ scene 2（任務接受），任務進日誌，目標「和烏鴉之梯前的古雷海法爾對話」，可以操作 | 前端：`quest 65643 seq 0: SceneRun over interaction actor 1001028 (structure), plan [0, 1, 2]`，三個 `SCENEPROBE return`（scene 0 的 params 以 1 開頭），一個 `EventFinish`；規則端沒有 `refused` | 黑屏停在 scene 1 之後＝scene 1 的旗標問題（對照 A-3），`scenetest finish` 後看任務是否已在日誌。`unknown-quest`＝見上 |
| B-2 | 走向升降梯前的 **古雷海法爾**（約 57 公尺） | 能不能走到？有沒有被拉回出生點附近、或出現開場的提示？ | `SCENEPROBE start kind=OutsideRange?`／`WithinRange?` 行；若有對事件物件的對話：`quest 65643 seq 1: nothing to do with NPC None`；範圍封包另有 `unhandled-event ... kind WithinRange?/OutsideRange?` | 被拉回＝開場封閉範圍還在，需要開場腳本那一階段；用 `scenetest goto 11.2 21.0 15.3` 繼續並回報。出現 `nothing to do with NPC None`＝客戶端確實對事件物件送了對話，這是反駁 scene 11 推論的證據，請交回前後 20 行 |
| B-3 | 和古雷海法爾對話，先選 **不乘坐** | 對話結束，任務不變，角色不動 | `talk scene 5 returned [...]: not a Yes, step not advanced`，或 `TRIAL guard quest 65643 scene 5: empty return ... not a Yes`，或 `return status 0x.. ... client aborted` | 三種都是「不推進」。若這時任務目標變成巴德龍或角色被移動＝防護失效，停止並回報 |
| B-4 | 再對話，選 **乘坐** | 目標變成「和沉溺海豚亭的巴德龍對話」；角色出現在上層升降梯口附近 (10.2, 40.0, 14.5)，站在地面上，沒有黑屏 | 規則端沒有 `quests: talk 65643 refused`；前端 `EventFinish` 之後 `TRIAL quest 65643 after seq 1: asked the rules host for the move to PopRange 4127803`，規則端 `QUEST TRIAL move: quest 65643 at seq 255: ... location saved`，前端 `WARP player -> (10.234, 40.0, 14.455) (trial move quest 65643 PopRange 4127803 (INFERRED mechanism))` | 角色掉下去、卡在物件、或位置跳回下層＝原地 ActorSetPos 不夠，要改成對 181 的換區（未做）；先在控制檔下 `trial move 65643` 或用 `scenetest goto 10.2 40.0 14.5` 繼續。有 `asked the rules host` 但沒有 `WARP` 行＝規則端沒有重建（聊天欄會有 `unknown command trial move 65643`），或規則端有一行 `QUEST TRIAL move ignored: ...`，回報那一行 |
| B-4b | （可選，E26-fix）到上層後關閉遊戲，用同樣的開關重開並登入同一個角色 | 角色出現在上層升降梯口附近 (10.2, 40.0, 14.5)，不是下層出生點 | 規則端 `select` 之後的 `entered` 座標 | 出現在下層＝存檔沒有跟著移動，回報規則端記錄；控制檔下 `trial move 65643` 可以回到上層 |
| B-5 | 走到 **巴德龍** 對話 | 過場動畫 202，接著報酬視窗（103 金幣與經驗值）在正常畫面上；按完成後任務完成 | 前端：`quest 65643 seq 255: SceneRun over interaction actor 1002697 (reference), plan [11, 12]`、`SCENE hold on (quest cutscene)`、scene 11 的 return（status 0）、`SCENE hold off`、scene 12 的 return `params=[1, ...]`、一個 `EventFinish`；規則端 `SCENE hold on/off`，沒有 `refused` | 動畫沒播＝對照 A-5 的旗標，改 `OF_QUEST_CUTSCENE_FLAGS` 重來。報酬視窗沒出現或黑屏＝`scenetest finish`，交回記錄。報酬入帳兩次＝停止並回報（工程檢查是一次） |
| B-6 | 完成後再和巴德龍對話 | **不會**出現「冒險者入門」。角色留在 181 | `quest 65644 not available (level/prerequisites)`；再點 65643 是 `quest 65643 already completed` | 這是已知限制，不是錯誤 |
| B-7 | 重登同一角色（開關不變） | 回到 181 的存檔位置（城鎮內行走不存檔；E26-fix 之後升降梯的移動有存檔，所以會回到上層升降梯口 (10.2, 40.0, 14.5)），任務維持已完成 | 規則端 `CHARAMAKE selected ... territory 181 ... existing` | 任務狀態回到未完成＝存檔問題，回報 |

從上層掉回下層：`scenetest goto 10.2 40.0 14.5`。

## 5. 還原

1. 關閉遊戲（Play-Original 會一起停掉兩個服務）。
2. 在啟動用的視窗執行，或直接開新視窗：

   ```powershell
   Remove-Item Env:OF_QUEST_TRIAL, Env:OF_SCENE_PROBE -ErrorAction SilentlyContinue
   ```

3. 關閉後的狀態：
   - 沒設 `OF_SCENE_PROBE` 時，`scenetest` 這個指令不存在：/say 打了沒有任何效果，控制檔的那一行會被當成不認得的指令轉給規則端（與其他不認得的字相同）。
   - 沒設 `OF_QUEST_TRIAL` 時，利斯弗洛回到 `quest 65643 has no plan`。B 場接了沒交的角色，日誌裡會留著 65643，但推不動（規則端回 `unknown-quest`）；再開開關即可繼續。已完成的記錄不受影響。
   - 存檔副本資料夾底下會多一個 `quest-trial\`（規則端這一場載入的合併清單，每次啟動重寫），可以直接刪。專案的 playable.json 與 scenes/65643.json 沒有被改動。
4. 不想保留測試角色：用角色列表的刪除功能，或丟掉存檔副本。

## 6. 回報時請附

- 兩場各自的 stamp、建置時間、設定的環境變數。
- A 場：所有 `SCENEPROBE` 開頭的行（play／return／start），以及每一步「畫面是否正常」的一句話。
- B 場：每一步前後各 20 行的前端與規則端記錄；B-4 落地位置與 B-5 動畫內容的畫面。
- 刪去個人路徑與帳號資訊。
