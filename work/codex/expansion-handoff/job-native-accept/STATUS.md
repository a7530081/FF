# 三職接取與回報，含未裁減目錄對照

MEASURED　基準 9ad8aae7。從根目錄執行 `py -3 -B work/codex/expansion-handoff/job-native-accept/verify.py`。沿用 job-accept-gate 的試套順序，再加 [snapshot.patch](snapshot.patch)。只在 EnforceReviewedJobAcceptance 開啟時用已解鎖且目錄支援的職業取得快照編號。未改正式目錄。

逐一解析基準提交 work/e27/lanes/kit-* 中指定 JSON，沒有套用或執行參考線的程式。129 筆能力的名稱及等級有 128 筆吻合生成資料，37006 另以本機 Action、ClassJobCategory 核對。未裁減的三份目錄都被 SkillCatalog.Load 拒絕，首個錯誤與全部未支援鍵見 [verified.json](verified.json)。

|職業與任務|完整目錄首個缺少的處理鍵|測試副本排除鍵數|回報排列|
|---|---|---:|---:|
|MCH 31／67242|consumesStatusStack|12|6|
|DRK 32／67599|gaugeCostWaivedByStatus|3|24|
|RDM 35／68120|rdmEnchanted|6|36|

測試副本另排除 MCH 的 wildfirePotencyPerHit 等級綁定。沒有放寬原載入器檢查。合成角色先以 GLA 確認不能接取，再依提案的解鎖旗標呼叫 UnlockJob 與 SelectJob，測低一級拒絕、正確職業接取、重開時快照 JobId 與 AcceptJob、收集、交付及回報。共 1,692 項斷言，66 次回報。

INFERRED　這份測試用的職業資料只供離線驗證任務識別，不可安裝作戰鬥目錄。職業旗標、前置完成、等級與事件結果為合成輸入。

OPEN　正式三職完整載入、戰鬥效果、自然解鎖與原版實機仍未通過。所有補丁維持預設關閉。
