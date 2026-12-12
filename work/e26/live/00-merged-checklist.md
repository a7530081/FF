# E26 合併實機清單（由擁有者操作）

這份清單把 E26 各階段的實機步驟排成一次可以連著做的順序。除了標 **MEASURED-live** 的項目，其餘只有工程檢查。
啟動一律用 `.\Play-Original.cmd`（它呼叫 Play-Original.ps1，`-State <副本資料夾>` 照樣傳過去）。PowerShell 裡先設的 `$env:OF_...` 會傳給它。`.\Play-Trial.cmd` 只等於「第 1 場的四個開關＋`OF_QUEST_SCENE_FLAGS=1`」，第二場實機用的就是它（另加 `OF_ZONELINE_RESCUE=1`）。 E27 起：先設 `$env:OF_TRIAL_SCENE_FLAGS='3'` 時，它的 `OF_QUEST_SCENE_FLAGS=1` 改為 3（對話隱藏 HUD 第 3 段，見 work/e26/live/small-aids.md）；未設＝原樣。
每一項只寫開關、做法、要看什麼、要回傳什麼；各種結果代表什麼，請看該項最後一行列出的詳細檔。
標記：MEASURED-static＝讀本機資料得到；INFERRED＝推論；OPEN＝未知，要靠這次實機回答。

## 0. 每次都要做

1. **先重建規則端**。`Play-Original.ps1` 只在 dll 不存在時才建置，所以要手動建一次（PowerShell）：

   ```powershell
   $root = 'D:\Download\remake'
   $env:DOTNET_CLI_HOME = "$root\work\engine_route\dotnet-home"; $env:NUGET_PACKAGES = "$root\work\engine_route\nuget"; $env:MSBuildEnableWorkloadResolver = 'false'
   & "$root\work\engine_route\dotnet\dotnet.exe" build "$root\src\Reimagined.OriginalFront\Reimagined.OriginalFront.csproj" -c Release --artifacts-path "$root\work\original-front-build" -m:1 -p:BuildInParallel=false
   ```

2. 開關要在**同一個 PowerShell 視窗**、執行 `.\Play-Original.cmd` **之前**設定。每一場開始前開一個新視窗（最簡單），或把上一場的 `OF_` 變數清掉。
3. 第 1–3 場、第 5 場、第 6 場用**新建的測試角色**，照常啟動。第 4、7、8、9 場用存檔副本，啟動改成 `.\Play-Original.cmd -State <副本資料夾>`（第 8 場的 E 小場例外，用新角色）。
4. 記錄在 `work\original-client-run\logs\`：規則端 `play-<stamp>-rules.log`，前端 `play-<stamp>-front.log` 與同場的 `lobby-b-<數字>-play.log`。
5. 每一場都回傳：這三個記錄檔、設了哪些開關、做到第幾步、畫面與預期不同的地方。卡住時另外附兩個前端記錄的最後 40 行。
6. 直接移動的測試輔助 `travel to <區> [x y z]` 只能從控制檔下，打在聊天欄沒有作用：

   ```powershell
   Add-Content 'D:\Download\remake\work\original-client-run\logs\play-control.txt' 'travel to 140 -482.9 17.1 -386.9'
   ```

## 1. 第 1 場：烏爾達哈，從開場到冒險者入門（最重要）

開關：

```powershell
$env:OF_OPENING = '1'; $env:OF_SCENES_NEW = '1'; $env:OF_QUEST_CUTSCENE_FLAGS = '0'; $env:OF_QUEST_INTRO = '1'
.\Play-Original.cmd
```

啟動後規則端記錄要有四行 `OPENING ...`、一行 `QUEST switches:`、一行 `INTRO switch on`。少了就是沒重建或開關沒傳到，先停下來。

| 步驟 | 做什麼 | 要看什麼 |
| --- | --- | --- |
| 1 | 新建劍術士、格鬥士或咒術士並登入 | 不黑屏；人在 182，約 (40.2, 4.0, -151.4)，面前是 **維蒙德**；腳在地面上 |
| 2 | 看四周 | 開場區的 NPC 有名牌；主城的 NPC 與乙太之光有沒有也出現（OPEN） |
| 3 | 走到出口的換區線；用一次「返回」 | 都不會離開。客戶端是停住、黑幕還是能走回來（OPEN） |
| 4 | 和維蒙德對話，接 66130「歡迎來到沙漠之都」 | 場景 0→1→2，任務進日誌 |
| 5 | 找 **莫莫蒂** 交任務 | 過場動畫、報酬視窗、任務完成 |
| 6 | 再和莫莫蒂對話，接「冒險者入門」 | 接受視窗，然後莫莫蒂的說明場景 |
| 7 | 等場景結束，不要按鍵 | 換到主城 130，有畫面、能操作；日誌有三個目標 |
| 8 | 做目標「接觸城內的乙太之光」：點城內的乙太之光 | 共鳴，說明場景，第一個目標打勾。再點一次：其他目標不變 |
| 9 | 到**烏爾達哈來生回廊（131）**找 **露露茨** 對話 | 第二個目標打勾 |
| 10 | 找 **塞塞羅加**。交道具視窗先按取消，再對話交出道具 | 取消：目標不變。交出：播市場說明，第三個目標打勾 |
| 11 | 回 130 找莫莫蒂報告 | 任務完成、有報酬。再對話不會重複給報酬 |
| 12 | 看莫莫蒂頭上有沒有下一個任務的標記 | 有或沒有都記下 |
| 13 | 登出再登入 | 回到主城，任務狀態不變 |

**E26-live2（2026-12-12 第二場，docs/original-client-play.md「E26-live2」）**：用 `.\Play-Trial.cmd` 以格鬥士走過。MEASURED-live：步驟 1（182，約 (40.2, 4.0, -151.4)）；步驟 4 只有在 506 的 arg 改成區域編號後才有對話（arg 0 時 182 全區沒有 Talk），現在這是預設，不用再下 `travel openmode arg`；在接受詢問按 Esc 會回 [0]，舊版仍播場景 1、2，已修成立即結束；步驟 5（過場 188、HUD 隱藏、報酬、Lv2，之後空白鍵仍能跳）；步驟 6–7（接 66105 後換到 130，座標與 182 站的位置相同，在建築物內；OF_OPENING_EXIT 未設）；步驟 8（乙太之光共鳴並打勾）；格鬥士的行會是 130 的伽伽魯納，商人是 131 的塞塞羅加，NpcTrade 回 [1] 並打勾（取消那一次沒有做）；步驟 11（報告、Lv3）。步驟 12、13 未做。

要回傳的記錄行：`OPENING start`、每個場景的 `EventPlay`／`EventReturn`／`EventFinish`、步驟 8 的 handler 編號、步驟 10 取消與確認兩次的回傳行（或 `intro: YIELD` 那一行）。

- 步驟 10 若視窗交不出去：前端會記 `intro: YIELD ...`，30 秒內沒有回傳就自己結束事件（`intro: quest ... released`），人可以動。把這兩行回傳，然後關掉遊戲，加 `$env:OF_QUEST_INTRO_TRADE_AID = '1'` 重來（測試輔助，不算驗收）。
- 步驟 7 黑畫面不換區：重登（規則端會把人放進主城），回傳記錄；之後做第 6 場的離場對照。
- 詳細：work/e26/opening-live-steps.md 第 3 節、work/e26/live/intro.md 第 3 節、work/codex/arr-base/live-batch.md「烏爾達哈・劍術士」。

## 2. 第 2 場：利姆薩，65643 試驗任務再接冒險者入門

開關（第 1 場的四個再加兩個）：

```powershell
$env:OF_OPENING = '1'; $env:OF_SCENES_NEW = '1'; $env:OF_QUEST_CUTSCENE_FLAGS = '0'; $env:OF_QUEST_INTRO = '1'
$env:OF_QUEST_TRIAL = '65643'; $env:OF_SCENE_PROBE = '1'
.\Play-Original.cmd
```

規則端要有 `QUEST TRIAL: 65643 ... added`。65643 的場景順序是 INFERRED。

| 步驟 | 做什麼 | 要看什麼 |
| --- | --- | --- |
| 1 | 新建斧術士或巴術士並登入 | 人在 181，約 (-47.0, 20.0, -0.1)，面前是 **利斯弗洛** |
| 2 | 和利斯弗洛對話，接 65643「歡迎來到海洋之都」 | 場景 0→1→2，任務進日誌 |
| 3 | 走向 **古雷海法爾**（約 57 公尺） | 走不走得到、有沒有被拉回（OPEN） |
| 4 | 對話，先選不乘坐 | 任務不變，人不動 |
| 5 | 再對話，選乘坐 | 人出現在上層 (10.2, 40.0, 14.5)，站在地面上 |
| 6 | 關閉遊戲，同樣開關重開，登入同一角色 | 人在上層，不是下層出生點 |
| 7 | 找 **巴德龍** 對話 | 過場動畫、報酬視窗、任務完成 |
| 8 | 再和巴德龍對話，看有沒有「冒險者入門」 | 有：接下，照第 1 場步驟 7–13 做（乙太之光在 129，再找 **布拉烏托塔** 與 **斯沃茲佈雷特**，回 128 找巴德龍）。沒有：記下那一行記錄 |

要回傳的記錄行：步驟 5 的三行（前端 `TRIAL quest 65643 after seq 1: asked the rules host`、規則端 `QUEST TRIAL move:`、前端 `WARP player`）；步驟 4 的回傳值；步驟 7 是誰開始過場動畫。

- 步驟 5 沒有 `WARP`：聊天欄有 `unknown command trial move 65643`＝規則端沒重建。
- 掉到下層：控制檔下 `trial move 65643`（任務在這一步時會再移一次）。
- 步驟 7 過場播不出來：先做第 5 場量旗標，再回來。
- 步驟 8：試驗任務與冒險者入門兩個開關一起用，沒有做過工程檢查（OPEN）。
- 詳細：work/e26/live/testplay.md 第 4 節、work/codex/arr-base/live-batch.md「利姆薩・羅敏薩・斧術士」。

## 3. 第 3 場：格里達尼亞（有時間再做）

開關與第 1 場相同。新建槍術士、弓術士或幻術士，人在 183，面前是 **貝爾特南**。

接 65575「歡迎來到森林之都」，找 **繆恩** 交任務，再接「冒險者入門」，換到 132 後做三個目標（乙太之光在 132，再到 133 找 **吉莉安** 與 **帕瑟蒙特雷**），回 132 找繆恩報告。

- 規則端有一行 `quests: accept 65575 refused: already-active` 是預期。
- 132 的繆恩若看不到，記下所在區域。
- 回傳與第 1 場相同。詳細：work/e26/opening-live-steps.md 第 4 節、work/e26/live/intro.md 第 4 節、live-batch.md「格里達尼亞・槍術士」。

## 4. 第 4 場：第三站之後的任務機制（存檔副本，一場只開一組）

每一組都另外加：`$env:OF_SCENES_NEW = '1'; $env:OF_QUEST_TEST_AID = '1'; $env:OF_OWNER_TEST = '1'; $env:OF_SCENE_PROBE = '1'`。規則端要有 `STATION TRIAL switches on`。

| 組 | 多開的開關 | 做什麼 | 要看什麼 |
| --- | --- | --- | --- |
| A 事件物件 | `OF_QUEST_TRIAL=65913,65915`、`OF_QUEST_EOBJ=1` | `/say setlevel 10`、`/say questgrant 65912`；到黑衣森林中央林區（148）找 **歐夏・嘉布** 接 65913「蒼月茸的威脅」，點四個「蒼月茸」 | 物件看不看得到、能不能點、目標有沒有 1/4 往上加 |
| B 任務戰鬥詢問 | `OF_QUEST_EOBJ=1`、`OF_QUEST_BATTLE=prompt` | `/say setlevel 5`、`/say questgrant 65999`；到中拉諾西亞（134）找 **修太爾威爾恩** 接 66079「海詞石窟的潛伏者」，點「海詞石碑」 | 有沒有詢問視窗；選是、選否各自的結果與視窗文字 |
| C 任務專屬敵人 | `OF_QUEST_TRIAL=65938,69389,65951`、`OF_QUEST_EVENT_ENEMIES=1` | 照 stations.md 第 5 節的表接任務、走到位置 | 敵人有沒有出現、名稱對不對、打倒後目標有沒有前進 |
| D 表情 | `OF_QUEST_EMOTE=1` | 照 stations.md 第 6 節，在黑衣森林東部林區（152）對 NPC 做指定表情 | 目標有沒有前進 |
| E 兩個物件任務一起裝（E27） | `OF_QUEST_TRIAL=65913,66003`、`OF_QUEST_EOBJ=1`（不設 `OF_QUEST_EOBJ_CARRIER`） | 先做 A 組的 65913，再到中拉諾西亞（134）找 **加肯特** 接 66003「芳香的陸上勇者」，點三個「潮濕的黑土」；啟動用 `.\Play-Trial.cmd -State <副本資料夾>` | 規則端沒有 `QUEST TRIAL: ... rejected`；每個任務第一次點物件的 `EOBJPROBE` 行（判斷是哪一種載體）；詳細：work/e26/live/eobj-install.md |

要回傳：前端 `station eobj`、`STATION` 開頭的行，規則端 `quests:` 開頭的行；物件點了沒反應時，那幾秒的 `UNHANDLED`／`SCENEPROBE` 行原文。

- A 組看不到物件：加 `$env:OF_QUEST_EOBJ_SPAWN = '1'` 重來。
- 走到利姆薩線後面的站時，順手記下 live-batch.md「利姆薩後續的 20 個場景觀察」列的場景編號與回傳後的階段。
- 詳細：work/e26/live/stations.md。交給 Codex 的資料缺口在 work/e26/live/stations-codex-requests.md。

## 5. 第 5 場：場景試播（量 65643 各場景）

開關：`$env:OF_OPENING = '1'; $env:OF_SCENES_NEW = '1'; $env:OF_QUEST_CUTSCENE_FLAGS = '0'; $env:OF_SCENE_PROBE = '1'`。用一個在 181 的角色（新建，或第 2 場做完的那個）。

照 testplay.md 第 3 節 A-1 到 A-7 的指令在聊天欄輸入 `/say scenetest ...`。重點三題：

1. 場景 1 用旗標 0、0x2、0xc02 各播一次，哪一個播完畫面正常。
2. 場景 5（升降梯詢問）選乘坐與不乘坐，回傳值各是什麼。
3. 場景 11（過場動畫）哪個旗標播得出來、播完畫面是否正常。

要回傳：所有 `SCENEPROBE` 開頭的行。詳細：work/e26/live/testplay.md 第 3 節。

## 6. 第 6 場：過場旗標與離開開場區的時機

三小場，都用新建的烏爾達哈角色，各做到交完 66130（第 1 場步驟 1、4、5）。

| 小場 | 開關（都含 `OF_OPENING=1`、`OF_SCENES_NEW=1`、`OF_QUEST_CUTSCENE_FLAGS=0`） | 要看什麼 |
| --- | --- | --- |
| 對照 | 不加 | 交任務的過場動畫：介面有沒有隱藏、能不能動、播完畫面是否正常 |
| 旗標表 | 加 `OF_QUEST_SCENE_FLAGS=1` | 同一段過場和對照差在哪裡。前端要有 `EVENTS sceneflags: OF_QUEST_SCENE_FLAGS=1 applies ...` |
| 離場對照 | 加 `OF_QUEST_INTRO=1`、`OF_OPENING_EXIT=1` | 接「冒險者入門」後等幾秒才換區、進 130 後有沒有正常淡入、人是不是在莫莫蒂櫃台前約 (22.2, 7.0, -82.9) |

**E26-live2（2026-12-12 第二場，docs/original-client-play.md「E26-live2」）**：「旗標表」這一格已有一個樣本（同時開了 `OF_QUEST_INTRO=1`）：66130 場景 4 用 0xC02，HUD 隱藏、正常返回、空白鍵仍能跳（MEASURED-live）。「對照」沒有再做。擁有者希望一般 NPC 對話也像原版隱藏 HUD；模式 2 尚未試（報酬視窗風險 OPEN）。

要回傳：`sceneflags:` 行、過場的 `EventReturn` 秒數、`OPENING exit` 開頭的行（兩端都有）。詳細：work/e26/live/cutflags.md。

## 7. 第 7 場：範圍封包與房間的門（西薩納蘭（140）的黃昏灣）

用控制檔到門外：`travel to 140 -482.9 17.1 -386.9`（做法見第 0 節第 6 點）。

| 小場 | 開關 | 做什麼 | 要看什麼 |
| --- | --- | --- | --- |
| 範圍，對照 | `OF_SCENE_PROBE=1` | `/say scenetest journal 66728 2`，走進 (-459.2, 24.4, -371.4) 附近停 5 秒，走出去再走進來；最後 `/say scenetest journal clear` | 有沒有卡住或黑畫面 |
| 範圍，開 | 再加 `OF_QUEST_RANGE=1` | 同上 | 前端 `RANGE client 434 ...` 行的 arg、handler、pos；客戶端送一次還是一直送 |
| 門，對照 | 不設 | 看門外有沒有可點的「進入砂之家」，點一下 | 有沒有門、點了有沒有記錄 |
| 門，開 | `OF_ROOM_WARP=1` | 點「進入砂之家」；室內走動；點「離開砂之家」；再進去後在室內關閉遊戲並重登 | 換區、站的位置、室內 NPC、出來的位置、重登後在不在室內 |

要回傳：`RANGE` 開頭的行、`ROOM` 開頭的行（兩端）、任何 `refused` 的聊天文字。

- 看不到門或點不到：加 `OF_ROOM_WARP_SPAWN=1`，仍點不到再加 `OF_ROOM_WARP_SPAWN_HANDLER=1`。
- 關掉開關後人卡在室內：控制檔 `travel to 140 -482.9 17.1 -386.9`。
- 詳細：work/e26/live/ranges.md（其他房間在 B-3）。

## 8. 第 8 場：副本（存檔副本，一場只開一個代號）

| 小場 | 開關 | 做什麼 | 要看什麼 |
| --- | --- | --- | --- |
| A 名稱 | `OF_DUTY=1`、`OF_DUTY_WIRE=spawnid` | `/say duty start 4`；進場後按「退出任務」；再進一次 | 開始訊息的括號裡有沒有「天然要害沙斯塔夏溶洞」；隊伍列、選取、時間限制是否正常；退出按鈕有沒有用 |
| B 名稱仍空白才做 | `OF_DUTY_WIRE=spawnid,acs-late` | 同上 | 同上 |
| C 搜尋器記錄 | `OF_DUTY_WIRE=finder-log` | 在原野或城裡從主選單打開任務搜尋器；清單有「天然要害沙斯塔夏溶洞」就勾選並按「參加申請」，等 10 秒再取消 | 搜尋器打不打得開、清單有沒有這個副本。客戶端不會收到回覆，視窗可能停在申請中（重登可恢復） |
| D 登記到進場（C 場有 `FINDER client 330` 才做） | `OF_DUTY_WIRE=finder` | 同樣按「參加申請」，不要再按別的 | 有沒有出現就緒視窗；45 秒後會自動取消，搜尋器有沒有回到可申請 |
| E 開場區防護 | `OF_OPENING=1`、`OF_OPENING_NO_EXIT=1`、`OF_DUTY=1`、`OF_SCENES_NEW=1`，用新角色 | 在開場區 `/say duty start 4`；控制檔 `travel to 130` | 兩個都被拒絕，聊天欄有 `opening-territory` |

要回傳：`DUTYWIRE`、`DIRECTOR`、`DUTY`、`FINDER` 開頭的行；C 場另附打開搜尋器那一刻多出來的 `UNHANDLED client op=` 行原文。

- E 場規則端要多一行 `OPENING no-exit guard on`。沒有設 `OF_OPENING_NO_EXIT` 時兩個動作照常執行，這是正常的。
- E 場角色卡住時的救援：加 `OF_OPENING_TESTAID_EXIT=1` 重開，控制檔 `travel to 130 21.5 7.45 -80.0`（之後回不去開場區）。
- E26-live2（2026-12-12 第二場，docs/original-client-play.md「E26-live2」）：開場區「沒有 Talk」的原因是 EnterTerritory 的 arg（MEASURED-live）。副本出口圓圈不送 Talk 可能是同一原因：A 場可另外加 `$env:OF_DUTY_ENTER_ARG = '1'`（director 的 EventStart／EventFinish 帶區域編號，未量測，預設關）比較。
- 詳細：work/e26/live/duty.md。

## 9. 第 9 場：命中時間（存檔副本，請開 60 fps 螢幕錄影）

一場只開一個開關，照這個順序。THM 用火焰、暴雪、雷電；GLA 用先鋒劍。

| 小場 | 開關 | 要看什麼 |
| --- | --- | --- |
| 基準（一定先做） | 都不設 | 每個技能從讀條結束到傷害數字出現、到血條變短，各幾幀 |
| A | `OF_HIT_TMB=1` | 血條與數字是否同一幀；一擊打死時怪物會不會先倒 |
| B（風險最高，單獨做） | `OF_HIT_RESULT=1` | 戰鬥是否正常、有沒有技能放不出來、數字與血條有沒有變化 |
| C | `OF_MOB_CASTBAR=1` | 怪物讀條跑完與招式命中是否對上 |

要回傳：錄影量到的幀數表；前端 `HIT`、`HPSEND`、`ERB`、`MOBCASTBAR` 開頭的行；每場跑一次記錄閘門的最後一行：

```powershell
& 'D:\Download\remake\work\original-client-study\venv\Scripts\python.exe' -B 'D:\Download\remake\work\e26\tools\hit_timing_gate2.py' 'D:\Download\remake\work\original-client-run\logs\play-<stamp>-front.log'
```

- 基準場的數字時間若每個技能都一樣，不用做 A，直接回傳。
- `OF_HIT_DELAY_S` 不要設成 0。
- 詳細：work/e26/live/hittiming.md。

## 10. 還原

關閉遊戲，開新的 PowerShell 視窗照平常啟動即可。所有開關都沒設時，行為與這一輪之前相同（工程檢查）。

- 在開場區建的測試角色不想留就從角色列表刪除。
- 接了試驗任務的存檔，關掉 `OF_QUEST_TRIAL` 後規則端不認得那個任務，請只用副本做。

## E27 quest-battle（單人任務戰鬥副本）

新開關 `OF_QUEST_BATTLE=instance`（要 `OF_DUTY=1`，建議 `OF_DUTY_WIRE=spawnid,acs-late`，測試代號 `OF_QB_WIRE=noenemies` 或 `names=candidate`）。四個任務都還沒安裝，目前實機到不了提示；步驟與限制見 work/e26/live/quest-battle.md。

## E27 verify（合併全套測試）

本輪五階段（codex-round2、small-aids、handover、eobj、quest-battle）合併後全套工程檢查都通過（work/e27/verify.md），開關與步驟沒有改變。建議實機順序：先重建規則端（第 0 節），再用 `.\Play-Trial.cmd` 做第 1–2 場；第 4 場 E 組用 `.\Play-Trial.cmd -State <副本資料夾>` 加 `OF_QUEST_TRIAL=65913,66003`、`OF_QUEST_EOBJ=1`（work/e26/live/eobj-install.md）；多人交付見 work/e26/live/trade-multi.md；換區拒絕與對話隱藏 HUD 見 work/e26/live/small-aids.md；任務戰鬥副本目前到不了提示（work/e26/live/quest-battle.md）。這些都還是 OPEN，請照各檔回傳記錄。
