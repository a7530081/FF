# 副本結算與任務階段

result-rule.patch 新增 DutyQuestResults。呼叫端提供已結算的 DutySession、目前觀測區域、任務目錄和記憶體任務紀錄。它和每場 result-contracts 的原生 5010000、任務、區域及階段比對後，用主線 QuestRules 更新進度。結算前、離場、錯區、重複結算及同任務其他階段均拒絕。它不產生勝利事件，也不註冊副本。八人隊伍配置沿用原規則。

採用條件：Claude Code 核准勝利來源後，於伺服器有權判定的已通關事件呼叫 Apply，僅處理契約涵蓋的任務；不能再對同一任務呼叫舊有通用 clear。宿主整合和實機尚待完成。候選傷害或演出物件名稱不足以呼叫 Apply。

重跑：從 work/codex/arr-base/round2-duties 執行 py -3 -B -X utf8 verify.py --base 333027d --label 自訂未用過的英數名稱。使用獨立副本、離線 SDK、記憶體角色。先確認 17 份原生生成資料，逐份套用，測全部任務階段，再以 FieldTerritory 載入地形及候選擺點。results.txt 為未修正關卡類型的原始任務定義透過新規則得到的結果。合成尾王只將測試用 DutySession 送入 Cleared，不作為任一場的實際死亡證據。
