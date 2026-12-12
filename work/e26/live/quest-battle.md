# E27 單人任務戰鬥副本（quest-battle）實機步驟（由擁有者操作）

狀態：本檔內容只經過工程檢查（.NET 與 Python 測試），**沒有任何一項在遊戲裡跑過**。代理人沒有啟動遊戲、前端或規則端。
標記：MEASURED-live＝實機記錄證實；INFERRED＝推論；OPEN＝未知，要靠這次實機回答。工程說明：docs/original-client-play.md 的「E27 quest-battle」。規格：work/e26/specs/wp-quest-battle.md 第 9 節（L-1～L-8）。

## 重要限制（先讀）

- 四場戰鬥的任務都**還沒安裝**：66086「大霸王樹下」（QB37）、65665「牢獄之影」（QB15）、66005「背叛的代價」（QB29）沒有試驗檔；65856「成功的兩面」（QB18）有 trial/65856.json，但第 3 段沒有場景，正常流程到不了第 4 段的提示。所以目前**實機到不了戰鬥提示**，L-1～L-8 要等任務安裝的階段完成後才能做。本檔先寫好步驟，屆時照做。
- QB29（66005）：場景表把提示放在第 3 段 NPC 1002648，步驟表是第 4 段，目前前端不會送出這個提示（OPEN，待查）。
- 沒有任何一名敵人是 bound（只有候選名），所以一定要加測試代號 `noenemies`（不放敵人，只測進出）或 `names=candidate`（放候選名，記錄每名會寫 `QB NAME UNBOUND (candidate)`）。不加代號時「是」會被拒絕（`quest-battle-enemies-unbound`），這是正確的。

## 0. 準備

1. **先重建規則端**（新增 QuestBattleInstanceHost.cs、FieldWorld.QuestBattleInstance.cs，改了 StationTrial.cs、QuestHost.cs、FieldWorld.QuestBattle.cs、Program.cs），指令同 work/e26/live/00-merged-checklist.md 第 0 節第 1 點。
2. 用存檔副本，啟動時 `-State <副本資料夾>` 照樣傳給 Play-Trial.cmd。
3. 同一個 PowerShell 視窗、啟動**之前**設定：

```
$env:OF_DUTY='1'
$env:OF_DUTY_WIRE='spawnid,acs-late'
$env:OF_DUTY_TERMINATE='after'
$env:OF_QUEST_BATTLE='instance'
$env:OF_QB_WIRE='noenemies'
$env:OF_QUEST_TEST_AID='1'
$env:OF_OWNER_TEST='1'
$env:OF_SCENE_PROBE='1'
.\Play-Trial.cmd -State <副本資料夾>
```

（任務安裝後再加對應的 `$env:OF_QUEST_TRIAL='<任務 id>'`。）

## 1. 步驟

| 編號 | 做什麼 | 預期（工程推論） | 記錄要找 |
|---|---|---|---|
| L-1 | 走到任務提示（QB37：第 1 段，候選演員 EObj 2001853 或 NPC 1003996）按「是」 | 規則端接受；任務段數**不變** | 規則端 `prompt Yes by eobj …` 或 `by npc …`（記下是哪一個）；若看到 `prompt-actor-unconfirmed` 請回報演員 id |
| L-2 | 等換區 | 進入 TerritoryType 270（實例化 InitZone） | 前端 `QB enter QB37 territory 270 cfc 335`；`InitZone`、`PlayerSpawn`、`ACS100` 依序 |
| L-3 | 載入完成 | 出現在起點（198.1, 14.2, 538.1）、等級同步到 8 | 前端 `FinishZoning in QB37`；角色等級顯示 |
| L-4 | 開場畫面 | 預設 `intro=scene1`：EnterTerritory scene 1。看不到或卡住時改 `OF_QB_WIRE='noenemies,intro=progress'` 或 `intro=none` 重試；也可加 `$env:OF_DUTY_ENTER_ARG='1'`（參數＝區域 id） | 前端 `EnterTerritory` 相關行、有無 `intro fallback` |
| L-5 | 控制檔下 `qb lose` | 失敗訊號（834 序列 0xFE），約 3 秒後回到原地（區域 141）；任務仍在第 1 段 | 規則端 `qb lose (TEST AID)`、前端 `state lost`、`TerminateDirector` |
| L-6 | 再按一次「是」，然後在遊戲內選「離開任務」 | 回到原地，任務不變 | 前端 `client CT 808 … leave`（若沒有這行，回報 CT 808 的 p1／p2 實際值） |
| L-7 | 再進一次，控制檔下 `qb win` | 回到原地，任務前進（QB37 完成戰鬥段） | 規則端兩筆 quest-result accepted；任務日誌更新 |
| L-8 | 換 `OF_QB_WIRE='names=candidate'` 重做進場 | 放出候選名敵人（布蘭伽等，照 TC 原文），自動戰鬥照常；打贏才算 | 規則端每名一行 `QB NAME UNBOUND (candidate)`；畫面上的敵人名稱 |

控制檔用法：

```
Add-Content 'D:\Download\remake\work\original-client-run\logs\play-control.txt' 'qb win'
```

可用：`qb win`、`qb lose`、`qb leave`、`qb timeout`、`qb state`（都是 TEST AID）。測時限可設 `$env:OF_QB_TIME_LIMIT_S='60'`（原本 30 分鐘）。

## 2. 回報

把 `work\original-client-run\logs\play-<stamp>-front.log` 與規則端記錄、每一步畫面上看到的情形（換區、開場、等級、離開按鈕、結果畫面）回報。重點 OPEN：提示由哪個演員送出、客戶端是否接受 0x8006 導演與 contentId 0xFFFF、開場與結果畫面、計時器是否顯示（目前不送計時 Notice）、離開的 CT 808 值。

## 3. 還原

關閉遊戲，開新的 PowerShell 視窗照平常啟動即可。`OF_QUEST_BATTLE` 未設（或為 prompt／aid-win）時行為與這一輪之前相同（工程檢查）。
