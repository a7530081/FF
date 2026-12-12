# 68098 交付後的任務戰鬥

MEASURED　基準 a96a12c7。接在 job-return-targets/targets.patch 後試套 [trade.patch](trade.patch)，沿用 job-battle-steps 的 protect，新增入口預設關閉。從根目錄依序執行 `py -3 -B work/codex/expansion-handoff/job-trade-battle/verify.py` 及同目錄的 rollup.py。

- 第 5 段槽 16 對應 1021866，區域 137，位置 6877305。getNpcTradeItemInfo 指令 23–31 對應 ACTOR12 與 ITEM0 2002195 一件。GetEventItems 在第 5 段讀 UI8BH，第 6 段未再列該物品。
- 場景 22 指令 37 為 NpcTrade，場景 23 指令 9 為 YesNoQuestBattle。InstanceContent 5009 勝利後第 6 段槽 22 使用 5020000。返區 137 為待辦標記 6877347 推定，回呼未直接比較區域。[核對表](verified.json)

INFERRED　要求宿主證實交付一件後為零，以相同嘗試識別銜接勝利及返區。只記交付憑據，不處理背包。交付本身不推進，重送同操作不重扣。戰鬥取消與失敗不算勝利，重試沿用同次交付。改用另一嘗試識別時拒絕，不自行退還或再扣。

MEASURED　合成戰鬥返區共 24 條，1100 項檢查，686 次負例計數。包含先勝利未交付、錯場景、取消、重開、錯次與重複交付。原 240 個缺規則階段剩 7。與前一批的 23 條舊戰鬥重疊，不累加。

OPEN　未驗正式宿主、實際交付時機、跨次失敗後重試、原版戰鬥及領獎。此處檢查勝利是否能推進，未接管戰鬥入場。
