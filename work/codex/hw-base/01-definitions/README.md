# 蒼天首發 94 站任務定義提案

94 個任務可由正式 QuestCatalog.Load 讀取，共 403 階段。每個任務均有接取和回報，112 階段可定位為 NPC 對話、15 階段具 EObj 目標、88 階段保留 unresolved。兩個首發會合原封保留全部前置。每列的能力陣列描述任務可能需要的能力，啟用狀態為 false。

01-definitions.patch 只新增 data/original-client/quests/proposals/hw-300-definitions.json，不修改前端、規則端、正式 playable 或 ARR 定義。正式 loader 本身不讀 enabled，真正的隔離在於提案放在獨立路徑，從未列入實際載入與可接取清單。載入檢查與原版遊戲推進屬不同層次。

可用既有 Python 執行 generate.py 重算，再用 verify.py --base <主線提交> 在本機獨立副本套用修補、逐一對比、檢查每個任務及其前置與階段、重跑 ARR 所有 56 個既有檢查（含開場規則）。兩項測試均通過，基準與筆數見 verification.json。新增檔可直接用 git apply --check 和 git apply，不涉及既有 CRLF 檔案。區域服務、遊戲或正式清單都不需要啟動。

欄位依據為本機 94 份 data/story/quests/quests 原生資料投影，以及 hw-base/routes/main.json、abilities/quests.json 首發範圍。未量到的場景分派、擊殺計數、任務戰鬥或副本結果與階段關聯不填；僅宣告了副本／戰鬥時保留關聯 ID，未把它當作完成事件。沒有 seq 的任務目標保留原生 ToDo index 供查核。
