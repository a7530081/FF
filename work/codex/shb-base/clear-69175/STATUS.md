# 69175　透明狀態與間接結算呼叫

基準 145611e2。AttachClearVisit、VisitClearVisit 預設關閉。依 verified.json 在獨立副本重播，執行 `py -3 -B -X utf8 work/codex/shb-base/clear-69175/verify.py`，再執行同目錄的 rollup.py。

MEASURED　3,528 項檢查含 2,772 次預期拒絕，36 次領獎含 0 次 HQ，0 次檔案操作重試。

- 第 3 段摘要只列 1030375。以監聽列 11、13、15 和 IsEventItemUsable 第 12、28、44 項核到 1030235、1030236、1030237，物品 2002610，旗標 1–3，GetTodoArgs 查 AL 合計 3。場景 12–17 均查狀態 416。拒絕缺狀態、錯物品、只點 1030375 或重複對象。
- 場景 20 第 1512、1519 條 LOADK 先載入 QuestReward、QuestCompleted，下一條 SELF 分別經暫存器 10、12 呼叫。1517–1518 未成功跳至 1525，略過完成。另核 data/story/scenes/69175.json 解碼步驟 330、331。只比對 SELF 的字串欄會漏掉這兩個呼叫。
- 場景 3 有二選一、20 有三選一。交叉測試三人六種次序和六組選項。

INFERRED / OPEN　狀態以每筆主機回執為準，實際施加與解除、消耗、對話選項先後及實機待確認。
