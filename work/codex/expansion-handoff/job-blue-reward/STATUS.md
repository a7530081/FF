# 青魔法第一個任務獎勵

MEASURED　基準 7d2598a5。從根目錄執行 `py -3 -B -X utf8 work/codex/expansion-handoff/job-blue-reward/verify.py`。獨立副本重播 42 項。順序沿用 job-limited-entry 的堆疊，最後加 [reward.patch](reward.patch)。[驗證檔](verified.json) 含 LF SHA-256 和 34 筆交叉索引。未改主樹。

- 台服 Quest 153 列中 34 列 ActionReward 非零且動作互異。33 列 Action.UnlockLink 指回任務，68728 例外，獎勵 11385 水槍，UnlockLink 104。AozAction 3 指向 11385。68729 無動作獎勵。68123 的動作 7526 在 Action.ClassJob 為 0，不直接推論職業。
- INFERRED　以 Completed 和 RewardedQuestIds 共同判讀已領取的水槍，預設關閉。避免增加第二份可能失同步的存檔欄位。單有完成、單有付款、未達回報、停用時無結果。合成前置 70058 與 50 級後，依序談話、領獎、重載，重送不重發。測試讀取器只放在副本。
- OPEN　68729 的一般職業接取仍遭拒。僅用合成選職、已裝備、命中與目標條件驗證資格，未接主機、未使角色換職或施放，沒有原版實機證據。
