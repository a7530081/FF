# 試驗目錄與正式任務表

主樹 4c90d739 原本將合成的 playable.json 放在試驗目錄，再以該路徑尋找相鄰的 quest-battles/instance-bindings.json。試驗目錄只帶經驗表。交付與變數表另有向上搜尋，仍可能誤用舊檔。這使原本有 66086 的安裝在載入 66207 後遺失戰鬥資料。

修正讓同一份來源貫穿單件預檢、合併驗證及主機載入。只有成功合併才使用 LoadTrial。四份旁表均按原始任務目錄定位。原本沒有開試驗的路徑維持原行為。未調整實機開關或 playable.json。

離線重跑使用 tools/suite/run.py fast --parallel-offline --only QuestTrial,QuestVars,TradeMulti,StationTrial,arr-status,selftest。QuestTrial 先以舊呼叫確認戰鬥表不見，再把暫存交付、變數、經驗及戰鬥表換為空物件。新呼叫必須讀到原有戰鬥閘、66207 交付及變數，並保留經驗表。不能據此推論已從 66207 自然進入 66086。實機核對見[同場驗收表](../arr-cities/session.md)。

從上述基準重放依序套用 origin.patch、check.patch。測試選取與註冊以主樹為準。
