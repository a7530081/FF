# 地圖回呼的階段分支

**MEASURED-static** 重新核對[舊清單](../territory-callbacks/STATUS.md)的 159 個待查位置，涵蓋 135 個任務。154 個有直接階段比較與單一監聽列，可以在已知前置常數的情況下查詢。其餘 5 個只保留證據。原先的 78 個結果保持原狀。這裡沒有把任何待查位置標成已實機通過。

## 判斷依據

- 讀本機 Quest 資料、[原始檔索引](../objective-args/sources.json)的雜湊、註冊為 IsAcceptEvent 的五參數函式。逐一走階段和物件不相等時的跳躍路徑。EventSystemDefine 427、428、476 對應玩家來源、地圖來源與玩家種類。每筆函式位置、比較、階段、跳轉和監聽列見 [verified.json](verified.json)。
- 154 個位置中，93 個還要同一角色所在區域正確且指定的 GetQuestBitFlag8 為假，61 個到達分支就回傳真。只有 90 列 ConditionBool 為真。即使回答為真也不能證明宿主會呼叫回呼或寫進度。
- 本機 QuestSystemDefine 全部 74 列中 0 號是 SEQ_OFFER，未列 SEQ_0。EventSystemDefine 與本機 QuestDefineClient 子列也未解出此鍵。154 個直接階段比較及另 2 個例外位置均先經過 SEQ_0。缺值、與當期相同、非整數或超過範圍均不採用。測試值 0 與 254 只造出不相等的輸入。
- R10 的 modules/quest_execution/data/quest_progress_execution.jsonl.gz 對上全部 159 個位置的來源雜湊與 160 個監聽槽位、出現和消失階段。132 個位置沒有對應階段的路線步驟。所有相關記錄的官方進度驗證欄均為假。
- **OPEN** 66055、66057、66196、66572 的回呼在先前階段都不符合之後才比較地圖來源，階段只在監聽列有候選。66055 的失敗路徑經 106 再比較結束階段。66726 第 8 段的 39、42 槽位有 16 個相同欄位，無法指定唯一來源。這五處均不輸出規則。

## 套用與驗證

從專案執行 `py -3 -B -X utf8 work/codex/expansion-handoff/territory-branches/verify.py`。基準 3bf9694。在此目錄的新副本依序檢查與套用 [前版](../territory-callbacks/territories.patch) 及 [增補](branches.patch)。只新增 tools/quest-territory-observation 下的 query.py 與 branches.json，無主線接線。8,791 項合成檢查包含新舊互斥、錯誤來源、錯誤階段、旗標型別、常數衝突、缺值與停用。

**交接更正** [68089 離線重播](../../sb-base/68089-replay/STATUS.md) 驗的是宿主已確認的輸入。第 2 和 4 階段的 95、149 位置分別匹配 10、14 號監聽列。實際派送前還須證明 SEQ_0 不會攔截，並確認第 4 階段 ConditionBool 為假時是否派送。宿主明示啟用才可把已證實的常數、槽位、同一角色的區域及旗標交給 player_accept。回傳 None 時維持 OPEN，禁止推進。接下來以兩場結果串接測試驗證缺值及衝突不會改變任務。
