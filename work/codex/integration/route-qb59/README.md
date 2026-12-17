# 66347 的場景與戰鬥門檻

**預設關閉，離線已驗證。** 在 [QuestHost](../../../../src/Reimagined.OriginalFront/QuestHost.cs) 啟用後，與看守交談只會詢問是否進場。由 [場地](../../../../src/Reimagined.Server/FieldWorld.QuestContest.cs) 記錄同場的實際破岩順序，[任務服務](../../../../src/Reimagined.Runs/QuestContest.cs) 等角色回到 135 一般野外才從 1 推進到 255，接著到 137 回報。交談、客戶端宣稱獲勝、放棄、斷線及重送都無法替代戰果。未驗證台服實機。

需同時設定 `OF_QB59_CONTEST=1`、`OF_SCENES_NEW=1`、`OF_QB_PROMPT=1`、`OF_QUEST_BATTLE=instance`、`OF_DUTY=1`，並保留副本戰鬥可用。啟用前還要有 66346 完成紀錄、30 級、正確場景和[獨立戰鬥設定](../../../../data/original-client/quest-battles/instance-qb59.json)。這份設定不會補入前置任務。嚴格名稱核對或測試用提前推進、免敵人等設定會關閉本場。

## 可以核對的資料

- [任務定義](../../../../data/story/msq/quests/66347.json) 第 133 行、340–371 行及 `objectives` 指向戰鬥 59、場地 307 與第 1 段 NPC 1006265。主區 135 的位置列為 4259892。回報給 137 的 1006266。區域、NPC、場景、戰鬥各有自己的編號。
- [原始場景](../../../../data/story/scenes/66347.json) 的 `scenes[scene=2].steps[0]` 呼叫 `YesNoQuestBattle(QUESTBATTLE0)`。場景 90 含接取演出，場景 5 才含獎勵。[場景對應](../../../../data/original-client/quests/scenes/66347.json) 第 88–166 行把場景 2 對到看守與第 1 段。角色對應有文本支持，正式觸發順序仍待確認。第 166–229 行的事件物件 2002284 不負責推段。
- [戰鬥定義](../../../../data/original-client/quest-battles/59.json) 第 15–61 行記錄同步等級 34，戰鬥結果監聽列為空，未指定結果階段。單憑這份表格不能直接推進至 255。[重播資料](../../../../tests/fixtures/e28-replay/msq-2/66347.json) 第 88–127 行有列出戰鬥 59，但推段標在前面的交談上。
- [任務文本](../../../../data/story/msq/quests/66347.json) 第 675–719 行的 91–94、97、99 號資料描述大小不同的石頭、競速、對手不能被打及炸彈干擾。第 99 號帶有死亡標記，不能單獨證實第一次命中、達血量門檻或死亡何者判敗。[既有提案](../../../../data/original-client/encounters/e28-arr-qb/qb-59.json) 第 511–517 行的全滅條件會把對手及兩塊石頭全部當成必殺目標，無法作為這一戰的判勝。

## 擺位交叉核對

已核對 [任務戰鬥配置](../../../../data/original-client/quest-battles/59.json)、[較早提案](../../../../data/original-client/quest-battles/e27-3/qb-59.json)、[後續位置對照](../../../../data/original-client/quest-battles/blk-qb-enemies/enemy-bindings.json) 和 [場地配置](../../../../data/original-client/encounters/e28-arr-qb/qb-59.json)。四組的參數、擺位、座標、地區、基底、名稱編號一致。對照使用既有國際版觀察，台服名牌都未驗。

| 位置列 | 基底 | 名稱編號 | 部隊 | 位置對照行號 |
| --- | --- | --- | --- | --- |
| 4295469 | 1769 | 2073 | 4 | 44313 |
| 4295470 | 1770 | 2074 | 4 | 44370 |
| 4295472 | 1771 | 2075 | 5 | 44426 |
| 4295473 | 1772 | 1385 | 4 | 44482 |

名稱對照可以沿用。部隊值不足以決定哪塊算玩家勝利、炸彈如何作用、何時終止。舊工作線 [qb-3](../../../e27/lanes/qb-3/FINAL/qb-3.patch)、[enc-arr-qb](../../../e27/lanes/enc-arr-qb/enc-arr-qb.patch)、[replay-msq-2](../../../e27/lanes/replay-msq-2/FINAL/replay-msq-2.patch) 的成果分別對得上既有的資料提案、場景配置與重播定義。未找到可直接掛入前端和主機的 QB59 實例補丁。目前使用獨立競賽設定，不採用全滅波次。

## 跨來源核對

[英文攻略](https://www.thonky.com/final-fantasy-xiv/quests/the-lominsan-way)與[日文攻略](https://nowff14.blogspot.com/2023/03/FF14-RRMSQ-30-2.html)都以率先擊破大石為目標。後者允許先打掉炸彈，前者建議直接競速。兩者都不支持擊倒全部四個目標。[任務台詞](../../../../data/story/msq/quests/66347.json)及既有位置觀測支持 4295469 為對手、4295470 為玩家應破壞的大石、4295472 為對方的小石、4295473 為炸彈。炸彈與小石、大石的三維距離約為 1.68、7.53。身分對照有依據，仍非台服戰果紀錄。

[玩家紀錄](https://jp.finalfantasyxiv.com/lodestone/character/32654610/blog/4588017)描述曾有範圍攻擊波及對手仍獲勝的情形，故不能寫死首次碰到對手就失敗。炸彈何時出現、何時引爆、對手的失敗門檻仍待確認。上述攻略不作為客戶端或伺服器結算證明。

## 隔離驗證

以下命令在專案根目錄使用既有執行環境。只呼叫函式，沒有啟動網路服務、遊戲或讀取玩家資料。建置與合成角色限於 `work/e27/suite/route-qb59/`，每次建立新目錄。環境設定只傳給子程序。

```powershell
$python = 'work/original-client-study/venv/Scripts/python.exe'
$folder = 'work/codex/integration/route-qb59'
& $python -I -B -X utf8 "$folder/verify.py"
& $python -I -B -X utf8 "$folder/run.py" --mode guarded
```

- [資料與前端核對](verify.py) 核對四組擺位並拒絕八種錯誤輸入。未啟用時兩職合計八次皆不提供任務。移除能力需求或缺少場景也不能繞過。正確啟用後兩職均可接取，29 級或未完成 66346 仍遭拒絕。
- [主機與任務規則](Probe.cs) 在延後與即時寫入模式下通過 308 項檢查。這部分使用合成的戰鬥觀測值，驗證角色、擺位、場次、取消、失敗重試、中斷重啟、過早回報與重複請求。六次並行請求只有一次推進，重開後只能領取一次獎勵。
- [任務總檢查](../../../../tests/Reimagined.Quests.Checks/Program.cs) 的逐項走訪現用同一支重播驗證 66347，合成咒術師先擊破大石、回區、回報，並在重開服務後確認任務已完成才計數。走訪 180 項可回報任務，卡住 0 項，整組 61 項檢查通過。其他任務仍沿用既有規則測試範圍。
- [八職戰鬥](ContestReplay.cs) 使用 30 級合成角色、相符武器與預置的 66346，分別在獨立戰鬥區域 307 擊破大石，回到 135 後才推進。四種近戰各用 21 次移動指令，其他四職原地施法或攻擊。戰鬥使用正式規則，接任與回報直接呼叫任務服務，未測畫面和操作封包。
- [長程路線](../../takeover3/arr-city-rules/Program.cs.inc) 的 `CheckWindmill` 已移除看守對話直接推進。利姆薩樣本 0（斧術師）與 7（秘術師）都接續原有角色與裝備通過這場競賽，包含離場、回區、回報與重讀，接著都到達 66058。較早的離線總表不能回溯視為比賽已驗證。
- [六職共 36 組順序](../../../../tests/Reimagined.ArrCities.Checks/Reimagined.ArrCities.Checks.csproj) 都跑完本身覆蓋的範圍。其中 18 組走到這場競賽。劍術師、格鬥士及咒術師各 6 組，使用既有測試配裝，分別為 732、672、984 個伺服器時間步。槍術師、弓箭手及幻術師的 18 組仍是較短的城市測試，另有上面的單場八職驗證。
- 在同一次合併任務表中載入 [66345](../../../../data/original-client/quests/trial/66345.json)、[66346](../../../../data/original-client/quests/trial/66346.json) 及 [66348](../../../../data/original-client/quests/trial/66348.json)。主機與任務規則這組測試預置 66346 後，實際核對任務表前後相連。提前接取 66348 會遭拒絕，回報 66347 並存回、重啟後可向同一位 1006266 接 66348。另見[主機實際重播](host/README.md)，該測試單獨驗證敗北、重新進場和勝利回區。

## 尚待實機核對

[英文攻略](https://www.thonky.com/final-fantasy-xiv/quests/the-lominsan-way)記錄麻痺、直線攻擊 Rive 以及最後 15 秒才顯示的倒數警告。[日文攻略](https://nowff14.blogspot.com/2023/03/FF14-RRMSQ-30-2.html)可交叉核對干擾與拆彈。[本機台詞](../../../../data/story/msq/quests/66347.json)第 95–98 號只描述干擾與炸彈。[本機技能表](../../../../data/original-client/monster-skills.json)未收錄名稱列 2073、2074、2075、1385，[舊提案](../../../../data/original-client/encounters/e28-arr-qb/qb-59.json)的 `actionParams` 也是空陣列。麻痺和直線技的動作編號、範圍、出招順序均待驗證，單場通過不代表干擾招式齊全。

先在同一場確認 135 的接任與看守詢問，再看進場後的實際名牌。記錄炸彈出現與倒數、雙方擊石速度、攻擊對手後的提示、離場與回到 135 的順序，再核對 137 回報是否只領一次。對手受傷未倒地、同時擊破和時序不明均停止本場並保留重試，暫不發獎。[判定細節](adjudication/README.md)和[世界重播](adjudication/world/README.md)分別列出判定限制與估算值。
