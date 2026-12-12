# E27 small-aids 實機步驟（由擁有者操作）

狀態：本檔內容只經過工程檢查（Python 測試），**沒有任何一項在遊戲裡跑過**。代理人沒有啟動遊戲、前端或規則端。
標記：INFERRED＝推論或參考資料；OPEN＝未知，要靠這次實機回答。工程說明：docs/original-client-play.md 的「E27 small-aids」。
建議用新建的測試角色與存檔副本（`-State <副本資料夾>` 照樣傳給 Play-Trial.cmd）。

## A. 換區線救援的測試輔助 `travel refusezone`（OF_ZONELINE_RESCUE）

規格：work/e26/plan/refuse-zoneline-aid.md。控制指令由協調者寫進 work\original-client-run\logs\play-control.txt，擁有者不用打字。這是測試輔助（TEST AID），不是正式玩法；每下一次只作用在「下一次」換區（可加次數）。

啟動（同一個 PowerShell 視窗）：

```
$env:OF_ZONELINE_RESCUE='1'
.\Play-Trial.cmd
```

站在任何有一般出口（換區線）可以走進去的地方，例如 130 往 131 的出口。

1. （可選，基準）不設 `OF_ZONELINE_RESCUE`，協調者下 `travel refusezone silent`。記錄會出現 `WARNING rescue switch off`。走進出口：若客戶端真的卡在黑畫面、不會恢復，這就是要救的問題。之後要重開。
2. 協調者下 `travel refusezone silent`，走進出口。
   - 記錄依序：`ZONEJUMP (...)`、`ZONELINE armed exit N ...`、`ZONELINE TESTAID refusezone silent: 527 exit N not forwarded ...`，約 3 秒後 `ZONELINE rescue rezone exit N: no answer after 3.0 s ...`、`REZONE same territory ...`、`ZONE change -> <同一區> ...`。
   - 請看畫面：黑畫面後回到出口前方一段距離、面向離開出口的方向；能操作；地圖與隊友正常。
3. 協調者下 `travel refusezone refuse`，再走進出口。
   - 記錄：`ZONELINE TESTAID refusezone refuse: 527 exit N not forwarded; refusal in 0.1 s`、`TRAVEL result zone-line accepted=False reason=TESTAID refusezone`、`ZONELINE rescue rezone exit N: refused: TESTAID refusezone`、`REZONE ...`。重讀應該在 3 秒內開始。
4. 對照：不下指令（或下 `travel refusezone off`），同一出口應正常換到下一區。
5. （可選，連續保護）`travel refusezone refuse 4`，連走 4 次出口。第 4 次記錄是 `ZONELINE rescue stopped exit N ...`，此時用 `travel rezone` 恢復。
6. （可選，release 模式）重開時另加 `$env:OF_ZONELINE_RESCUE_MODE='release'`，重做第 3 步。記錄 `ZONELINE rescue release`，之後是 `UpdatePosition resumed, no escalation` 或 3 秒後 `escalated`。只放開條件（792）能不能解除黑畫面是 OPEN，這一步就是在量它。

請回報第 1–6 步各自看到的畫面。第 2、3 步在畫面上成功，才是救援的第一個實機證據。

## B. 一般對話隱藏 HUD：旗標表第 3 段（`OF_QUEST_SCENE_FLAGS=3`）

規格：work/e26/plan/hud-talk-flags.md。模式 1、2 完全不變。模式 3＝模式 1 的過場列＋「對話規則」：角色為 offer（接受詢問）／talk／accepted，而且不是過場、沒有淡入淡出、不是空場景、不是報酬視窗、不是交付物品（NpcTrade）、不是戰鬥詢問的場景，送 `OF_QUEST_TALK_FLAGS`（預設 0x800 HIDE_UI；只接受 0x800 或 0x2000 HIDE_HOTBAR，其他值一律用 0x800 並在記錄註明）。商店、乙太之光選單、SwitchTalk、沒有任務的一般 NPC 對話（平面 DefaultTalk）不受影響。「冒險者入門」（intro_tour）的接受詢問與公會對話也套用；接任務場景 50 等「最後是淡出」的場景仍由 `OF_QUEST_INTRO_FADE_FLAGS` 決定（未設＝0）。
所有旗標數值都是 INFERRED（3.3 參考腳本：plain 對話大多用 HIDE_HOTBAR，HIDE_UI 只見於過場類場景）；台服 7.3 對話要用哪一個是 OPEN。

啟動（同一個 PowerShell 視窗，新角色）：

```
$env:OF_TRIAL_SCENE_FLAGS='3'
.\Play-Trial.cmd
```

前端記錄開頭應有 `EVENTS sceneflags: OF_QUEST_SCENE_FLAGS=3 applies 29 of 84 table rows ... talk rule OF_QUEST_TALK_FLAGS=0x800 ...`。

| 步 | 做什麼 | 看什麼 | 記錄 |
| --- | --- | --- | --- |
| B-1 | 點維蒙德，接受詢問先按 Esc 一次（拒絕），再點一次並接受 66130 | 對話時 HUD 是否整個隱藏（熱鍵列、隊伍、地圖、聊天）；接受／拒絕的是非選項仍能用；結束後 HUD 全部回來 | `sceneflags: quest 66130 table flags {0: '0x800', 2: '0x800'}`、`EventPlay` 旗標、`EventReturn` |
| B-2 | 「冒險者入門」接受詢問（scene 0）與公會對話 | 同上；接任務場景 50 不應被這條規則改動（旗標 0） | intro 的 `EventPlay` 旗標 |
| B-3 | 交 66130 給莫莫蒂 | scene 4 過場仍是 0xC02（與模式 1 相同）；scene 5 報酬視窗**不**套用（旗標 0），應照常出現 | `table flags {4: '0xc02'}` |
| B-4 | 換一個新角色，另加 `$env:OF_QUEST_TALK_FLAGS='0x2000'` 重做 B-1 | 只有熱鍵列隱藏，還是更多？告訴協調者偏好 0x800 或 0x2000 | 記錄的值變成 `0x2000` |

注意（OPEN）：連續兩個對話場景之間 HUD 可能閃一下（旗標是每個場景各自送）；若對話沒有正常結束（事件沒關），HUD 可能維持隱藏，此時重登。有閃爍或卡住請記下是哪個 NPC。

結束後：`Remove-Item Env:OF_TRIAL_SCENE_FLAGS, Env:OF_QUEST_TALK_FLAGS, Env:OF_ZONELINE_RESCUE, Env:OF_ZONELINE_RESCUE_MODE -ErrorAction SilentlyContinue`（或開新的 PowerShell 視窗）。
