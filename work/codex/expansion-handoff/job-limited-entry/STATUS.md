# 青魔道士 68728 與 68729

MEASURED　基準 d38cfb58。執行 `py -3 -B work/codex/expansion-handoff/job-limited-entry/verify.py`。在 job-accept-gate 的前置順序後試套 [limited.patch](limited.patch)。34 項離線檢查，詳見 [verified.json](verified.json)。

- ClassJob 36 的 UnlockQuest 68728、StartingLevel 1。預置 70058 已完成及 50 級 GLA，從 1026928 接取，四次對話各自重開，在 1026932 回報。核對 22746、22747、24587 三件獎勵，重送不重複領獎。GLA 被拒絕接取 68729。
- 核對全部 124 個 AozAction 列與本機參考表。水槍是魔法書編號 1，AozAction 實體列 3，Action 11385，UnlockLink 104。列 1 實為 11383。修正 work/lane-blu/blu-spec.md 對列號的說法。
- 68729 第 1 段指向 1026934，區 135，Level 7780599。另以複製的完成清單在記憶體測試 QuestRules 的 36 號職業資格及獨立施法條件。錯職、未學會、未裝備、錯誤位置或無效果均拒絕。判斷函式預設關閉，未掛接，通過也不改進度。

OPEN　src/Reimagined.Runs/JobData.cs 第 114 行明確排除限定職業。未修改載入器，沒有把 104 當成任務編號，也未把 68728 完成推定為已習得。仍需限定職業的可用資料、學習來源、裝備狀態、有效施法與宿主整合。68729 實際換職、接取及回報均未驗證。
