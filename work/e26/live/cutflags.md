# E26-cutflags 實機步驟（由擁有者操作）

狀態：本檔所有內容只經過工程檢查（.NET 與 Python 測試），**沒有任何一項在遊戲裡跑過**。代理人沒有啟動遊戲、前端或規則端，也沒有送出任何輸入。
標記：MEASURED-static＝讀本機資料得到；INFERRED＝推論或參考等級；OPEN＝未知，要靠這次實機回答；implementation_choice＝本專案自行決定的做法。
規格與評審：work/e26/specs/cutscene-flags-arrival.md（評審的更正優先）。工程說明：docs/original-client-play.md 的「E26-cutflags」。

**E26-live2（2026-12-12 第二場，docs/original-client-play.md「E26-live2」）**：A（`OF_QUEST_SCENE_FLAGS=1`）有第一個樣本：66130 場景 4（過場 188）用 0xC02，HUD 隱藏、正常返回、報酬與 Lv2，之後空白鍵仍能跳（MEASURED-live）。B（`OF_OPENING_EXIT`）沒有開：接 66105 後換到 130，座標與在 182 站的位置相同，在建築物內。模式 2 尚未試。

## 0. 這一輪有兩個獨立的開關，分兩場做

| 開關 | 誰讀 | 作用 | 預設 |
| --- | --- | --- | --- |
| `OF_QUEST_SCENE_FLAGS=1` 或 `2` | 只有前端 | A：任務場景的 EventPlay 旗標改由「每個任務每個場景」的表決定（data/original-client/quests/scene-flags.json）。`1`＝只套用會播過場動畫的場景；`2`＝再加上參考腳本用了過場條件旗標的一般場景。只在 SceneRun 路徑（`OF_SCENES_NEW=1`）有作用 | 關 |
| `OF_OPENING_EXIT=1` | 前端與規則端都要 | B：接下「冒險者入門」後，開場區→主城的換區 (1) 等接任務事件的 EventFinish 送出後才進行；(2) 抵達點改成任務自己的 PopRange，不再是「同一座標」 | 關 |

B 另外需要 `OF_OPENING=1`（角色在開場區）、`OF_QUEST_INTRO=1`（「冒險者入門」才會發出來，接任務場景 50／利姆薩 1 也是它播的）、`OF_SCENES_NEW=1`（第一個任務需要）。

**表裡每一個旗標數值都是 INFERRED**：來源是專案本機的 Sapphire 3.3 腳本副本，不是台服 7.3 的規則；只有「旗標名稱→位元」是從本機執行檔副本量到的。抵達點的 PopRange 編號是任務 Lua 自己的定義（MEASURED-static），「伺服器會把角色移到那裡」是 INFERRED；利姆薩的點只是候選。

## 1. 先知道的限制

| 項目 | 說明 | 標記 |
| --- | --- | --- |
| A 的表只管 SceneRun 路徑 | 「冒險者入門」的接任務與三個目標由 intro_tour.py 用舊的場景清單路徑播放，旗標不看這張表；那邊的旗標開關是 `OF_QUEST_INTRO_FADE_FLAGS`（見 work/e26/live/intro.md）。所以 scene 50 的旗標比較**不是**用 `OF_QUEST_SCENE_FLAGS` 做 | MEASURED-static |
| 36 個過場場景中 7 個目前播不到 | 65575/4、66899/4、66978/6、66079/4（觸發者不是該步驟的目標 NPC，或是事件物件）、66056/4、66989/14、69418/17（同一互動裡有「淡出後不淡入」的場景，不走 SceneRun）。表裡標 `reachable: false`，任何模式都不套用 | MEASURED-static |
| 新旗標 0xC02 含 FADE_OUT（0x2） | 比之前的候選 0xC01 多了「結束時淡出」。場景之後若沒有淡入，畫面可能維持黑的（E24 有前例）。黑畫面時先等 10 秒，再用 `/say scenetest finish all`（需 `OF_SCENE_PROBE=1`）或重登 | OPEN |
| 模式 2 會把 0xC02 放到 18 個報酬場景上 | 0xC02 含 HIDE_UI；報酬視窗在 HIDE_UI 之下還會不會顯示，未知。**模式 2 第一次只用 66130 的接任務（scene 1）驗證，不要拿去交任務** | OPEN |
| 過場條件旗標（0x400）期間收到 792 | 前端在施法結束／戰鬥開始結束時送的 Conditions 792 會重建伺服器條件位元，保留遮罩沒有 condition 35。主城內通常不會發生；若過場中角色突然可以移動，請記下當時在做什麼 | OPEN |
| B：利姆薩這一輪走不到 | 65644 的前置 65643 不在 playable.json。只有在 E26-testplay 的 B 場（`OF_QUEST_TRIAL=65643`）把 65643 做完之後，才有角色能接 65644。抵達點 PopRange 4127823 是候選（圖層名 QST_ManSea002_001），利姆薩接任務時到底換不換區也未知 | INFERRED／OPEN |
| B：接任務場景結束後是黑畫面 | scene 50（利姆薩 scene 1）以淡出結束。EventFinish 到換區完成之間預期是黑的；換區後有沒有正常淡入是這一場要看的 | OPEN |
| B：InitZone 的 PopRange 欄位 | 仍送 0。若抵達後鏡頭或位置看起來不對，這是下一個要試的欄位 | OPEN |
| B：場景一直不回傳 | 接任務場景不是過場動畫，沒有長時間的逾時；事件沒有結束就不會送「可以換區」，角色留在開場區。重登即可：規則端登入時會把已接任務的角色放到主城的 PopRange 點 | MEASURED（規則端工程檢查） |

建議用**新建的測試角色**與存檔副本（`.\Play-Original.cmd -State <副本資料夾>`）。

## 2. 準備（兩場相同）

1. **重建規則端**（B 場必須；A 場只動前端，但一起重建比較不會搞混）。`Play-Original.ps1` 只在 `work\original-front-build\bin\Reimagined.OriginalFront\release\Reimagined.OriginalFront.dll` 不存在時才建置，所以要照 work/e26/opening-live-steps.md 第 2 節第 1 點的方式（平常核准的重建方式）先重建。Play-Original.ps1 自己用的建置指令是這一行（在 PowerShell、專案根目錄執行；代理人依規定沒有碰 `work/original-front-build`）：

   ```powershell
   $root = 'D:\Download\remake'
   $env:DOTNET_CLI_HOME = "$root\work\engine_route\dotnet-home"; $env:NUGET_PACKAGES = "$root\work\engine_route\nuget"; $env:MSBuildEnableWorkloadResolver = 'false'
   & "$root\work\engine_route\dotnet\dotnet.exe" build "$root\src\Reimagined.OriginalFront\Reimagined.OriginalFront.csproj" -c Release --artifacts-path "$root\work\original-front-build" -m:1 -p:BuildInParallel=false
   ```

   沒重建的話：規則端記錄不會有 `OPENING exit switch on` 這一行，換區仍在接任務當下、抵達點仍是同一座標（B 場等於沒開）。

2. 記錄位置：`work\original-client-run\logs\`。規則端 `play-<stamp>-rules.log`；前端 `play-<stamp>-front.log` 與同一場的 `lobby-b-<數字>-play.log`（事件記錄以 `EVENTS ` 開頭，兩個檔都搜尋；規則端傳來的文字在前端記錄以 `RULES ` 開頭）。

## 3. A 場：每個場景的過場旗標

用烏爾達哈的第一個任務 66130「歡迎來到沙漠之都」：交任務的 scene 4 播過場動畫 188（表值 0xC02，來源是參考腳本），接任務的 scene 1 是一般對話（表值 0x80C02，只有模式 2 才套用）。一個角色只能做一次，所以每個對照組用一個新角色。

### A-1 對照組（開關關）

若 E26-opening 那一輪已經有 66130 的記錄（scene 4 以 flags 0 播放），可以直接拿來當對照，跳到 A-2。否則：

```powershell
$env:OF_OPENING = '1'
$env:OF_SCENES_NEW = '1'
$env:OF_QUEST_CUTSCENE_FLAGS = '0'
Remove-Item Env:OF_QUEST_SCENE_FLAGS, Env:OF_OPENING_EXIT, Env:OF_QUEST_INTRO -ErrorAction SilentlyContinue
.\Play-Original.cmd -State <副本資料夾>
```

### A-2 模式 1

```powershell
$env:OF_OPENING = '1'
$env:OF_SCENES_NEW = '1'
$env:OF_QUEST_CUTSCENE_FLAGS = '0'
$env:OF_QUEST_SCENE_FLAGS = '1'
Remove-Item Env:OF_OPENING_EXIT, Env:OF_QUEST_INTRO -ErrorAction SilentlyContinue
.\Play-Original.cmd -State <副本資料夾>
```

進入 182 後前端記錄應有（每次進區一行）：

```
EVENTS sceneflags: OF_QUEST_SCENE_FLAGS=1 applies 29 of 84 table rows on the SceneRun path (values INFERRED from 3.3 reference scripts; a row wins over OF_QUEST_CUTSCENE_FLAGS); code only, never run live
```

沒有這行＝開關沒傳到前端，不要繼續。

| 步驟 | 操作 | 要看什麼 | 記錄檔要找的字 | 各種結果的意義 |
| --- | --- | --- | --- | --- |
| A2-1 | 新建劍術士／格鬥士／咒術士，登入，和 **維蒙德** 對話接 66130 | 與對照組相同（scene 0→1→2，表在模式 1 不動這三個場景） | `quest 66130 seq 0: SceneRun over interaction actor 1003987 ...`；**沒有** `sceneflags: quest 66130` | 出現 `sceneflags: quest 66130 table flags {1: ...}`＝開關其實是 2 |
| A2-2 | 走到 **莫莫蒂** 交任務 | scene 4 的過場動畫：有沒有播、介面有沒有隱藏、角色能不能動、能不能跳過；播完後畫面是否正常、報酬視窗（scene 5）有沒有出來 | `EVENTS sceneflags: quest 66130 table flags {4: '0xc02'} (OF_QUEST_SCENE_FLAGS, INFERRED 3.3 reference values)`、`EVENTS scene 4 plays cutscene(s) [188] with flags 0xc02 (MEASURE M1)`、scene 4 的 `EventReturn`（狀態與經過秒數）、`SCENE hold on／off` | 見下表 |

A2-2 的結果：

| 看到的情況 | 意思 | 下一步 |
| --- | --- | --- |
| 過場動畫播完、介面在過場中隱藏、之後報酬視窗正常、任務完成 | 0xC02 在這個場景可用（第一個實機樣本） | 記下 EventReturn 的秒數，與對照組比較 |
| 與對照組（flags 0）看起來完全一樣 | 旗標對這個場景沒有可見差別，或客戶端自己處理 | 記錄即可；表的價值待其他場景判斷 |
| 過場播完後畫面維持黑的，但記錄有 EventReturn 與 EventFinish | FADE_OUT（0x2）需要後續的淡入，scene 5 沒有提供 | 回報；之後這類「後面接報酬場景」的列要去掉 0x2 |
| 過場沒有播，EventReturn 幾百毫秒內就回來 | 與旗標無關（E16 的 M1 也發生過：存檔狀態不對） | 回報 EventReturn 的原始參數與狀態 |
| EventReturn 狀態非 0 | 客戶端自己中止了場景 | 回報整段記錄；這個旗標組合不可用 |
| 過場中角色可以移動或被打 | 0x400 沒有生效，或被 792 清掉 | 回報過場期間前端記錄裡所有 `792` 相關的行 |

### A-3 模式 2（只驗接任務的 scene 1）

```powershell
$env:OF_QUEST_SCENE_FLAGS = '2'      # 其餘與 A-2 相同
.\Play-Original.cmd -State <副本資料夾>
```

前端記錄的那一行會變成 `OF_QUEST_SCENE_FLAGS=2 applies 49 of 84 table rows`。

| 步驟 | 操作 | 要看什麼 | 記錄檔要找的字 | 各種結果的意義 |
| --- | --- | --- | --- | --- |
| A3-1 | 新建角色，和 **維蒙德** 對話接 66130 | scene 1（維蒙德的對話）是否照常播完並回傳、能不能跳過（0x80C02 含 DISABLE_SKIP）、介面是否隱藏、結束後畫面是否正常、scene 2 是否接著播 | `EVENTS sceneflags: quest 66130 table flags {1: '0x80c02'} ...`、scene 0／1／2 的 `EventPlay` 與 `EventReturn`、最後一個 `EventFinish` | 正常播完＝這類「一般場景＋過場條件」的列可以進一步試；scene 1 後黑畫面或 scene 2 沒出來＝模式 2 對一般場景不可用，回報後維持模式 1 |
| A3-2 | **不要**在模式 2 下交任務。關閉遊戲，改回模式 1 或關閉開關再交 | — | — | 模式 2 下 66130 的 scene 4 仍是 0xC02，但其他任務的報酬場景會帶 HIDE_UI，尚未驗證 |

## 4. B 場：開場區離開的時機與抵達點

```powershell
$env:OF_OPENING = '1'
$env:OF_SCENES_NEW = '1'
$env:OF_QUEST_CUTSCENE_FLAGS = '0'
$env:OF_QUEST_INTRO = '1'
$env:OF_OPENING_EXIT = '1'
Remove-Item Env:OF_QUEST_SCENE_FLAGS -ErrorAction SilentlyContinue      # 兩個開關分開驗，這一場不開 A
.\Play-Original.cmd -State <副本資料夾>
```

啟動後規則端記錄應有（在 `OPENING switch on` 之後）：

```
OPENING exit switch on (OF_OPENING_EXIT=1): 7 quests with an arrival PopRange (65621->132@2280858,65644->128@4127823,65659->132@2280858,65660->132@2280858,66104->130@4110794,66105->130@4110794,66106->130@4110794); the move waits for the front's "opening exit ready" when the front asks for it; [INFERRED arrival points] code only, never run live
```

進入開場區後前端記錄應有：

```
EVENTS opening exit: OF_OPENING_EXIT=1, accepts ask the rules host to hold the opening exit until the event is finished; code only, never run live
```

| 看到的情況 | 意思 |
| --- | --- |
| 兩行都有 | 可以繼續 |
| 只有前端那行 | 規則端沒重建或變數沒傳到。可以繼續玩但 B 沒有生效：換區仍在接任務當下、抵達同一座標（前端不會送任何多餘指令） |
| 只有規則端那行 | 前端沒有變數。換區仍在接任務當下，但抵達點已是 PopRange（不會卡住） |
| 都沒有 | 開關沒設到，重來 |

### 烏爾達哈（主要驗證）

| 步驟 | 操作 | 要看什麼 | 記錄檔要找的字 |
| --- | --- | --- | --- |
| B-1 | 新建劍術士／格鬥士／咒術士，完成 66130（維蒙德→莫莫蒂） | 與 E26-opening／E26-intro 相同 | — |
| B-2 | 再和 **莫莫蒂** 對話，接受「冒險者入門」 | scene 0（接受視窗）→ scene 50（莫莫蒂的說明，結尾淡出）。scene 50 結束後畫面預期是黑的 | 前端 `intro: quest 6610x offer scene 0 (accept scene 50 follows on [1])`、scene 50 的 `EventReturn` |
| B-3 | 等待，不要按任何鍵 | 多久之後進入主城（TerritoryType 130）；進去後畫面有沒有正常淡入 | 順序應為：前端 `EventFinish` → 前端 `OPENING exit: the host holds the move of quest 6610x to city 130 (PopRange 4110794) until the accept event is finished` → 前端 `OPENING exit: quest 6610x event is closed (EventFinish was in the step of the quest-result): "opening exit ready" sent to the rules host` → 規則端 `OPENING exit pending: quest 6610x 冒險者入門 accepted in 182; ...` 與 `OPENING exit: quest 6610x after the front's ready: <角色> 182 -> city 130 at (22.20,7.00,-82.88) facing -0.257, PopRange 4110794 [...]` |
| B-4 | 進入 130 後看位置 | 角色應在流沙屋內、莫莫蒂櫃台前約 4 公尺，座標約 (22.2, 7.0, -82.9)，面向約 -0.26（弧度，規則端座標系）。腳在地面上、沒有卡在物件裡。任務日誌有「冒險者入門」，目標是三個設施 | 規則端 `TRAVEL`／`zone` 相關行的座標；前端 `RULES` 行 |
| B-5 | 看莫莫蒂 | 主城版的莫莫蒂（1001353）在櫃台；開場區版的不見了 | — |
| B-6 | 登出再登入 | 回到 130 的同一個 PopRange 點 | 規則端 `CHARAMAKE selected ... territory 130 at (22.20,7.00,-82.88) existing` |

B-3／B-4 的結果：

| 看到的情況 | 意思 | 下一步 |
| --- | --- | --- |
| 黑畫面一兩秒內進入 130，淡入正常，位置在櫃台前 | 時機與抵達點都可用（第一個實機樣本）；PopRange 的用途仍是 INFERRED，但與畫面相符 | 記下 scene 50 回傳到進區的秒數、抵達座標與面向 |
| 進入 130 但畫面一直是黑的 | scene 50 的淡出沒有被換區解除 | 回報；下一步試 `OF_QUEST_INTRO_FADE_FLAGS`（intro.md 第 5 節）或在 InitZone 帶 PopRange |
| 進入 130 但位置或面向明顯不對（卡在牆裡、背對櫃台、掉到樓下） | PopRange 的位置可用但面向換算錯，或這個 PopRange 不是這個用途 | 回報座標與畫面；關掉 `OF_OPENING_EXIT` 可回到同一座標的做法 |
| 一直停在黑畫面的 182，沒有換區 | 前端沒有送出指令：看前端有沒有 `OPENING exit: the host holds ...`。沒有＝規則端沒有回 pending（規則端沒重建）；有但沒有 `"opening exit ready" sent`＝事件沒有結束 | 重登（規則端會把角色放到 130 的 PopRange 點，記錄 `OPENING exit (login repair)`），回報兩邊記錄 |
| 換區發生在 scene 50 播放中 | 規則端沒有延後：前端記錄的 accept 應帶 `deferExit`；規則端應有 `OPENING exit pending`。若規則端寫的是 `at accept (the front did not ask to wait)`＝前端沒有開關 | 檢查變數後重來 |
| 前端記錄出現 `RULES unknown command opening exit ready` | 不應發生（前端只在規則端回 pending 後才送） | 回報兩邊記錄 |

### 格里達尼亞

新建槍術士／弓術士／幻術士，完成 65575 後向 **繆恩** 接「冒險者入門」（65621／65659／65660）。預期與烏爾達哈相同，抵達 132 的 (28.9, -8.0, 115.1)，在繆恩櫃台前約 5 公尺，面向約 -1.57。規則端 `... 183 -> city 132 at (28.85,-8.00,115.08) facing -1.569, PopRange 2280858 [...]`。
注意：PopRange 2280858 在圖層 `LVD_zone_01`（同圖層有 7 個 PopRange，是一般的區域圖層，不是任務專用圖層），用途的把握比烏爾達哈低。

### 利姆薩（這一輪不做；列出來只為了說明之後怎麼驗）

需要一個已完成 65643 的斧術士角色，而 65643 只能在 E26-testplay 的試驗開關 `OF_QUEST_TRIAL=65643` 下完成。**`OF_QUEST_INTRO=1` 與 `OF_QUEST_TRIAL` 同時開的組合沒有任何工程檢查**（testplay 的實機步驟還要求先清掉前者），所以這一輪不要做。等該組合有檢查之後，在 181 上層向 **巴德龍** 接 65644：scene 0 → scene 1（結尾淡出）→ 預期換到 128 的 (14.8, 40.1, -4.5)，巴德龍前約 6 公尺，面向約 1.91。
這一項完全是候選：請特別記錄「客戶端看起來是否期待換區」（例如換區後 NPC／場景是否重複載入、或其實留在 181 才正常）。

## 5. 還原

1. 關閉遊戲。
2. `Remove-Item Env:OF_QUEST_SCENE_FLAGS, Env:OF_OPENING_EXIT -ErrorAction SilentlyContinue`（或開新的 PowerShell 視窗）。
3. 關閉後：
   - A：前端完全走原本路徑（`OF_QUEST_CUTSCENE_FLAGS` 照舊）。表不會被讀取。沒有任何存檔影響。
   - B：換區回到 E26-opening 的做法（接任務當下、同一座標）。已經用 PopRange 點存檔的角色不受影響（只是一個主城內的存檔位置）。
   - 「接了任務但還沒換區」的角色（B 場中途斷線）：`OF_OPENING=1` 時下次登入會被放到主城。`OF_OPENING_EXIT` 開＝PopRange 點（有規則端工程檢查）；`OF_OPENING_EXIT` 關＝同一座標（E26-opening 既有的登入修復，這個「先開後關」的組合只讀過程式、沒有專屬檢查）。
4. 程式面：兩個開關的掛點都在 `sft is not None`／`oex is not None and oex.on()`／`openingExit is not null` 判斷之後。未提交任何 git 變更。

## 6. 回報時請附

- 本場 stamp、建置時間、設定的環境變數。
- A：每個對照組 scene 4（與模式 2 的 scene 1）的 `EventPlay`／`EventReturn` 行與經過秒數、畫面描述（介面是否隱藏、能否跳過、播完後是否黑畫面）。
- B：從 scene 50 的 `EventReturn` 到進區完成之間，前端與規則端的全部記錄行；抵達後的畫面（位置、面向）；登出再登入後的位置。
- 任何黑畫面：當下前端記錄最後 40 行。
- 刪去個人路徑與帳號資訊。
