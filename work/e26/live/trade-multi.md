# E27 多人交付物品（trade-multi）實機步驟（由擁有者操作）

狀態：本檔內容只經過工程檢查（Python 與 .NET 測試），**沒有任何一項在遊戲裡跑過**。代理人沒有啟動遊戲、前端或規則端。
標記：MEASURED-live＝實機記錄證實；INFERRED＝推論；OPEN＝未知，要靠這次實機回答。工程說明：docs/original-client-play.md 的「E27 handover」。規格：work/e26/specs/wp-handover-eobj.md 的 WP-A。
唯一的實機依據：「冒險者入門」的 NpcTrade（66104）按取消回傳 []、按確定回傳 [1]，都走一般的場景回傳（MEASURED-live，play-1797087540-front.log 行 3356／3413／3457）。本檔的任務是否一樣是 INFERRED。

## 0. 準備

1. **先重建規則端**（新增 QuestTradeMulti.cs，改了 ClientQuests.cs、RunService.Quests.cs、QuestHost.cs），指令同 work/e26/live/00-merged-checklist.md 第 0 節第 1 點。
2. 用存檔副本（放在 `state\original-client-runs\<名稱>` 底下，`setlevel` 才能用），啟動時 `-State <副本資料夾>` 照樣傳給 Play-Trial.cmd。
3. 同一個 PowerShell 視窗、啟動**之前**設定（前端與規則端都讀這些變數；`OF_SCENES_NEW=1` 已由 Play-Trial.cmd 設定）：

```
$env:OF_QUEST_ALLOW_HANDOVER='1'
$env:OF_QUEST_TRADE_MULTI='1'
$env:OF_QUEST_TRIAL='66207'
$env:OF_QUEST_TEST_AID='1'
$env:OF_OWNER_TEST='1'
$env:OF_SCENE_PROBE='1'
.\Play-Trial.cmd -State <副本資料夾>
```

## 1. 試驗任務 66207「美味的慰勞品」（141，三名衛兵各交一次）

| # | 做法 | 預期（INFERRED） | 要記下 |
| --- | --- | --- | --- |
| 0 | 進遊戲後看前端記錄，再 `/say setlevel 4`、`/say questgrant 66131`。 | 有 `TRADE-MULTI quest 66207 美味的慰勞品 enabled` 與 `TRADE-MULTI scene overlay installed`，EVENTS 行是 `hand-over on`；沒有 `TRADE-MULTI ignored`。 | 這幾行原文 |
| 1 | 141 帕帕夏恩 1003995（75.3, 2.1, 316.4）接任務。 | 任務日誌出現，待辦「將黃昏捲餅交給衛兵」0/3。 | 規則端 `quest-result accept` 的 entry（UI8AH 0、UI8CH 3） |
| 2 | 打開貴重物品／事件道具清單。 | 黃昏捲餅 ×3。 | 看到什麼；沒有就記下（代表「事件道具＝任務變數」的推論錯了），繼續做 |
| 3 | 找認真的銀胄團衛兵 1004600（126.0, 14.5, 278.5）交談，交付視窗按**取消**。 | 沒有規則端操作，任務不變，人可以走動。 | 前端 `SCENEPROBE return ... scene=4`、`quest return tail [...] stripped`；是否同 66104 的一般場景回傳（710 類） |
| 4 | 再交談一次，放入物品按**確定**。 | 送出 hand-over（NPC 1004600），規則端接受仍在 seq 1，UI8AH 1、UI8CH 2；接著播感謝場景 5；日誌 1/3。 | 原始 op／長度／參數。若視窗裡沒有物品可放，或客戶端送的是 yield（147 類）而不是場景回傳，記下 `YIELD` 之類的行並停在這裡：載體或道具數值的假設錯了 |
| 5 | 再找 1004600 交談一次。 | 前端直接結束，不開視窗（記錄 `trade-multi: NPC 1004600 already delivered`）。 | 也可能視窗又開、規則端回 `already-credited`；兩種都可以，記下是哪一種 |
| 6 | 再交給嚴肅的銀胄團衛兵 1004599（89.9, 4.6, 425.4）與忠實的銀胄團衛兵 1004601（-62.4, 4.6, 261.3）。 | 第三次之後才變成 seq 255，日誌「向帕帕夏恩報告」；之前**不能**提早完成。 | 每次交付後的 entry；前端記錄裡不能有 `quest-op talk` |
| 7 | 回報帕帕夏恩 1003995。 | 報酬場景 10，任務完成，只給一次報酬。 | 記錄與報酬封包 |
| 8 | 反向測試（新的存檔副本）：兩端都不設 `OF_QUEST_TRADE_MULTI`，其他照設。 | 66207 不會出現在可接清單。若用 `questop accept 66207 1003995` 測試輔助硬接，交付被拒 `trade-multi-off`，任務不前進。 | 拒絕那一行 |

通過標準（第一階段）：第 3、4、6 步各看到一次；沒有提早完成；取消後沒有卡在事件狀態。其餘仍 OPEN，結果回傳時一併記下。

## 2. 之後的變化（試驗任務通過後才做；每一項都要先有上游狀態）

- 66003「芳香的陸上勇者」：三袋黑土之後（WP-B 的 EObj 試驗，見 work/e26/live/stations.md）回報佛茹阿爾 1002631。開關另加 `OF_QUEST_EOBJ=1`，`OF_QUEST_TRIAL='66003'`。預期先開交付視窗（場景 5，潮濕的黑土 ×3），確定後才是報酬場景 94（5→94 的連結是 INFERRED）。關掉 `OF_QUEST_TRADE_MULTI` 時直接播 94（與目前相同）。
- 65938「土地的希望」：K1 討伐之後回報雨燕塔殖民地的利爾夫 1003244（138）。另加 `OF_QUEST_EVENT_ENEMIES=1`，`OF_QUEST_TRIAL='65938'`。預期先播交付場景 6 再播報酬 90；但交付到底是由 NPC 還是第 1 段的物件 2001257 開啟，是 OPEN（Codex A17），這裡只是標明的候選。
- 65856「成功的兩面」：資料已備，但還帶著未開放的 quest-battle，也不在 station-trial.json，所以**不會出現在可接清單**（規格 A-8，WP-B 要加一行）。第 4 次交付後會停在 seq 3（該段沒有場景對應），屬預期。
- 66039「奪回娜夏孔雀石！」：沒有試驗檔（QuestCatalog.Load 會因缺 BNpcName 的討伐列失敗），等 Codex B5／A13 資料。

每一項都記下：是誰開啟交付場景、視窗是否出現、場景編號、回傳參數。
