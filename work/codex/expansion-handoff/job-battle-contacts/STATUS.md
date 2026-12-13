# 兩件戰鬥前的逐人對話

MEASURED　基準 0ff9905e。從根目錄執行 `py -3 -B -X utf8 work/codex/expansion-handoff/job-battle-contacts/verify.py`。先在獨立副本套用十一職堆疊及 job-interview-reports/contacts.patch，再試套 [增量修補](contacts.patch)。LF SHA-256 為 522cc4edc72a6432991bd7bc24b1576737cc98d641b3e5f59af7417af4ef6318。RequireBattleContacts 預設關閉，與原 RequireThreeJobContacts 分開。見 [direct、sourceHashes 與 result](verified.json)。

- 台服 Quest 第 1 段，67248 的 TodoParams 0–3 各要求 1 人，68106 的 TodoParams 0 要求 3 人。CountableNum 都是 255。原路徑皆在第一人後直接到第 2 段。
- INFERRED　限定兩個任務與第 1 段，確認目標集合相符後以既有 Credited 判斷全部完成。已由 Rule8 服務者沿用原路徑。
- MEASURED　四人的 24 個排列與三人的 6 個排列皆逐人重載。拒錯誤 NPC 和重談，到最後一人才進第 2 段。另從接取串至回報，十一職回歸共 1173 項。
- OPEN　戰鬥、前置與等級為測試輸入，未驗原版實機、Rule8 同時啟用、逐人任務標記或過場。未接主機。
