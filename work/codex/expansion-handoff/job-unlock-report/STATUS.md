# 三職回報、解鎖與下一個任務

MEASURED　基準 87cd664c。根目錄執行 `py -3 -B work/codex/expansion-handoff/job-unlock-report/verify.py`。依 job-native-accept 的試套順序與測試目錄，最後加 [grant.patch](grant.patch)。GrantReviewedJobsOnReport 初始關閉，須同時開啟 EnforceReviewedJobAcceptance。未更動主程式。

|職業|前導|解鎖回報|起始等級|換職後回報|
|---|---|---|---:|---|
|MCH 31|67645|67232|30|67233|
|DRK 32|67646|67589|30|67590|
|RDM 35|無|68112|50|68113|

本機 Quest.ClassJobUnlock 在三筆均為 0。以 ClassJob.UnlockQuest、StartingLevel 及下一任務的 ClassJobRequired、等級核對，再比對目錄的 requiredUnlocks。見 [逐段資料與結果](verified.json)。

三條各跑開關兩種狀態，共 195 項斷言。以 50 級合成 GLA 起步，前兩條預置 65964 完成。未直接注入三職解鎖旗標。錯誤對象與回報前均不能取得職業。關閉時完成任務後仍鎖定。開啟時回報和授予同筆保存，不強制切換。重開後選職，核對職業與等級，再完成後續任務。立即重送回傳原結果，後續任務完成並提高九級再重送得到 not-active，重開仍保留提高後的等級。

INFERRED　以任務回報作為授予時機，旗標依測試目錄。第一次建立進度時設定起始等級，已有進度不覆寫。目錄不符時拒絕本次回報。

OPEN　沿用先前排除 21 個未支援鍵與一個綁定的測試目錄。三職完整技能、戰鬥效果、正式授予時機、自然前置與原版實機未驗證。
