# 67279 紅葉傳情

**交付仍為 OPEN。** 來源可確認托爾斯費爾要求玩家轉交玫瑰香情書，拉妮艾特的交易視窗要求一封。尚缺角色領取及扣除同一封任務物品的紀錄。不能把與收件者交談、動畫、物品視窗的數字或場景 2 返回成功當成核銷。

| 本地依據 | 核對結果 |
|---|---|
| `data/story/quests/quests/67279.json` 及原生 Quest 67279 | 前置 67134，發起人 ACTOR0＝1012217，ITEM0＝2001806，收件人 ACTOR1＝1011952。階段 255 的 ToDo[0] 數量 1。 |
| `data/story/scenes/67279.json` 對應原生腳本 `raw/luac/ffxiv/0b0000/7325cad9_0_00000077fd00.luac` | 場景 1 交談、交物動畫、QuestAccepted。命名函式中沒有 SetQuestUI8BH。GetEventItems 在 SEQ_FINISH 取 GetQuestUI8BH 作顯示數量，無法證明受理任務就給一封。場景 2 的 getNpcTradeItemInfo 核對 ACTOR1、SEQ_FINISH 與適用分支，第一槽要求 ITEM0×1。場景 3 有 QuestReward、QuestCompleted 及取消交易分支。原始檔 SHA-256 見 verified.json。 |
| R10 `modules/quest_execution/data/quest_progress_execution.jsonl.gz`、`quest_runtime_catalog.jsonl.gz` | 以 quest_id 精確比對 67279，兩份各自標示官方伺服器推進／轉換未驗證。 |
| `src/Reimagined.Runs/ClientQuests.cs` 第 503、542 行 | HandOver 僅收 NPC，正式方法明載不扣 EventItem。CompleteBlock 查 report 階段及 NPC，沒有角色本次任務的物品交付票據。 |

## 未註冊資料提案與重播

從儲存庫執行 `py -3 -B -X utf8 work/codex/hw-base/maple-letter/verify.py`。腳本以本機原生表重建原有蒼天補冊的一筆，`project(row)` 回傳其獨立副本，把 255 階段由 report 改成 unresolved 並加上兩項缺證原因，保留目標 NPC、需求、報酬、前置及原先關閉狀態。只在取用這個額外投影時生效。

隔離載入前後兩份資料，以正式載入器與規則查驗 18 種組合（啟用中／未接 × 0、1、255 階段 × 發起人、收件人、其他 NPC）。原有報告檢查在啟用中、255、收件人這一組放行。套入防護後，交談、交物與報告許可均無法推進。進度僅為負例在記憶體建立，沒有呼叫完成操作、注入通關或發放獎勵。

若要結束 OPEN，實機需在同一角色、同一次受理任務中，比對場景 1 前後的 BH／物品數與實際新增紀錄，場景 2 取消、成功交易各自的數量與扣除紀錄，以及場景 3 取消後能否再交易。核銷與重送唯一性須由宿主證明，再開放報告。
若只需可載入的候選副本，使用同一重播指令加上 `--export`。它只從本機來源重建 67279，在本資料夾新建 `67279.candidate.json`；同名已存在時會拒絕覆蓋。這個檔也可直接交給 QuestCatalog.Load。
