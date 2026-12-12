# 下一場實機清單（擁有者操作）

寫於 2026-12-12，只整理本機既有文件與資料。**沒有啟動遊戲、前端或規則端，沒有送出任何輸入。** 下面「預期」都不是已知的客戶端行為。
標記：MEASURED-live＝已有實機記錄；MEASURED-static＝讀本機資料；INFERRED＝推論；OPEN＝要靠這場回答；待實作＝程式還沒進主線，這場先不要做。
排序依「解開最多後續」：1 升到 Lv4 → 2 換區救援 → 3 對話隱藏 HUD → 4 事件物件與多 NPC 交付 → 5 任務戰鬥進場 → 6 利姆薩與格里達尼亞開場。

## 0. 啟動（每一場都先做）

1. 重建規則端（`Play-Original.ps1` 只在 dll 不存在時才建置）。指令見 work/e26/live/00-merged-checklist.md 第 0 節第 1 點。
2. 用存檔副本（放在 `state\original-client-runs\<名稱>`，`setlevel` 才能用）。測試輔助 `travel to ...` 只能寫進控制檔 `work\original-client-run\logs\play-control.txt`，打在聊天欄無效。
3. 同一個 PowerShell 視窗、啟動前設開關；每一場開新視窗，或先清掉：

```powershell
Remove-Item Env:OF_* -ErrorAction SilentlyContinue
```

基本啟動行（第 1、2 項共用；其他項在這行前面加各自的開關）：

```powershell
$env:OF_ZONELINE_RESCUE='1'
.\Play-Trial.cmd -Roam -State <副本資料夾>
```

`Play-Trial.cmd` 已設 OF_OPENING、OF_SCENES_NEW、OF_QUEST_CUTSCENE_FLAGS=0、OF_QUEST_INTRO、OF_QUEST_SCENE_FLAGS=1；`-Roam` 經 `%*` 傳到 `Play-Original.ps1` 的 `-Roam`（MEASURED-static，Play-Trial.cmd 末行、Play-Original.ps1:18、:37）。第 3 項另設 `OF_TRIAL_SCENE_FLAGS='3'`。
每一場回傳：`work\original-client-run\logs\` 的 `play-<stamp>-rules.log`、`play-<stamp>-front.log`、同場 `lobby-b-<數字>-play.log`，設了哪些開關，做到第幾步，畫面與預期不同處。卡住時附兩個前端記錄最後 40 行。

---

## 1. 烏爾達哈 Lv3 → Lv4，再到 Lv4 主線站（最先做）

規格：work/e26/specs/wp-level-bridge.md。狀態：只有工程檢查與計算；`-Roam` 對 Lv3 近戰角色沒有實機記錄（OPEN）。

**事實（MEASURED，計算自本機資料與第二場記錄）**
- 開場兩個任務後是 Lv3，經驗 11/300（規則端記錄 `level-shown after quest: Lv2->3 exp 33->11`）。Lv4 要 300 點。
- 一般升級輸入：**交件前經驗至少 110/300**，因為入門任務（EF 400，Lq 1）在 Lv3 交件給 +190；109 只到 299/300（出處 work/e26/live/codex-round2.md；110+190=300 與 wp-level-bridge.md 第 1.1 節的 +190 相符）。
- 殺怪經驗遠大於任務經驗：Lv1 怪 +48、Lv2 +108、Lv3 +180、Lv4 +264（Lp3）。依該檔第 1.4 節，8 個起始職業的 Lv4 都落在第一個職業任務的 9 次擊殺之內（第 3 到第 7 次），先於第一次交件。
- 缺口是距離：第二場到 140／141 的落點離最近的怪 47.7 m／51.5 m，自動交戰半徑 30 m，所以記錄 `ENGAGE ... no-target-nearby`。

**做法（格鬥士「測試」的路線；其他職業照 wp-level-bridge.md 第 1.3 節的表）**
1. 基本啟動行。日誌看 66069「疾風迅雷的格鬥士」（伽伽魯納@130 發，哈蒙@130 報告）。若待辦還是「和哈蒙對話」，**先對話**：該步驟之前的擊殺不計。
2. 待辦出現三個 0/3：星點栗鼠、大黃蜂、猛烈鼩鼱。走 130→131（換區線 2377064）→141（2376287）。星點栗鼠在 140 與 141 都有，大黃蜂與猛烈鼩鼱只在 141。
3. 到 141 後站著看 10 秒：`-Roam` 應自己走向最近的怪。若 10 秒仍不動，手動走近約 50 m 讓自動交戰接手。
4. 看：聊天欄「獲得了 N 點經驗值」、待辦計數、等級 3→4。預期 3 到 7 次擊殺內升 Lv4；有 11 點起始經驗，可能早一次（INFERRED）。HP 85 打 Lv3 到 Lv4 的怪，記下有沒有死亡、`OF_DEATH_RETURN` 的結果（OPEN）。
5. 打滿九隻回 130（乙太之網 125→9 在第二場可用），向哈蒙報告；預期 +165（Lv4）或 +139（Lv5）。再接 66089「一擊」（哈蒙）。
6. **Lv4 主線站**：到 130 找莫莫蒂（1001353，約 21.1, 7.5, -78.8）。
   - 升級前（Lv3）看她是否給「前往烏爾達哈調車庫」（66131，Lv4）。預期不給，因為等級關卡在規則端（ClientQuests.cs:303，MEASURED-static）；有沒有任務標記是 OPEN。
   - 升級後接 66131，目的地是 141 的帕帕夏恩（1003995，約 75.3, 2.1, 316.4）。到他那裡交任務。
   - 前置：66104／66105／66106 任一完成（playable.json）。

**開關**：基本啟動行即可，不需要 `OF_QUEST_TEST_AID`。**不要**用 `/say goto level` 之類的測試輔助，除非 `-Roam` 失敗（這場要量自然流程）。
**要看的記錄行**：規則端 `ENGAGE`、`level-shown`、`quest-kill`／`quest-update`、`UNKNOWN`；前端 `ROAM`。
**未實作（待實作，不要期待）**：只擊殺有任務目標的怪的「任務感知 roam」（`OF_ROAM_QUEST`，規格 F2）、升級的規則端記錄行（F7）、離出口更近的換區落點（F3）。

**回傳**：升到 Lv4 的第幾次擊殺、`-Roam` 開始走的秒數、有無死亡、66131 在 Lv3 與 Lv4 各自的行為。

---

## 2. 強制拒絕換區線 → 救援

規格：work/e26/plan/refuse-zoneline-aid.md；步驟全文 work/e26/live/small-aids.md A 節。狀態：控制指令已進主線（`travel refusezone`，87/87 Python 檢查）；救援本身沒有實機證據（第二場五次換區都成功，救援從未觸發，OPEN）。

**開關**：基本啟動行（有 `OF_ZONELINE_RESCUE=1`）。控制指令（寫進控制檔，協調者代下）：

```powershell
Add-Content 'D:\Download\remake\work\original-client-run\logs\play-control.txt' 'travel refusezone silent'
```

| 步 | 做什麼 | 預期（INFERRED） | 記錄行 |
| --- | --- | --- | --- |
| 2-1（基準，可選） | 不設救援，下 `silent`，走進 130→131 出口 | 記 `WARNING rescue switch off`；若真的黑畫面不回來，這就是要救的問題，之後重開 | `WARNING rescue switch off` |
| 2-2 | 設救援，下 `travel refusezone silent`，走進出口 | 黑畫面，約 3 秒後回到出口前方一段距離、面向離開出口；能操作 | `ZONEJUMP`、`ZONELINE armed exit N`、`ZONELINE TESTAID refusezone silent: 527 exit N not forwarded`、`ZONELINE rescue rezone exit N: no answer after 3.0 s`、`REZONE same territory`、`ZONE change -> <同一區>` |
| 2-3 | 下 `travel refusezone refuse`，再走進出口 | 0.1 秒後前端自己餵拒絕，3 秒內開始重讀 | `...refusal in 0.1 s`、`TRAVEL result zone-line accepted=False reason=TESTAID refusezone`、`ZONELINE rescue rezone exit N: refused: TESTAID refusezone` |
| 2-4（對照） | `travel refusezone off`，同一出口 | 正常換區 | 無救援行 |
| 2-5（可選） | `travel refusezone refuse 4`，連走四次 | 第四次 `ZONELINE rescue stopped exit N`，用 `travel rezone` 恢復 | 同左 |
| 2-6（可選） | 另設 `$env:OF_ZONELINE_RESCUE_MODE='release'` 重做 2-3 | 看只放開條件能否解黑畫面（OPEN） | `ZONELINE rescue release`、`UpdatePosition resumed` 或 `escalated` |

重點：2-2 與 2-3 在畫面上成功才是救援的第一個實機證據。回報每步看到的畫面。

---

## 3. 對話隱藏 HUD（旗標表第 3 段）

規格：work/e26/plan/hud-talk-flags.md；全文 work/e26/live/small-aids.md B 節。狀態：已進主線（預設關，工程檢查）；旗標數值 INFERRED。已有的實機樣本：66130 場景 4 用 0xC02，HUD 隱藏、返回正常（MEASURED-live，第二場）。

**開關**（新角色，新視窗）：

```powershell
$env:OF_TRIAL_SCENE_FLAGS='3'
.\Play-Trial.cmd
```

前端記錄開頭要有 `EVENTS sceneflags: OF_QUEST_SCENE_FLAGS=3 applies 29 of 84 table rows ... talk rule OF_QUEST_TALK_FLAGS=0x800 ...`（缺＝沒傳到）。

| 步 | 做什麼 | 看什麼 |
| --- | --- | --- |
| 3-1 | 維蒙德（1003987）接受詢問先按 Esc 拒絕，再接 66130「歡迎來到沙漠之都」 | 對話時熱鍵列、隊伍、地圖、聊天是否隱藏；是否選項仍可用；結束後全部回來。記錄 `sceneflags: quest 66130 table flags {0: '0x800', 2: '0x800'}`、`EventPlay` 旗標、`EventReturn` |
| 3-2 | 「冒險者入門」接受詢問與公會對話 | 接任務場景 50 不應被改（旗標 0） |
| 3-3 | 交 66130 給莫莫蒂 | 場景 4 仍是 0xC02；場景 5 報酬視窗**不**套用，應照常出現（報酬視窗被一併隱藏是 OPEN 風險） |
| 3-4 | 新角色另設 `$env:OF_QUEST_TALK_FLAGS='0x2000'` 重做 3-1 | 只隱藏熱鍵列，還是更多？告訴我們偏好 0x800 或 0x2000 |

注意：連續兩個對話場景之間 HUD 可能閃一下；事件沒關時 HUD 可能維持隱藏，重登可恢復。有閃爍或卡住請記是哪個 NPC。商店、乙太之光選單與沒有任務的 NPC 一般對話不受影響（未做，待實作）。

---

## 4. 事件物件點擊量測（65913／66003）與多 NPC 交付

規格：work/e26/specs/wp-handover-eobj.md；步驟：work/e26/live/stations.md 第 3 節、work/e26/live/trade-multi.md。狀態：兩者都只有工程檢查；點物件客戶端送什麼是整條線最大的 OPEN（從來沒有記錄過）。

**4A 事件物件（一起裝入兩個試驗任務）**

```powershell
$env:OF_QUEST_TRIAL='65913,66003'; $env:OF_QUEST_EOBJ='1'
$env:OF_QUEST_TEST_AID='1'; $env:OF_OWNER_TEST='1'; $env:OF_SCENE_PROBE='1'
.\Play-Trial.cmd -State <副本資料夾>
```

規則端與前端都要有 `STATION quest <id> ...closed capabilities ['eobj-interact'] waived`；規則端少了＝沒重建。

| 任務 | 前置（聊天欄） | 發任務 | 點的物件（x, y, z，MEASURED-static npcs/*.json） |
| --- | --- | --- | --- |
| 65913「蒼月茸的威脅」（148） | `/say setlevel 10`、`/say questgrant 65912` | 歐夏・嘉布（約 -127.0, 4.1, -44.3；`travel to 148 -127.0 4.1 -44.3`） | 四個「蒼月茸」：(-189.2, 30.4, -98.8)、(-164.1, 23.0, -86.2)、(-151.2, 14.4, -73.0)、(-169.3, 18.6, -72.1)；回報希歐多爾 |
| 66003「芳香的陸上勇者」（134） | `/say setlevel 5`、`/say questgrant 66002` | 加肯特 1002627（203.4, 111.7, -213.9）→羅特威達 1002629（52.8, 64.5, -185.7）→三處黑土：(-129.4, 46.7, -192.5)、(-121.8, 46.0, -210.8)、(-132.9, 45.4, -228.9) | 回報佛茹阿爾 1002631（0.0, 57.9, -308.8） |

每個任務**第一次點擊**記七件事：(1) 物件看不看得到、能不能選取；(2) 點擊到下一個伺服器封包之間的原始 `IPC#<n> op=<opcode> len=<len>` 行；(3) `SCENEPROBE start` 行（要看 `kind=`、`target=`、`handler=`）；(4) `station eobj:` 行（`target type N`）；(5) 有沒有讀條或動作；(6) 規則端 `quest-result interact accepted/refused: <原因>`；(7) 同一物件再點一次（預期規則端 `already-credited`，前端會先再播一次場景）。
- 看不到物件：關掉，加 `$env:OF_QUEST_EOBJ_SPAWN='1'`；仍點不到再加 `$env:OF_QUEST_EOBJ_SPAWN_HANDLER='0'`。
- 點了完全沒有 `SCENEPROBE start`：把前後原始 IPC 行交回（載體可能不是 Talk 766，要依此決定下一步）。
- 66003 回報時預期 5→94 兩個場景：交付視窗與報酬，目前只播 94（66003 的交付接線屬規格 WP-B，**待實作**）。
- 結果對應表與 65915 選做步驟見 stations.md 第 3 節。

**4B 多 NPC 交付（66207「美味的慰勞品」，141）**

```powershell
$env:OF_QUEST_ALLOW_HANDOVER='1'; $env:OF_QUEST_TRADE_MULTI='1'; $env:OF_QUEST_TRIAL='66207'
$env:OF_QUEST_TEST_AID='1'; $env:OF_OWNER_TEST='1'; $env:OF_SCENE_PROBE='1'
.\Play-Trial.cmd -State <副本資料夾>
```

前端要有 `TRADE-MULTI quest 66207 美味的慰勞品 enabled` 與 `TRADE-MULTI scene overlay installed`，沒有 `TRADE-MULTI ignored`。`/say setlevel 4`、`/say questgrant 66131`。

1. 帕帕夏恩（1003995，75.3, 2.1, 316.4）接任務；待辦「將黃昏捲餅交給衛兵」0/3。
2. 看貴重物品／事件道具清單有沒有黃昏捲餅 ×3（沒有也記下，並繼續）。
3. 認真的銀胄團衛兵（1004600，126.0, 14.5, 278.5）：交付視窗先按**取消**（任務不變，可走動），再交談按**確定**（預期 1/3，播感謝場景 5）。
4. 再找 1004600：預期前端 `trade-multi: NPC 1004600 already delivered` 直接結束，或視窗再開、規則端回 `already-credited`；記是哪一種。
5. 嚴肅的銀胄團衛兵（1004599，89.9, 4.6, 425.4）、忠實的銀胄團衛兵（1004601，-62.4, 4.6, 261.3）。第三次之後才變 seq 255，不能提早完成。
6. 回報帕帕夏恩：報酬場景 10，只給一次。
7. 反向（新副本）：不設 `OF_QUEST_TRADE_MULTI`，66207 不在可接清單。

停止條件：視窗放不進物品，或客戶端送 yield 而非場景回傳——記行原文後停在這步（載體假設錯）。唯一的實機依據是 66104 的取消回傳 []、確定回傳 [1]（MEASURED-live）。
**待實作／不在這場**：66003、65938 的交付接線；65856「成功的兩面」不在可接清單；66039「奪回娜夏孔雀石！」沒有試驗檔，缺 Codex 資料。

---

## 5. 任務戰鬥進場

規格：work/e26/specs/wp-quest-battle.md。**只有進場詢問已進主線；真正進戰鬥區域的 `instance` 模式與 `OF_QB_WIRE` 模組未進主線（待實作，這場不要做 L-2 以後）。** 其中 qb-1 至 qb-4 為平行補丁，尚未合併。

```powershell
$env:OF_QUEST_EOBJ='1'; $env:OF_QUEST_BATTLE='prompt'
$env:OF_QUEST_TEST_AID='1'; $env:OF_OWNER_TEST='1'; $env:OF_SCENE_PROBE='1'
.\Play-Trial.cmd -State <副本資料夾>
```

（`prompt` 兩端都要吃到；規則端有 `STATION TRIAL switches on` 才算。）
1. `/say setlevel 5`、`/say questgrant 65999`。
2. 到中拉諾西亞（134）找修太爾威爾恩（1002626，207.3, 112.8, -222.4），接 66079「海詞石窟的潛伏者」。
3. 到「海詞石碑」（-58.6, 27.2, -141.8）點它。
4. 預期（INFERRED）：出現詢問視窗，前端 `station eobj: seq 1, plan [3] ..., QUEST-BATTLE PROMPT`。記下**視窗文字原文**；選「是」與「否」各自的回傳原始參數，以及規則端 `refused` 原因（`prompt` 模式選是會被拒，任務不變，這是預期）。
5. 要看的問題：由哪個實體開窗（NPC 或事件物件，Talk 766 的目標）、場景編號、`UpdateQuest` 前後序號。這回答規格 3.1 與「是」的回傳形狀。

`aid-win` 是跳過戰鬥的測試輔助，只在要測試後面回報步驟時另開一場，不算驗收。

---

## 6. 利姆薩與格里達尼亞開場

全文：work/e26/plan/live-limsa-gridania.md（含逐步表、座標與記錄行）。181 與 183 **沒有任何一項是 MEASURED-live**；烏爾達哈只當類比。

**利姆薩（181→128／129），斧術士**

```powershell
$env:OF_QUEST_TRIAL='65643'; $env:OF_SCENE_PROBE='1'; $env:OF_ZONELINE_RESCUE='1'
.\Play-Trial.cmd -State <副本資料夾>
```

規則端要有 `QUEST TRIAL: 65643 歡迎來到海洋之都 added`；缺＝沒重建。65643 的場景順序是 INFERRED。巴術士只能做到 65643（沒有 65645 的供應，OPEN）。
1. 新建斧術士，人在 181 約 (-47.0, 20.0, -0.1)，面前利斯弗洛（1001028）。若點了沒有任何 Talk，控制檔下 `travel openmode arg` 再 `travel rezone`。
2. 利斯弗洛接 65643「歡迎來到海洋之都」：先 Esc 拒絕一次再接受。
3. 古雷海法爾（1002732，約 11.2, 21.0, 13.4，距出生點約 57 m）：先選不乘坐再選乘坐。乘坐後預期到 (10.2, 40.0, 14.5)；重登仍在上層。
4. 巴德龍（1002697，20.3, 40.2, -6.1）交任務：過場 202 與報酬（內容未在本機核對，OPEN）；HUD 預期不隱藏（旗標表沒有這個任務的列）。
5. 再對巴德龍：預期出現「冒險者入門」（65644）。**試驗任務與冒險者入門兩個開關一起開沒有任何工程檢查**。分支 A 供應；分支 B `quest 65644 not available`；分支 C 接了卻異常，回報。
6. 接受後換到 128，同座標。乙太之光在 129 下層甲板約 (-84.0, 20.8, 0.0)；再找斯沃茲佈雷特（1001217）交道具（取消與確定各一次）；回 128 找布拉烏托塔（1000926）行會；最後向沉溺海豚亭的巴德龍（1000972）報告，預期 Lv3。

**格里達尼亞（183→132／133），槍術士、弓術士或幻術士（先做一個）**

```powershell
.\Play-Trial.cmd -State <副本資料夾>
```

不需任何試驗開關。
1. 人在 183 約 (124.7, -12.8, 144.8)，面前貝爾特南（1001148）。接 65575「歡迎來到森林之都」。規則端有一行 `quests: accept 65575 refused: already-active` 是預期。
2. 回報魔女咖啡館的繆恩：183 的 1001140（23.8, -8.0, 115.9）。交任務預期**沒有過場動畫**（過場 29 掛的事件物件 2001659 前端不服務）；是否真的沒有，是這場要量的。
3. 接「冒險者入門」（65621 槍術士／65659 弓術士／65660 幻術士），換到 132 後：乙太之光 (32.9, 2.7, 30.0)；對應行會接待員（吉莉安 1000251、艾塞麗娜 1000197、瑪代勒 1000323）；帕瑟蒙特雷（1000768）；回 132 找繆恩（1000100）。
4. 132 的繆恩（1000100）是任務圖層 NPC，預設不送生成，客戶端會不會顯示是 OPEN；看不到請記下所在區域。

兩城共同回傳：規則端啟動行（OPENING territory 181／183、`OPENING switch on`）、前端 `EVENTS flow for territory <區>: <N> placed NPCs`（181＝18、183＝16）、每個場景的 `EventPlay`／`EventReturn`／`EventFinish`。

---

## 7. 還原

關遊戲，開新的 PowerShell 視窗即可（所有開關預設關）。接了試驗任務的存檔，關掉 `OF_QUEST_TRIAL` 後規則端不認得該任務，請只用副本。

## 8. 只有實機能回答的問題（彙整）

1. `-Roam` 能否讓 Lv3 近戰角色從 140／141 落點自己走到怪，並完成 Lv3→Lv4（第 1 項）。
2. 莫莫蒂在 Lv3 是否顯示 66131 的標記（第 1 項）。
3. 黑畫面救援的畫面是否真的恢復（第 2 項）。
4. 一般對話用 0x800 還是 0x2000 才像原版；報酬視窗是否被一併隱藏（第 3 項）。
5. 點任務事件物件，客戶端送的是 Talk 766 還是別的載體；物件是否自己顯示（第 4A 項）。
6. 交付視窗是否沿用場景回傳載體；道具是否依任務變數顯示（第 4B 項）。
7. 任務戰鬥詢問由哪個實體開窗、視窗文字與回傳形狀（第 5 項）。
8. 181／183 的 Talk 是否在 arg＝區域編號下自動送出；利姆薩 65643＋65644 兩個開關同開能否走完（第 6 項）。

## 9. 名稱核對紀錄

本檔出現的 NPC 名稱已逐一對照 `data/original-client/npcs/<區>.json` 的 `name`（TC 原文，基底編號相符）：維蒙德、莫莫蒂、伽伽魯納、哈蒙、帕帕夏恩、三名銀胄團衛兵、修太爾威爾恩、加肯特、羅特威達、佛茹阿爾、利斯弗洛、古雷海法爾、巴德龍（181 與 128）、布拉烏托塔、斯沃茲佈雷特、貝爾特南、繆恩（183 與 132）、吉莉安、艾塞麗娜、瑪代勒、帕瑟蒙特雷。任務名稱對照 playable.json 與 quests/trial/<id>.json：66069、66089、66131、66207、65913、66003、66079、65643 等一致。「蒼月茸」「潮濕的黑土」與 65913 第一個物件座標、66003 第一個物件座標已重讀 npcs/148.json、134.json 確認；其餘物件座標引自 wp-handover-eobj.md B-1、stations.md，未逐一重讀。歐夏・嘉布與希歐多爾的名稱來自 trial/65913.json。
