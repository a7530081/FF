# E26-duty 實機步驟（由擁有者操作）

狀態：本檔所有內容只經過工程檢查（.NET 與 Python 測試），**沒有任何一項在遊戲裡跑過**。代理人沒有啟動遊戲、前端或規則端，也沒有送出任何輸入。
標記：MEASURED-static＝讀本機資料或 exe 筆記得到；INFERRED＝推論或參考等級；OPEN＝未知，要靠這次實機回答；implementation_choice＝本專案自行決定的做法。
規格與評審：work/e26/specs/duty-packets.md（評審的更正優先）。工程說明：docs/original-client-play.md 的「E26-duty」。

## 0. 這一輪的開關

| 開關 | 誰讀 | 作用 | 預設 |
| --- | --- | --- | --- |
| `OF_DUTY=1` | 前端與規則端 | 既有開關：副本功能。下面的 `OF_DUTY_WIRE` 沒有它就完全不生效 | 關 |
| `OF_DUTY_WIRE=<代號,代號,...>` | 只有前端（每次用到時讀） | 本輪新增，代號彼此獨立，見下表 | 空 |
| `OF_DUTY_FINDER_STATES=a,b[,c]` | 只有前端 | 871 的 state、388 的 type、871 +0x13 的位元。預設 `1,3,1`（參考資料的順序，INFERRED） | 1,3,1 |
| `OF_DUTY_FINDER_TIMEOUT_S=<秒>` | 只有前端 | 登記後等客戶端回覆的秒數，到時自動取消登記 | 45 |
| `OF_OPENING=1` | 前端與規則端 | 既有開關（E26-opening）。只開它時，行為與 E26-opening 那一版相同（E26-fix 更正：開場區內的副本登記與 `travel to` **不會**被拒絕） | 關 |
| `OF_OPENING_NO_EXIT=1` | 只有規則端（啟動時讀一次），要和 `OF_OPENING=1` 一起開 | E26-fix 新增：開場區內的副本登記與 `travel to` 會被拒絕 | 關 |
| `OF_OPENING_TESTAID_EXIT=1` | 只有規則端（每次用到時讀） | 在 `OF_OPENING_NO_EXIT=1` 之下，讓 `travel to` 在開場區內照舊可用（救援卡住的角色用） | 關 |

`OF_DUTY_WIRE` 的代號：

| 代號 | 作用 | 標記 |
| --- | --- | --- |
| `spawnid` | 進副本時的 PlayerSpawn 帶上導演編號（沙斯塔夏＝0x80030004）。目的：讓「「」任務開始。」的括號裡出現副本名稱 | 欄位對應 INFERRED |
| `acs-late` | InitDirector（ACS 100）改到 PlayerSpawn 之後才送 | 需不需要 OPEN |
| `finder-log` | 只記錄任務搜尋器送來的 330／635／797／929，不回任何東西 | opcode MEASURED-static，沒有實機封包 |
| `finder` | 330 → 規則端登記 → 回 871、388 → 等待 | 數值 INFERRED |
| `finder-auto` | 搭配 `finder`：登記成功後不等回覆，直接進副本 | implementation_choice |
| `finder-929` | 搭配 `finder`：等待中收到 929 就出發 | 929 的意義 INFERRED |
| `finder-797` | 搭配 `finder`：等待中收到 797 就取消登記 | 797 的意義 INFERRED |

**一場只加一個新代號。** 尤其 A 場只能設 `spawnid`，否則名稱有沒有出來無法判斷是哪一個造成的。

## 1. 先知道的限制

| 項目 | 說明 | 標記 |
| --- | --- | --- |
| 任務搜尋器可能打不開、或清單裡沒有副本 | 主選單的項目可能被解鎖連結擋住；客戶端把「副本已解鎖」存在哪裡不知道。這種情況下 330 不會送來，C、D 場只能記錄現象 | OPEN |
| 871／388 的數值是猜的 | 可能開出「任務已就緒」視窗、可能沒反應、也可能讓搜尋器停在奇怪的狀態。重登可恢復；45 秒沒有回覆前端會自動取消登記 | INFERRED |
| 「退出任務」按鈕從來沒有人按過 | 處理從 E20 就有，但沒有收過客戶端的 CT 819 | OPEN |
| 副本本身的已知狀態不變 | 進場、戰鬥、寶箱、離開的行為與 E25 相同，本輪沒有動 | — |
| 開場區角色 | E 場請用新建的測試角色（與 E26-opening 相同的理由：開場區角色出不去）。**不要把 E 場的角色帶進 A–D 場**（那幾場沒有開 `OF_OPENING`；工程檢查時看過一次這種角色被放到 140 的 (0,0,0)，原因未查） | 已知狀態／OPEN |

## 2. 準備

1. **重建規則端**（必須：本輪動到 `DutyHost.cs`、`Program.cs`，新增 `DutyOpeningChecks.cs`）。`Play-Original.ps1` 只在 `work\original-front-build\bin\Reimagined.OriginalFront\release\Reimagined.OriginalFront.dll` 不存在時才建置，所以要先手動建置（與 work/e26/opening-live-steps.md 第 2 節、work/e26/live/stations.md 第 2 節相同的指令）：

   ```powershell
   $root = 'D:\Download\remake'
   $env:DOTNET_CLI_HOME = "$root\work\engine_route\dotnet-home"; $env:NUGET_PACKAGES = "$root\work\engine_route\nuget"; $env:MSBuildEnableWorkloadResolver = 'false'
   & "$root\work\engine_route\dotnet\dotnet.exe" build "$root\src\Reimagined.OriginalFront\Reimagined.OriginalFront.csproj" -c Release --artifacts-path "$root\work\original-front-build" -m:1 -p:BuildInParallel=false
   ```

   沒重建的話：A–D 場不受影響（只動前端）；E 場的拒絕不會出現（`duty start 4` 會照常進副本，`travel to` 會照常移動）。
2. 用存檔副本：`.\Play-Original.ps1 -State <副本資料夾>`（放在 `state\original-client-runs\<名稱>` 底下）。A–D 場用平常那個 15 級以上的角色副本。
3. 每一場開始前先清掉上一場的開關（或開新的 PowerShell 視窗）：

   ```powershell
   Remove-Item Env:OF_DUTY_WIRE, Env:OF_DUTY_FINDER_STATES, Env:OF_DUTY_FINDER_TIMEOUT_S, Env:OF_OPENING, Env:OF_OPENING_NO_EXIT, Env:OF_OPENING_TESTAID_EXIT, Env:OF_DUTY -ErrorAction SilentlyContinue
   ```
4. 記錄位置：`work\original-client-run\logs\`，規則端 `play-<stamp>-rules.log`，前端 `play-<stamp>-front.log` 與同場的 `lobby-b-<數字>-play.log`（兩個都搜尋）。本輪的前端記錄行以 `DUTYWIRE`、`FINDER` 開頭；既有的副本記錄以 `DIRECTOR`、`DUTY` 開頭；沒人處理的客戶端操作碼以 `UNHANDLED client op=` 開頭（`OF_DUTY=1` 時每一筆都記，含內容）。
5. `duty start 4`、`duty leave` 可以在聊天欄用 `/say`（需 `OF_DUTY=1`）。`travel to ...` **只能從控制檔下**：

   ```powershell
   Add-Content 'D:\Download\remake\work\original-client-run\logs\play-control.txt' 'travel to 130'
   ```

## 3. A 場：副本名稱（只開 `spawnid`）

```powershell
$env:OF_DUTY = '1'; $env:OF_DUTY_WIRE = 'spawnid'
.\Play-Original.ps1 -State <副本資料夾>
```

1. 進遊戲後 `/say duty start 4`（天然要害沙斯塔夏溶洞）。
2. 進場後看聊天欄的開始訊息。

| 看到 | 記錄 | 意思／下一步 |
| --- | --- | --- |
| 「「天然要害沙斯塔夏溶洞」任務開始。」（括號裡有名稱） | 前端 `DUTYWIRE spawnid: the duty PlayerSpawn will carry director handler 0x80030004 at CommonSpawn+0x40` | 欄位假設成立，而且不需要改 ACS 100 的時機。**不要做 B 場** |
| 括號仍是空的 | 同上那一行有出現 | 欄位對了但時機不對，或欄位不對。做 B 場 |
| 沒有 `DUTYWIRE` 記錄 | — | 開關沒傳到前端（不是同一個視窗啟動），或忘了 `OF_DUTY=1` |
| `DUTYWIRE spawnid: no InstanceContent row for cfc 4` | — | 副本資料檔有問題，回報原文 |
| 卡在載入畫面、或進場後不能動 | 前端最後幾行 | PlayerSpawn 帶非零導演編號有副作用。回報最後 20 行，關掉代號即可還原 |

3. 不管名稱有沒有出來，都請看並記下：隊伍列是否正常（4 人、名稱正確）、能不能選取敵人與隊友、進場的說明事件有沒有照常出現、時間限制有沒有顯示。和沒開代號時不同的地方都要記。
4. **退出任務按鈕**（這一步和代號無關，順便做）：在副本內打開任務搜尋器或任務情報，按「退出任務」並確認。

| 看到 | 記錄 | 意思 |
| --- | --- | --- |
| 回到進場前的位置 | 前端 `DIRECTOR client CT 819 p1 0x0 ...` 之後 `DIRECTOR client CT 819 -> rules duty-op leave`；規則端 `DUTY {... "action":"return" ...}` | 按鈕路徑成立。p1 應為 0（非 0 也請記下） |
| 按鈕是灰的、或找不到 | 沒有 `CT 819` | 客戶端認為不在副本狀態。記下搜尋器視窗的樣子；改用 `/say duty leave` 離開 |
| 按了沒反應 | 有沒有任何 `UNHANDLED client op=` 或其他 `client CT` 行 | 把按下那一刻前後的記錄行原文回報（可能送的是別的操作碼） |

5. 離開後看：回到原野後副本的 HUD（任務情報、時間）有沒有消失；再 `/say duty start 4` 進一次，確認第二次也正常。前端在回程換區時應有 `DUTYWIRE spawnid: director handler removed from the spawn data (zone change to <區>)`。

## 4. B 場：名稱仍空白時（`spawnid,acs-late`）

只有 A 場名稱是空的才做。

```powershell
$env:OF_DUTY = '1'; $env:OF_DUTY_WIRE = 'spawnid,acs-late'
.\Play-Original.ps1 -State <副本資料夾>
```

`/say duty start 4`。

| 看到 | 記錄 | 意思 |
| --- | --- | --- |
| 括號裡有名稱，進場說明與計時照常 | 前端 `DUTYWIRE acs-late: ACS 100 held until the duty PlayerSpawn`，之後 `DIRECTOR send ACS100 InitDirector ... (acs-late: after the duty PlayerSpawn)`，再來 `DIRECTOR client CT 801`、834、commence | 兩個都需要 |
| 有名稱，但沒有進場說明或沒有開始計時 | 沒有 `ACS109 0x40000001 DutyCommence` | 客戶端的 FinishZoning 比 PlayerSpawn 後的 ACS 100 還早（已知風險）。回報 `CT 801`、`FinishZoning`、`ACS100` 三行的先後順序 |
| 仍然空白 | 記錄順序正確 | PlayerSpawn +0x40 不是那個欄位，或另有條件。回報；兩個代號都關掉 |
| `DUTYWIRE acs-late: PlayerSpawn already sent when the director was built` | — | 客戶端載入得比前端建立導演還快，ACS 100 已立刻補送；結果照上面三列判讀 |

## 5. C 場：任務搜尋器能不能用（`finder-log`，不回任何東西）

```powershell
$env:OF_DUTY = '1'; $env:OF_DUTY_WIRE = 'finder-log'
.\Play-Original.ps1 -State <副本資料夾>
```

在原野或城裡（不要在副本內）：

1. **第 0 題**：從主選單打開任務搜尋器。打得開嗎？打開的那一刻，前端記錄多了哪些 `UNHANDLED client op=` 行？**把每一行原文回報**（視窗可能會要求懲罰時間、任務資訊之類的回覆，目前都沒人回）。
2. 清單裡有沒有「天然要害沙斯塔夏溶洞」？（角色要 15 級以上並完成前置主線；`duty start` 不看這個，但客戶端的清單可能要看。）
3. 有的話：勾選它，按「參加申請」。等 10 秒，再按「取消申請」（如果有這個按鈕）。

| 看到 | 記錄 | 意思／下一步 |
| --- | --- | --- |
| 選單項目是灰的或沒有 | — | 被解鎖連結擋住（OPEN）。回報；D 場不用做 |
| 視窗打開但清單是空的或沒有沙斯塔夏 | 有無 `UNHANDLED` | 客戶端的副本解鎖狀態沒有送（OPEN）。可以試：先 `/say duty start 4` 進副本，在裡面用控制檔下 `director clearflag`（對目前的導演送 ACS 130＋131，INFERRED 的解鎖候選），離開後再開搜尋器看有沒有出現。回報結果 |
| 按了參加申請 | `FINDER client 330 QueueDuties len 40 {... 'cfcs': [4, 0, 0, 0, 0] ...} raw <十六進位>` | 330 與版面成立。**回報整行**。`cfcs` 不是 [4,0,0,0,0] 的話版面和靜態讀到的不同，原始位元組是唯一依據 |
| 按了但沒有 `FINDER client 330` | 看當下的 `UNHANDLED client op=` | 客戶端送的是別的操作碼，回報原文 |
| 按了取消 | `FINDER client 797 (cancel candidate) ...` 或 `FINDER client 929 ...` | 記下是哪一個、`b0` 是多少 |
| 沒按任何東西就出現 `FINDER client 797` | — | 797 是客戶端自己送的（這就是 `finder-797` 預設關閉的原因），記下時機 |

這一場客戶端不會收到任何回覆，按了參加申請後視窗可能停在「申請中」。重登可恢復。

## 6. D 場：登記到進場（`finder`）

C 場收到了 330 才做。先確認角色能登記：規則端的登記會檢查解鎖（15 級、完成主線 65781）。

**D-1：看 871／388 之後客戶端的反應**

```powershell
$env:OF_DUTY = '1'; $env:OF_DUTY_WIRE = 'finder'
.\Play-Original.ps1 -State <副本資料夾>
```

打開搜尋器，勾沙斯塔夏，按參加申請。

| 看到 | 記錄 | 意思／下一步 |
| --- | --- | --- |
| 出現「任務已就緒」之類的視窗 | `FINDER 330 -> rules duty-op register cfc 4`、`FINDER send ContentFinderUpdate(op 871, 40 B) ...`、`FINDER send ContentFinderNotify(op 388, 40 B) ...`、`FINDER waiting for the client answer` | 數值成立。**按「出發」**，看前端多了哪一行 `FINDER client 929 ...` 或 `UNHANDLED client op=`，回報原文（含 `b0`）。這一場按了不會進場；45 秒後自動取消 |
| 搜尋器顯示「申請中」之類的狀態，沒有視窗 | 同上三行 | 871 有效、388 的 type 不對或另需封包。可重來並設 `$env:OF_DUTY_FINDER_STATES = '2,3'` 或 `'1,4'` 比較，一次改一個數字 |
| 完全沒反應 | 同上三行 | 兩包都沒被接受，回報 |
| `FINDER send ... register refused (duty-locked): queue state 0` | 規則端 `duty: register refused: duty-locked` | 角色沒達到解鎖條件（15 級、65781）。用 `OF_QUEST_TEST_AID=1` 的 `/say questgrant 65781` 與 `OF_OWNER_TEST=1` 的 `/say setlevel 15` 後重試 |
| 45 秒後 | `FINDER withdraw -> rules (... no answer in 45 s ...)`、再一個 871（全 0） | 預期的自動取消。看搜尋器有沒有回到可申請的狀態；沒有的話 871 state 0 不足以清掉，回報 |
| 等待中想直接進去 | `/say duty start 4` | 會進這一筆登記（規則端回 `register refused: duty-in-progress` 是預期的，接著 commence 成功） |

**D-2：整段走到進場（`finder,finder-auto`）**

```powershell
$env:OF_DUTY = '1'; $env:OF_DUTY_WIRE = 'finder,finder-auto'
.\Play-Original.ps1 -State <副本資料夾>
```

按參加申請。**預期**：`FINDER commence -> rules (finder-auto: ...)`，接著和 `duty start 4` 相同的進場。請看：進場後搜尋器的圖示或狀態有沒有殘留（仍顯示申請中、就緒視窗卡著）；離開副本後再看一次。有殘留就回報樣子。

**D-3（選做）**：D-1 確認了「出發」送的是 929 之後，用 `finder,finder-929` 走一次「視窗按出發 → 進場」。確認了「取消」送 797 且不會自己亂送之後，才用 `finder,finder-797`。

## 7. E 場：開場區不能登記副本、不能 `travel to`

用**新建的測試角色**。這一場要重建過的規則端。

```powershell
$env:OF_OPENING = '1'; $env:OF_OPENING_NO_EXIT = '1'; $env:OF_DUTY = '1'; $env:OF_SCENES_NEW = '1'; $env:OF_QUEST_CUTSCENE_FLAGS = '0'
.\Play-Original.ps1
```

（後兩個與 work/e26/opening-live-steps.md 相同。）新角色出生在 181／182／183 之後：

| 動作 | 預期 | 記錄 |
| --- | --- | --- |
| `/say duty start 4` | 聊天欄 `duty: register refused: opening-territory`，接著 `duty: commence refused: not-registered`；沒有換區 | 規則端 `DUTY {... "op":"register","accepted":false,"reason":"opening-territory" ...}` |
| 控制檔 `travel to 130` | 聊天欄 `travel to 130 refused in the opening territory 182: opening-territory (test aid; set OF_OPENING_TESTAID_EXIT=1 to use it as a rescue)`；沒有換區 | 規則端 `TRAVEL TESTAID travel to 130`，之後沒有 `TRAVEL arrive` |
| 照常進副本或照常換區 | — | 規則端沒有重建，或 `OF_OPENING`／`OF_OPENING_NO_EXIT` 沒傳到規則端（啟動時應有四行 `OPENING ...`）。沒有設 `OF_OPENING_NO_EXIT` 時這是正常結果 |

救援用法（**會把角色移出開場區並存檔，之後回不去**，只在角色卡住時用）：關掉遊戲，加 `$env:OF_OPENING_TESTAID_EXIT = '1'` 重開，控制檔下 `travel to 130 21.5 7.45 -80.0`。預期照常換區到 130。

## 8. 對既有步驟的影響

- 只有同時開著 `OF_OPENING=1` 與 `OF_OPENING_NO_EXIT=1`、且人在 181／182／183 時，work/e26/live/ranges.md 與 work/e26/live/stations.md 裡的 `travel to ...` 才會被拒絕。那兩份步驟沒有要求開這兩個開關；如果同場要用，加 `OF_OPENING_TESTAID_EXIT=1`。
- 其他情況（沒開 `OF_OPENING_NO_EXIT`、沒開 `OF_OPENING`，或人不在開場區）`travel to` 與 `duty start` 和之前完全相同（E26-fix：只開 `OF_OPENING=1` 也相同，有工程檢查）。
- `OF_DUTY_WIRE` 沒設時，前端的封包、訊息與記錄和這一輪之前相同（工程檢查證明）。

## 9. 請回報

1. A 場：開始訊息括號裡的文字；隊伍列、選取、進場說明、計時有沒有變。
2. 「退出任務」按鈕：能不能按、`CT 819` 那一行原文。
3. C 場第 0 題：搜尋器能不能開、清單內容、所有 `UNHANDLED client op=` 行。
4. `FINDER client 330`、`797`、`929` 各行原文。
5. D 場：871／388 之後畫面的樣子；按「出發」「取消」各送了什麼。
6. E 場：兩行拒絕訊息有沒有出現。
