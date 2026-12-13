# 青魔道士 68728 → 68729

MEASURED　1dfd89c9，執行 `py -3 -B -X utf8 work/codex/expansion-handoff/job-blue-first/verify.py`。沿用 job-blue-reward 堆疊，後加 [selection.patch](selection.patch)，LF SHA-256 7c2b83b4ee3ed86d44979821a1a5537f453a86e675977b0e34db79ff3c8daf5d。兩個目標檔僅在獨立副本試套。與其他 RunService.Quests.cs 提案合併時須另驗套用順序。

- 68728 的獎勵 22746、22747 分別屬職業 36 的裝備欄 13、17。Quest.ActionReward 11385 對應 68729 的 ACTION0。目標 1026934、區域 135、Level 7780599。詳見 [verified.json](verified.json)。
- INFERRED　預設關閉。EnableBlueQuestProgress 與 EnforceReviewedJobAcceptance 均啟用時，依宿主 ReadBlueSelection 提供的當前選職、角色與擁有者核對。仍要求 68728 完成且領獎。命中另查裝備與動作結果。已用 36 接取的進度若關閉開關則拒絕轉入一般職業結算。
- 44 項工程檢查。68728 正常回報後接取 68729，不直接寫入前置。拒絕錯人、錯職、未裝備、取消、錯目標與重複領獎。回報前後原職業均為 50 級 500 經驗，BLU 從無紀錄變成 1 級 10 經驗。
- OPEN　70058 與起始等級為測試輸入。選職及施放為合成宿主證據，未新增一般職業套件、實際切裝、主機接線或實機。
