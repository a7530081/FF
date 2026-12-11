# E26-opening 實機步驟（由擁有者操作）

狀態：本檔所有內容都只經過工程檢查（.NET 與 Python 測試），**沒有任何一項在遊戲裡跑過**。代理人沒有啟動遊戲、前端或規則端，也沒有送出任何輸入。
標記：MEASURED-static＝讀本機資料得到；INFERRED＝推論；OPEN＝未知，要靠這次實機回答；implementation_choice＝本專案自行決定的做法。

## 0. 這一輪會動到什麼

開關：環境變數 `OF_OPENING=1`（規則端與前端讀同一個變數，預設關）。關閉時兩邊都走原本的程式路徑。

開啟後：

1. 規則端把 181（利姆薩・羅敏薩）、182（烏爾達哈現世回廊）、183（格里達尼亞新街）三個開場區各自註冊成一張地圖，碰撞與標記沿用同一套主城資料（128／130／132），沒有出口。
2. **只有這次登入才建立的新角色**會出生在自己城市的開場區，位置存檔，重登回到同一點。既有角色不變。
3. 在開場區內，走進換區線、傳送、返回、城內以太之光網都會被規則端拒絕。
4. 在開場區接下「發任務的人在開場區、交任務的人在同一張主城」的任務時，角色換到主城同一座標。這條規則從任務資料推導，沒有寫死任務編號；靜態計算只會對七個「冒險者入門」變體生效（66104／66105／66106、65621／65659／65660、65644）。

## 1. 先知道的限制（這一輪**不會**成功的事）

| 項目 | 原因 | 標記 |
| --- | --- | --- |
| **離開開場區** | 第二個主線「冒險者入門」帶 `attune` 能力，前端尚未提供，所以莫莫蒂／繆恩／巴德龍不會發這個任務，換到主城的規則這一輪從遊戲裡觸發不到。規則本身只有程式內檢查。 | MEASURED-static（test_opening.py、Quests.Checks） |
| 利姆薩 65643「歡迎來到海洋之都」 | 不在 playable.json（中段場景順序未定，見 work/codex/takeover/scene-order-65643.md），利斯弗洛不會發任務。利姆薩這一輪只驗「能不能進 181、NPC 有沒有出來」。 | MEASURED-static |
| 開場過場動畫（三段 NCUT）、操作教學提示、開場的封閉範圍（走太遠被 NPC 叫回） | 開場腳本（type 15 handler）沒有接。 | OPEN |
| 格里達尼亞 65575 的兩個事件物件場景（scene 4、9） | 183 的標記沒有開場層物件，npcs/183.json 沒有 EObj。交任務只播繆恩的 scene 5。 | MEASURED-static |
| 65575 接任務時的第二次 accept | 65575 的場景 1 有淡出，前端走舊的場景清單路徑；場景 2 回傳 [1] 時前端會再向規則端要求一次 accept（既有規則 event_flow.py `_on_return`，本次未改），規則端以 `already-active` 拒絕後事件正常結束，任務維持已接。記錄裡會有一行 `quests: accept 65575 refused: already-active`，這是預期。客戶端實際回傳值為 INFERRED。 | MEASURED-static（test_opening.py 的靜態走查）／INFERRED |
| 65575 接任務後的「場景換區」 | 場景資料沒有換區目的地，前端不會換區。這是預期。 | MEASURED-static |
| 出生點是否就是原版的位置 | 原版首次登入的位置不在資料裡。採用 Opening 表 `POS_SEQ_1_CLOSED_RETURN_1` 的 Level 列（開場腳本把角色拉回的點），面向發任務的 NPC。 | INFERRED／implementation_choice |

因此：**新角色完成第一個任務後會停在開場區，出不去**。這是這一輪的已知狀態。關掉開關重登（第 6 節）只會讓角色**在那一場**暫時站在主城，存檔仍在開場區。建議用**新建的測試角色**做這次驗證，不要用想保留的角色名。

## 2. 準備

1. 規則端要用含本次修改的版本重新建置。`Play-Original.ps1` 只在 `work\original-front-build\bin\...\Reimagined.OriginalFront.dll` 不存在時才建置，所以請照平常核准的方式重建（代理人依規定沒有碰 `work/original-front-build`）。沒重建的話，規則端記錄不會出現任何 `OPENING` 字樣，行為與原本相同。
2. 在**同一個 PowerShell 視窗**先設定環境變數再啟動（規則端與前端由這個視窗啟動，會繼承變數）：

   ```powershell
   $env:OF_OPENING = '1'
   $env:OF_SCENES_NEW = '1'            # 66130／65575 帶過場動畫能力，沒有這個不會發任務
   $env:OF_QUEST_CUTSCENE_FLAGS = '0'  # 與 work/codex/takeover/live-checklist.md 相同；只有要比較時才改 0xC01
   .\Play-Original.ps1
   ```

   不要設 `OF_TEST_TERRITORY`、`OF_TEST_TOWN_POS`（測試輔助，會蓋掉出生位置）。
3. 記下本場的 stamp（記錄檔名裡的數字）。記錄位置：`work\original-client-run\logs\`
   - 規則端：`play-<stamp>-rules.log`
   - 前端：`play-<stamp>-front.log`，以及同一場的 `lobby-b-<數字>-play.log`（事件、場景記錄；兩個都搜尋。規則端傳來的文字在前端記錄裡以 `RULES ` 開頭）
   - `OF_EVENTS` 不用設（預設開）。`OF_QUEST_CUTSCENE_FLAGS` 預設就是 0，上面只是明寫。

啟動後先看規則端記錄，應該有（MEASURED-static 的預期文字）：

```
OPENING territory 182 (uldah, bg w1t1) served as its own map: collision and markers of city 130, no exits; new-career start (40.21,4.00,-151.39) [INFERRED: ...]
OPENING territory 183 (gridania, bg f1t1) served as its own map: ...
OPENING territory 181 (limsa, bg s1t1) served as its own map: ...
OPENING switch on (OF_OPENING=1): 3 opening territories; code only, never run live
```

沒有這四行＝開關沒傳到規則端，或 dll 沒重建。此時不要繼續。

## 3. 烏爾達哈（182）— 這一輪的主要驗證

| 步驟 | 操作 | 應該看到 | 記錄檔要找的字 |
| --- | --- | --- | --- |
| 1 | 在角色列表用遊戲自己的畫面**新建**角色，職業選劍術士、格鬥士或咒術士，登入 | 載入完成，不黑屏。角色在 182 的座標約 (40.2, 4.0, -151.4)，面前約 7 公尺是 **維蒙德**。腳踩在地面上，沒有掉落或卡在物件裡。地圖名稱是烏爾達哈現世回廊 | 前端：`OPENING select: new character -> opening territory 182`、`RULES selected {... "territory": 182 ...}`、`EVENTS flow for territory 182: ... placed NPCs`（資料檔有 13 個 NPC）。規則端：`CHARAMAKE created career ...`、`OPENING start: new career ... (uldah) -> territory 182 at (40.21,4.00,-151.39)`、`CHARAMAKE selected ... territory 182 at (40.21,4.00,-151.39) new` |
| 2 | 看四周 | 開場區的 NPC 有名牌：維蒙德、茨茨摩柯、布布庫里、尤尤塔吉、莫莫蒂、冒險者指導教官等。請留意一般主城的 NPC 與以太之光有沒有也出現（OPEN：開場區是否同時顯示主城層，客戶端自己決定） | 前端 `EVENTS` 開頭的生成記錄 |
| 3 | 和 **維蒙德** 對話，接受「歡迎來到沙漠之都」（66130） | 對話場景 0→1→2 依序播放，任務進日誌，可以再操作 | 前端記錄：`quest 66130 seq 0: SceneRun over interaction actor 1003987 (structure), plan [0, 1, 2]`，scene 0、1、2 的 `EventPlay` 各有 `EventReturn`，最後一個 `EventFinish`；規則端沒有 `quests: accept 66130 refused` |
| 4 | 走到流沙屋的 **莫莫蒂**（座標約 21.1, 7.5, -78.8；任務目標文字「和流沙屋的莫莫蒂對話」），對話交任務 | scene 4 是過場動畫，scene 5 是報酬畫面，任務完成，拿到 103 金幣與經驗值，可以再操作 | 前端：`SCENE hold on (...)`／`SCENE hold off (...)`、scene 4 的 `EventPlay` 與狀態 0 的 `EventReturn`、一個 `EventFinish`；規則端 `SCENE hold on: the world is paused while the player watches a cutscene`／`SCENE hold off: the world resumes`。黑屏或卡住時回報這幾行的前後各 20 行（與 live-checklist.md 的 66130 項相同） |
| 5 | 完成後再和莫莫蒂對話 | **不會**出現「冒險者入門」。這是第 1 節的已知限制 | — |
| 6 | 走向任一個通往其他區域的出口直到換區線 | 不會換區。OPEN：客戶端此時是停住、卡在黑幕還是可以走回來，請記錄實際表現 | 規則端：`TRAVEL zonejump <exitId> -> {...,"accepted":false,"reason":"opening-territory",...}`；前端記錄 `RULES travel: zone-line refused in the opening territory 182: you cannot leave yet; the next main quest takes you to the city` |
| 7 | 使用「返回」；若清單裡有以太之光也試一次傳送 | 都不會移動，沒有扣金幣 | 規則端：`TRAVEL travel-op return -> {... "reason":"opening-territory" ...}`、`TRAVEL teleport ... "reason":"opening-territory"` |
| 8 | 登出再登入同一角色（開關仍開） | 回到開場區的出生點（位置存的是出生點，不是登出時站的位置；城鎮內行走不存檔是既有行為） | 規則端：`CHARAMAKE selected ... territory 182 at (40.21,4.00,-151.39) existing`，**沒有**新的 `OPENING start` |
| 9 | 用一個**既有**角色登入 | 與平常完全相同（主城或原本存檔位置），不會進開場區 | 規則端該角色沒有任何 `OPENING` 行 |

若步驟 1 黑屏或載入失敗：回報前端兩個記錄檔各自的最後 40 行。這代表客戶端不接受以 182 進場，方案要改成審查報告的備案（把開場 NPC 併到主城，屬改編），請不要重試其他城市。

## 4. 格里達尼亞（183）

| 步驟 | 操作 | 應該看到 | 記錄檔要找的字 |
| --- | --- | --- | --- |
| 1 | 新建槍術士、弓術士或幻術士並登入 | 角色在 183（格里達尼亞新街），位置約 (124.7, -12.8, 144.8)，面前約 8 公尺是 **貝爾特南** | 規則端 `OPENING start: ... (gridania) -> territory 183 at (124.68,-12.83,144.76)`；前端 `EVENTS flow for territory 183: ... placed NPCs`（資料檔有 16 個 NPC） |
| 2 | 和 **貝爾特南** 對話，接受「歡迎來到森林之都」（65575） | 場景 0→1→2，任務進日誌 | 同烏爾達哈步驟 3。另外規則端會有一行 `quests: accept 65575 refused: already-active`（預期，見第 1 節） |
| 3 | 走到 **繆恩**（約 23.8, -8.0, 115.9；任務目標文字「和魔女咖啡館的繆恩對話」）交任務 | scene 5（報酬），任務完成 | `EventPlay` scene 5、`EventFinish`、規則端無拒絕 |
| 4 | 出口、返回、重登 | 同烏爾達哈步驟 6–8，territory 換成 183 | 同上 |

## 5. 利姆薩・羅敏薩（181）

| 步驟 | 操作 | 應該看到 | 記錄檔要找的字 |
| --- | --- | --- | --- |
| 1 | 新建斧術士或巴術士並登入 | 角色在 181，位置約 (-47.0, 20.0, -0.1)（高度 20 的那一層），面前約 9 公尺是 **利斯弗洛** | 規則端 `OPENING start: ... (limsa) -> territory 181 at (-46.98,20.00,-0.06)`；前端 `EVENTS flow for territory 181: ... placed NPCs`（資料檔有 18 個 NPC） |
| 2 | 和 **利斯弗洛** 對話 | **不會**發任務（65643 未列入）。只確認 NPC 有名牌、可以選取 | 前端可能有 `quest 65643 has no plan (not in playable.json): started and finished` |
| 3 | 出口、返回、重登 | 同上，territory 181 | 同上 |

利姆薩的上下層（升降梯）、古雷海法爾的場景順序這一輪都不驗。

## 6. 還原

1. 關閉遊戲（Play-Original 會一起停掉兩個服務）。
2. 在啟動用的視窗執行 `Remove-Item Env:OF_OPENING`（或開一個新的 PowerShell 視窗），再照平常啟動。
3. 關閉後：
   - 既有角色、以及在開關開啟期間沒有新建的角色：完全不受影響。
   - 在開啟期間新建、存檔位置在 181／182／183 的角色：登入時規則端**只在這一場**把它放到同一套場景的主城（128／130／132）同一座標，**存檔位置不變**（仍在開場區）。規則端記錄 `OPENING rollback (session only, save kept in 182): <id> -> city 130 at (...)`。這一步是 implementation_choice，只會作用在這類角色上。
   - 之後再設 `OF_OPENING=1` 登入，該角色回到開場區的存檔點，已接或已完成的第一個任務都保留，可以繼續找莫莫蒂／繆恩交任務（工程檢查，未實機）。
   - **已接但還沒交第一個任務的角色**（例如接了 66130 還沒找莫莫蒂、接了 65575 還沒找繆恩）：關閉開關的場次裡交不了，因為交任務的 NPC（莫莫蒂 1003988、繆恩 1001140）只存在開場區，主城沒有（MEASURED-static：npcs/130.json、132.json 沒有這兩個 id）。「冒險者入門」的發任務 NPC 也一樣只在開場區。任務留在日誌裡，重新開啟開關後回開場區再交。
   - **注意**：在關閉開關的那一場裡，請不要讓這類角色走換區線、傳送、用返回或進副本。這些移動會照常把目的地存檔，存檔位置一離開開場區，之後再開開關也不會回去，已接的第一個任務就交不了、後續主線也接不到（玩家操作沒有辦法把角色放回開場區。INFERRED，只讀程式未檢查：開關開啟時規則端的測試輔助指令 `travel to 182` 會把角色放到該區第一個 PopRange 並存檔，屬標示過的測試輔助，不是正常流程）。測試角色請當作可丟棄的。
4. 若不想保留測試角色，用遊戲角色列表的刪除功能（大廳記錄是軟刪除，存檔不動）。
5. 程式面要完全退回：本次改動集中在 `OF_OPENING` 判斷之後，另有一個只在開關關閉時、且存檔位置在開場區才會走到的還原分支（只影響當場進場位置，不寫存檔）。未提交任何 git 變更。

## 7. 回報時請附

- 本場 stamp、建置時間、設定的環境變數。
- 每個城市步驟 1 的畫面（出生位置與周圍 NPC）。
- 失敗時間點前後各 20 行的規則端與前端記錄（刪去個人路徑與帳號資訊）。
- 步驟 6 走進換區線時客戶端的實際表現（這一項目前是 OPEN）。
