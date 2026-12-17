# 66347 的場景與戰鬥門檻

**仍為 OPEN。** 說話會出現戰鬥詢問。舊規則單獨重播可從第 1 段直接進入 255，缺任何實際戰果。後面的路線只算預置條件下的測試。主線可選設定先停在 66346。

## 可以核對的資料

- [任務定義](../../../../data/story/msq/quests/66347.json) 第 133 行、340–371 行及 `objectives` 指向戰鬥 59、場地 307 與第 1 段 NPC 1006265。主區 135 的位置列為 4259892。回報給 137 的 1006266。區域、NPC、場景、戰鬥各有自己的編號。
- [原始場景](../../../../data/story/scenes/66347.json) 的 `scenes[scene=2].steps[0]` 呼叫 `YesNoQuestBattle(QUESTBATTLE0)`。場景 90 含接取演出，場景 5 才含獎勵。[場景對應](../../../../data/original-client/quests/scenes/66347.json) 第 88–166 行把場景 2 對到看守與第 1 段。角色對應有文本支持，正式觸發順序仍待確認。第 166–229 行的事件物件 2002284 不負責推段。
- [戰鬥定義](../../../../data/original-client/quest-battles/59.json) 第 15–61 行記錄同步等級 34，戰鬥結果監聽列為空，未指定結果階段。沒有證據可直接填入 255。[重播資料](../../../../tests/fixtures/e28-replay/msq-2/66347.json) 第 88–127 行有列出戰鬥 59，但推段標在前面的交談上。
- [任務文本](../../../../data/story/msq/quests/66347.json) 第 675–719 行的 91–94、97、99 號資料描述大小不同的石頭、競速、對手不能被打及炸彈干擾。第 99 號帶有死亡標記，不能單獨證實第一次命中、達血量門檻或死亡何者判敗。[既有提案](../../../../data/original-client/encounters/e28-arr-qb/qb-59.json) 第 511–517 行的全滅條件會把對手及兩塊石頭全部當成必殺目標，無法作為這一戰的判勝。

## 擺位交叉核對

已核對 [任務戰鬥配置](../../../../data/original-client/quest-battles/59.json)、[較早提案](../../../../data/original-client/quest-battles/e27-3/qb-59.json)、[後續位置對照](../../../../data/original-client/quest-battles/blk-qb-enemies/enemy-bindings.json) 和 [場地配置](../../../../data/original-client/encounters/e28-arr-qb/qb-59.json)。四組的參數、擺位、座標、地區、基底、名稱編號一致。對照使用既有國際版觀察，台服名牌都未驗。

| 位置列 | 基底 | 名稱編號 | 部隊 | 位置對照行號 |
| --- | --- | --- | --- | --- |
| 4295469 | 1769 | 2073 | 4 | 44313 |
| 4295470 | 1770 | 2074 | 4 | 44370 |
| 4295472 | 1771 | 2075 | 5 | 44426 |
| 4295473 | 1772 | 1385 | 4 | 44482 |

名稱對照可以沿用。部隊值不足以決定哪塊算玩家勝利、炸彈如何作用、何時終止。舊工作線 [qb-3](../../../e27/lanes/qb-3/FINAL/qb-3.patch)、[enc-arr-qb](../../../e27/lanes/enc-arr-qb/enc-arr-qb.patch)、[replay-msq-2](../../../e27/lanes/replay-msq-2/FINAL/replay-msq-2.patch) 的成果分別對得上既有的資料提案、場景配置與重播定義。未找到可直接掛入前端和主機的 QB59 實例補丁。沒有註冊新的實例或採用全滅波次。

## 跨來源核對

[英文攻略](https://www.thonky.com/final-fantasy-xiv/quests/the-lominsan-way)與[日文攻略](https://nowff14.blogspot.com/2023/03/FF14-RRMSQ-30-2.html)都以率先擊破大石為目標。後者允許先打掉炸彈，前者建議直接競速。兩者都不支持擊倒全部四個目標。[任務台詞](../../../../data/story/msq/quests/66347.json)及既有位置觀測支持 4295469 為對手、4295470 為玩家應破壞的大石、4295472 為對方的小石、4295473 為炸彈。炸彈與小石、大石的三維距離約為 1.68、7.53。身分對照有依據，仍非台服戰果紀錄。

[玩家紀錄](https://jp.finalfantasyxiv.com/lodestone/character/32654610/blog/4588017)描述曾有範圍攻擊波及對手仍獲勝的情形，故不能寫死首次碰到對手就失敗。炸彈何時出現、何時引爆、對手的失敗門檻及本地戰果來源仍待確認。上述攻略不作為客戶端或伺服器結算證明。

## 隔離驗證

以下命令在專案根目錄使用既有執行環境。只呼叫函式，沒有啟動網路服務、遊戲或讀取玩家資料。建置與合成角色限於 `work/e27/suite/route-qb59/`，每次建立新目錄。環境設定只傳給子程序。

```powershell
$python = 'work/original-client-study/venv/Scripts/python.exe'
$folder = 'work/codex/integration/route-qb59'
& $python -I -B -X utf8 "$folder/verify.py"
& $python -I -B -X utf8 "$folder/run.py" --mode guarded
```

- [資料與前端核對](verify.py) 驗證四組位置，八個錯誤輸入都遭拒絕。30 級、前置 66346 完成後，兩個職業各以四組設定查詢，八次皆無法接取。缺口只有 `quest-battle`。隔離移除此能力需求後可接取，原始等級及前置限制仍生效。未改動正式清單。
- 修正前另做基線驗證，11 項檢查重現過早推段。合成角色只預置等級與 66346，確認 `Battles.Served`、`Reachable` 皆拒絕，仍能透過 `QuestHost` 接取與交談並抵達 255。未執行交件或發獎。[舊主線重播](../../takeover3/arr-city-rules/Program.cs.inc) 的 `"keeper talk"` 直接呼叫 `RunService.QuestTalk`，這條路徑沒有戰果。
- [主機回歸](Probe.cs) 已由 [隔離建置](run.py) 直接測試更新後的 [QuestHost](../../../../src/Reimagined.OriginalFront/QuestHost.cs)。`case "quest-op"` 的操作分派開頭會拒絕未有戰果依據的 66347，沿用既有放棄開關。41 項檢查通過，包含接取、進行中、過早抵達 255 與放棄開關兩種狀態，沒有戰鬥或獎勵。這只保護主機操作入口，未更動底層直接呼叫的舊重播。

## 後續可接入之處

可沿用 [前端能力檢查](../../../original-client-run/event_flow.py)、[任務戰鬥表](../../../original-client-run/station_flow.py) 與 [主機戰鬥入口](../../../../src/Reimagined.OriginalFront/QuestBattleInstanceHost.cs) 的場次管理。先核對競速雙方、對手受擊或死亡、炸彈及同刻事件的判定，再加入獨立結果處理。保留第 1 段直到同一場的主機戰果成立。取消、失敗及重送不得推段。通關後依實際回區與進度更新資料核對 255 與交件。現況尚無可讓玩家實測的戰鬥，毋須另開一場。
