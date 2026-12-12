# E26-ranges 實機步驟（由擁有者操作）

狀態：本檔所有內容只經過工程檢查（.NET 與 Python 測試），**沒有任何一項在遊戲裡跑過**。代理人沒有啟動遊戲、前端或規則端，也沒有送出任何輸入。
標記：MEASURED-static＝讀本機資料得到；INFERRED＝推論或參考等級；OPEN＝未知，要靠這次實機回答；implementation_choice＝本專案自行決定的做法。
規格與評審：work/e26/specs/range-packets-rooms.md（評審的更正優先）。工程說明：docs/original-client-play.md 的「E26-ranges」。

## 0. 這一輪的開關

| 開關 | 誰讀 | 作用 | 預設 |
| --- | --- | --- | --- |
| `OF_QUEST_RANGE=1` | 前端與規則端都要 | A：解讀客戶端的「進入範圍 434／離開範圍 364」並記錄；對有計數器條件的範圍，送一個規則操作把該計數器設成門檻值（**試驗效果**） | 關 |
| `OF_QUEST_RANGE_FALLBACK=0` | 只有前端 | A 的子開關：關掉「站在範圍內 1 秒而客戶端沒送 434 時，由位置回報代送」。主開關開著時預設是開 | 主開關開時為開 |
| `OF_ROOM_WARP=1` | 前端與規則端都要 | B：點室內房間的門（事件物件）或門口衛兵時，把角色移到 Warp 列的目的地 | 關 |
| `OF_ROOM_WARP_COND=0` | 只有規則端 | B 的子開關：不檢查門的任務條件（測試用）。預設檢查 | 檢查 |
| `OF_ROOM_WARP_SPAWN=1` | 只有前端 | B 的子開關：由伺服器送出門的物件（ObjectSpawn 786，byte 2＝0）。**只有在客戶端自己沒有顯示門、或門點不到時才開** | 關 |
| `OF_ROOM_WARP_SPAWN_HANDLER=1` | 只有前端 | 上一項送出的物件帶上門自己的事件編號（預設帶 0） | 關 |
| `OF_NPC_EOBJ_BYTE2=0` | 只有前端 | 與門無關：既有的任務事件物件生成（需 `OF_NPC_SPAWN=1`＋`OF_NPC_EOBJ=1`）的 byte 2 由 1 改成 0。上一輪任務物件點不到時才試 | 不改（1） |

`OF_ROOM_WARP_NPC`（198／205 等由 NPC 對話進房）**沒有實作**，設了也沒有作用。

所有封包形狀與數值都是 INFERRED：434／364 的欄位（arg u32、handler u32、座標 3×f32）從來沒有在記錄裡出現過；門的點擊假設是 Talk 766；ObjectSpawn byte 2 的意義（0＝可點）來自參考資料。

## 1. 先知道的限制

| 項目 | 說明 | 標記 |
| --- | --- | --- |
| 範圍的伺服器效果今天幾乎試不到 | 91 列範圍分屬 55 個任務，其中只有 66608「蒼天之龍騎士」（龍騎士 50 級職業任務，庫爾札斯中央高地）在 playable.json。沒有 50 級龍騎士的存檔就走不到「規則端設計數器」與「位置代送」。所以 A 場**只量封包**：用試播輔助把另一個任務放進客戶端的任務日誌，看客戶端送什麼 | MEASURED-static |
| 「設計數器」是試驗 | 伺服器對範圍事件該做什麼是 OPEN。目前做法：把客戶端用來判斷「還要不要送這個事件」的計數器設成門檻值，不改任務進度。計數器會留在存檔裡，關掉開關也不會消失（步驟推進時清除） | INFERRED／implementation_choice |
| 客戶端會不會顯示房間的門 | 門是地圖配置裡的事件物件，預期客戶端自己放（和主城 NPC、乙太之光一樣），但沒有量過。看不到或點不到時才用 `OF_ROOM_WARP_SPAWN=1` | OPEN |
| 門的確認視窗 | 原版點門會問「要進入嗎」。目前事件一開始就結束，不播任何場景，所以預期**沒有確認視窗**，點了就移動 | 已知缺口 |
| 只有三個房間有入口 | 212 砂之家（從 140）、351 石之家（從 156）、395 接待室（從 155 的衛兵）。198／204／205／210／433 的入口是 OPEN（原版由任務腳本或 NPC 對話帶進去），只能用 `travel to` 測試輔助進去；它們的出口門有資料 | MEASURED-static |
| 拂曉之間的門有任務條件 | 212 裡「進入拂曉之間」要求 66045 與 65879 都完成（WarpCondition 21）。65879 不在 playable.json，所以只檢查 66045。沒完成會被拒絕並在聊天欄說明；要看門本身能不能用，設 `OF_ROOM_WARP_COND=0` | MEASURED-static／implementation_choice |
| 小地圖與地名 | 前端的地圖對照表沒有加入房間，進房後小地圖或地名可能不對 | 已知缺口 |
| 隊友 | 進出房間等同換區，招募的隊友會離開 | 已知缺口 |

建議用存檔副本（`.\Play-Original.cmd -State <副本資料夾>`）。A 場需要 E26-testplay 的試播輔助（`OF_SCENE_PROBE=1`）。

## 2. 準備

1. **重建規則端**（必須，A、B 都動到規則端）。`Play-Original.ps1` 只在 `work\original-front-build\bin\Reimagined.OriginalFront\release\Reimagined.OriginalFront.dll` 不存在時才建置，所以要先手動建置（與 work/e26/opening-live-steps.md 第 2 節相同的指令）：

   ```powershell
   $root = 'D:\Download\remake'
   $env:DOTNET_CLI_HOME = "$root\work\engine_route\dotnet-home"; $env:NUGET_PACKAGES = "$root\work\engine_route\nuget"; $env:MSBuildEnableWorkloadResolver = 'false'
   & "$root\work\engine_route\dotnet\dotnet.exe" build "$root\src\Reimagined.OriginalFront\Reimagined.OriginalFront.csproj" -c Release --artifacts-path "$root\work\original-front-build" -m:1 -p:BuildInParallel=false
   ```

   沒重建的話：規則端記錄不會有 `RANGE switch on` 與 `ROOM WARP switch on` 這兩行，點門只會在前端記錄留下 `ROOM door click`，角色不會移動。

2. 記錄位置：`work\original-client-run\logs\`。規則端 `play-<stamp>-rules.log`；前端 `play-<stamp>-front.log` 與同一場的 `lobby-b-<數字>-play.log`（兩個檔都搜尋；規則端傳來的文字在前端記錄以 `RULES ` 開頭）。

3. 開關要在**同一個 PowerShell 視窗**、執行 `.\Play-Original.cmd` **之前**設定。每一場開始前先清掉上一場的：

   ```powershell
   Remove-Item Env:OF_QUEST_RANGE, Env:OF_QUEST_RANGE_FALLBACK, Env:OF_ROOM_WARP, Env:OF_ROOM_WARP_COND, Env:OF_ROOM_WARP_SPAWN, Env:OF_ROOM_WARP_SPAWN_HANDLER, Env:OF_NPC_EOBJ_BYTE2, Env:OF_SCENE_PROBE -ErrorAction SilentlyContinue
   ```

4. 兩場都在西薩納蘭（140）的黃昏灣進行。直接移動的測試輔助 `travel to <區> [x y z]` **只能從控制檔下**（`Program.cs` 的 TRAVEL TESTAID；前端的 `/say` 不會轉送這個指令，打在聊天欄沒有作用）。遊戲執行中，在另一個 PowerShell 視窗（直接到砂之家門外）：

   ```powershell
   Add-Content 'D:\Download\remake\work\original-client-run\logs\play-control.txt' 'travel to 140 -482.9 17.1 -386.9'
   ```

   聊天欄若回 `travel to 140 refused: ...` 或 `not served`，記下原文；改用一般方式走到黃昏灣。本檔以下寫「控制檔 `travel to ...`」的地方都用同一個做法，只換引號裡的指令。

## 3. A 場：範圍封包（只量封包）

量測用的範圍：任務 66728 的 seq 2，Level 列 4502916，圓柱、半徑 5 公尺，中心（-459.2, 24.4, -371.4），距砂之家的門約 25 公尺（MEASURED-static）。客戶端的條件是計數器 UI8AL 小於 1 才送事件。

### A-1 開關關（對照）

```powershell
$env:OF_SCENE_PROBE = '1'
.\Play-Original.cmd
```

| 步驟 | 做什麼 | 記錄要找的 | 各種結果代表 |
| --- | --- | --- | --- |
| A-1a | 到黃昏灣（第 2 節第 4 點）。輸入 `/say scenetest journal 66728 2`（只改客戶端的任務日誌，規則端不知道） | `SCENEPROBE journal` 一行 | 任務日誌出現 66728 的項目＝日誌封包被接受 |
| A-1b | 走進範圍中心（-459.2, 24.4, -371.4）附近，停 5 秒，再走出去 10 公尺以上，再走進來一次 | `EVENTS unhandled-event handler 0x104a8 kind WithinRange? type 10 target 0x...: started and finished at once`（364 是 `kind OutsideRange? type 11`），其後一行 `CONDITIONS 792 sent byte0=0x00 (after EventFinish [66728])`；有試播輔助時另有 `SCENEPROBE` 的原始參數行。handler 不一定是 0x104a8（那是推論配置下任務 66728 的值），以 `WithinRange?` 找 | **有 434**＝客戶端會送進入範圍；記下原始位元組。**完全沒有**＝客戶端不因日誌封包送範圍事件（或條件不符），A-2 也不會有；記下這個結果就結束 A 場 |
| A-1c | 觀察畫面：走進去時有沒有卡住、不能移動、畫面變黑 | — | 卡住＝目前的回覆（EventStart 種類 10＋EventFinish）不夠或不對；記下卡多久、怎麼解除（重登） |
| A-1d | `/say scenetest journal clear`，關閉遊戲 | `SCENEPROBE journal clear` | — |

### A-2 開關開

```powershell
$env:OF_SCENE_PROBE = '1'
$env:OF_QUEST_RANGE = '1'
.\Play-Original.cmd
```

啟動後先確認：規則端記錄有 `RANGE switch on (OF_QUEST_RANGE=1): 91 range rows, 21 with the trial counter effect`；前端記錄有 `EVENTS ranges: OF_QUEST_RANGE=1, 91 range records (21 with the TRIAL counter effect), position fallback on`。少了規則端那一行＝沒有重建。

重複 A-1a 到 A-1d。多出來要找的行：

| 記錄 | 意義 |
| --- | --- |
| `RANGE client 434 (within, INFERRED layout): arg <數字> handler 0x<十六進位> pos (x, y, z) front pos (...) territory 140` | 每個 434 一行。**這一行就是這一場要的量測**：arg 是不是 4502916（Level 列）？handler 是不是 0x104a8（任務 66728）？pos 是不是角色當時的位置（應該很接近 front pos）？三者都對＝推論的欄位配置正確，可以從 INFERRED 改成量測值。arg 或 handler 是別的數字、pos 是不合理的數值＝配置不對，請把原始位元組（SCENEPROBE 行）一起留下 |
| `RANGE client 364 (outside, INFERRED layout): ...` | 離開範圍。66728 沒有「離開」的列，客戶端可能根本不送 |
| `RANGE client 434: no record (...)` | **這一場預期會看到這行**：任務只在客戶端的日誌裡，規則端與前端的任務鏡像沒有它，所以沒有可用的紀錄、不送規則操作 |
| `RANGE client 434: record quest ... matched by arg／position ...` 與 `RANGE quest ... quest-op range sent (source client; TRIAL effect UI8AL = 1)` | 只有任務真的在規則端進行中才會出現（今天只有 66608）。出現在 66728＝不該發生，請回報 |
| `RANGE quest ... inside the ... for 1.0 s with no client 434: quest-op range sent (source server-pos; ...)` | 位置代送。同上，今天只有 66608 會出現 |
| `RANGE ... hook error` | 程式錯誤；事件仍由原本的安全網回覆。請回報整行 |

走進範圍後客戶端反覆送 434（每秒或每次移動都送）＝客戶端在等計數器改變，這正是「設計數器」試驗要解決的情況；記下頻率。只送一次＝回覆就足以讓客戶端停止。

### A-3（有 50 級龍騎士存檔才做）

接下 66608「蒼天之龍騎士」（庫爾札斯中央高地，雅伯里克），開 `OF_QUEST_RANGE=1`，走到任務指示的地點（範圍中心約 267.9, 364.3, -582.6，盒形）。預期：`RANGE client 434 ... record quest 66608 seq 1 Level row 4307802 matched by ...`、`quest-op range sent`，規則端回覆後前端送一個任務更新。之後客戶端是否不再送 434、任務日誌的目標是否變化、事件物件 2002426 是否仍可互動並推進任務，都請記下。客戶端沒送 434 而 1 秒後出現 `source server-pos` 行＝位置代送生效。

## 4. B 場：房間的門

### B-1 開關關（對照，2 分鐘）

不設任何開關（可留 `OF_SCENE_PROBE=1`），到砂之家門外（第 2 節第 4 點）。

| 觀察 | 代表 |
| --- | --- |
| 門口看得到可選取的目標「進入砂之家」（游標變化、可以點） | 客戶端自己放門（預期）。點它：角色不會移動；前端記錄應有一行 Talk 766 的事件（`EVENTS Warp handler 0x20010 ...` 或 `EVENTS type0xd handler 0xd0095 ...`，有試播輔助時另有 `SCENEPROBE` 行）。**記下 handler 是哪一個** |
| 看得到門但點了沒有任何記錄 | 客戶端沒送 Talk 766（可能用別的封包）。記下點擊的時間，把那幾秒的前端記錄整段留下 |
| 沒有可選取的門 | 客戶端不放這個物件。B-2 仍照做一次，之後做 B-4 |

### B-2 開關開

```powershell
$env:OF_ROOM_WARP = '1'
.\Play-Original.cmd
```

啟動後確認：規則端 `ROOM WARP switch on (OF_ROOM_WARP=1): 16 door records, quest conditions enforced for playable quests`；前端（在 140 時）`EVENTS rooms: OF_ROOM_WARP=1, 16 door records (1 in territory 140: 2001711->212); door spawn off`。

| 步驟 | 做什麼 | 應該看到 | 記錄 | 各種結果代表 |
| --- | --- | --- | --- | --- |
| B-2a | 站在門前 8 公尺內，點「進入砂之家」 | 換區讀取，出現在砂之家室內入口（-11.7, 0.0, 0.0），面向室內 | 前端 `ROOM door click EObj '進入砂之家' (base 2001711, layout instance 4148333) matched by instance: target type <n>, handler 0x... is in the record list; warp 131088 -> territory 212 PopRange 4107477`；規則端 `ROOM WARP entry: EObj 2001711 進入砂之家 (door 4148333, ...) -> territory 212 PopRange 4107477 (...)` | 成功＝入口可用；記下 target type 與 handler。`handler ... is NOT in the record list`＝客戶端用了沒列入的事件編號（仍會移動），把數字回報。聊天欄出現 `room warp 131088 (door 4148333) refused: too-far`＝規則端認為角色離門超過 8 公尺（位置回報落後），走近再點；`in-combat`／`mounted`／`zone-change-pending`＝照字面排除後再點。前端有 `ROOM door click` 但規則端什麼都沒有＝沒有重建規則端 |
| B-2b | 進房後看：場景是否正確載入、站的位置是否在地板上、室內 NPC 是否出現、能否走動 | 砂之家大廳 | — | 掉落或卡在牆裡＝抵達點或面向不對（資料來自地圖的 PopRange，記下位置）。黑畫面不恢復＝室內換區的封包有缺，重登（重登應回到 212 同一點） |
| B-2c | 走到大廳深處的門「進入拂曉之間」點它 | 66045 未完成：不移動，聊天欄 `room warp 131090 (door 4146647) refused: quest-required-66045`。已完成：原地移到門內（31.4, 1.0, 0.0），**不換區** | 前端 `ROOM door click ... warp 131090 -> territory 212 ...`；規則端 `ROOM WARP refused: ... reason quest-required-66045` 或 `ROOM WARP inner: ...` | 被拒絕＝條件檢查生效（預期）。要測門本身：下一場加 `$env:OF_ROOM_WARP_COND = '0'` |
| B-2d | 回入口，點「離開砂之家」 | 換區回西薩納蘭，站在門外（-482.9, 17.0, -386.9） | 規則端 `ROOM WARP exit: EObj ... 離開砂之家 ... -> territory 140 PopRange 4132388` | 掉到地形下或位置偏很多＝野外抵達點的落地處理要查 |
| B-2e | 再進一次砂之家，在室內直接關閉遊戲，重新登入 | 回到砂之家室內原處 | 規則端登入時的位置在 212 | 回到別處＝室內存檔位置沒有保留 |

### B-3 其他房間（可選）

| 房間 | 怎麼去 | 點什麼 | 預期 |
| --- | --- | --- | --- |
| 351 石之家 | 控制檔 `travel to 156 22.5 21.3 -634.9`（摩杜納，喪靈鐘） | 門「進入石之家」（站在門前即可見；物件 2002881） | 換區到 351 的（0.0, 2.0, 22.5）。室內還有「進入／離開拂曉之間」「進入／離開未明之間」四個門（同區移動，沒有條件）與「離開石之家」 |
| 395 接待室 | 控制檔 `travel to 155 263.3 302.1 -220.5`（庫爾札斯中央高地） | NPC「福爾唐家的衛兵」 | 只有客戶端對這個 NPC 送的事件編號是 Warp 列 131166（0x2005e）時才移動。前端若記 `ROOM door click target ...: ... not the Warp row`＝客戶端送的是別的事件編號（例如劇情對話），記下數字；原版在這裡有選項對話，目前不支援 |
| 198／204／205／210 | 控制檔 `travel to 198`（或 204、205、210；沒有座標時用該區第一個抵達點，**沒有驗證過**，被拒絕就記下原文） | 各房間的出口門（離開提督室／離開神勇隊司令室／離開芙蓉圓桌／離開銀胄團總長室） | 換區回主城（129／132／133／131）門外。入口沒有實作 |

### B-4 門看不到或點不到時

```powershell
$env:OF_ROOM_WARP = '1'
$env:OF_ROOM_WARP_SPAWN = '1'
.\Play-Original.cmd
```

前端在進入有門的區域時多一行 `ROOM door spawn '進入砂之家' base 2001711 layout 4148333 at (...) (object index 39 entity 0x..., byte2 0, handler 0x0; OF_ROOM_WARP_SPAWN=1, INFERRED values)`。

| 觀察 | 代表 |
| --- | --- |
| 門出現且可點，點了會移動（前端 `matched by spawned` 或 `matched by instance`） | 伺服器生成可用；byte 2＝0 可點。記下是哪一種 matched |
| 出現兩個重疊的門 | 客戶端本來就放了一個；不需要這個子開關 |
| 門出現但點不到 | 再加 `$env:OF_ROOM_WARP_SPAWN_HANDLER = '1'` 試一次（物件帶上自己的事件編號 0xd0095） |
| 仍然什麼都沒有 | ObjectSpawn 的欄位對這類物件不對；回報，暫時用控制檔 `travel to 212 -11.7 0.0 0.0` 進房 |

### B-5 任務事件物件的 byte 2（可選，與門無關）

只有在之前的場次已經用 `OF_NPC_SPAWN=1`＋`OF_NPC_EOBJ=1` 看到任務物件出現卻點不到時才做：同樣的開關再加 `$env:OF_NPC_EOBJ_BYTE2 = '0'`，回到同一個任務步驟，看物件是否變成可點。可點＝byte 2 是「不可選取」旗標（0＝可點）的推論成立。

## 5. 結束後請留下

- 這幾場的 `play-<stamp>-rules.log`、`play-<stamp>-front.log`、`lobby-b-*-play.log`。
- A 場：每個 434／364 的 `RANGE client` 行與同時間的 `SCENEPROBE` 原始行；有沒有卡住。
- B 場：每個門的 `ROOM door click` 行（target type、handler）；客戶端有沒有自己放門；進房後的畫面與位置是否正確；有沒有黑畫面。
- 任何 `refused` 的聊天文字原文。

## 6. 還原

關閉遊戲後清掉開關（第 2 節第 3 點的指令）。兩個主開關都關時，前端與規則端的封包、訊息與記錄和這一輪之前相同（工程檢查證明）。例外：A-3 若真的設了計數器，它會留在存檔的任務項目裡直到該步驟推進；在室內關閉遊戲後，存檔位置在房間裡（關掉 `OF_ROOM_WARP` 後出不去時，用控制檔 `travel to 140 -482.9 17.1 -386.9`，做法見第 2 節第 4 點）。
