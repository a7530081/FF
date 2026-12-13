# 第 2 組套用前核對

基準 acc332d6，未套第 29–60 步。從專案根目錄執行 `python -B work/codex/takeover3/check_group2.py`。只檢查未套用的整組，套用後應以各步測試驗證。另用 `python -B tools/suite/check_catalog.py --base 640fc961` 比對正式清單與五份生成表。兩輪結果可用 `python -B tools/suite/compare_runs.py <舊 result.json> <新 result.json>` 比對。此工具按失敗摘要分類，無法判定摘要不同是否代表不同根因。只要仍有失敗或覆蓋縮減就傳回非零。

32 份修補的 SHA-256 和 git apply --check 均過。398 個新檔，315 JSON、80 Python、2 C#、1 專案檔。已解析 JSON 和 Python 語法，沒有執行提案。12 個路徑會被忽略，分別為第 29 步 stage1.json 及 THM、FSH、MIN、MNK、PLD 目錄內 11 個 Python 檔。正式整合時逐一核對路徑及用途。

## 6 個重複編號

獨立檔案中同時含 questId、steps 的任務去重後有 145 筆。這不包含整包內嵌的任務。清單中的兩條線可保留各自的查核資料。登記和進度統計各算一次，以下均不開放。

| 任務 | 核對與處置 |
| --- | --- |
| 65853、65854 | MRD 與 WAR 的差異限於各自的 e27 註記，獎勵一致。 |
| 65855 | WAR 補技能 40「戰慄」，與 data/original-client/progression/MRD.json 第 1394–1397 行、quests/class-MRD-WAR.json 第 12330 行一致。獎勵可採此依據。第 3–5 段生成點衝突仍 OPEN。 |
| 65975 | quests/class-LNC-DRG.json 第 12430–12455 行歸槍術士，DRG 的 66603 仍需引用此前置。QB9 的 seq 1 與 afterSeq 2 推定衝突，QB10 只有 QUESTBATTLE1，見 quests/scenes/65975.json 第 306–310 行。兩個入口 OPEN。 |
| 65977、66615 | CNJ 留原 seq，WHM 的戰鬥段為額外 seq=null，不直接寫入序列。quests/scenes/65977.json 第 830–889 行僅場景 26 啟動 QB17。66615.json 第 158–176、204 行涉及 QB75 和物件 2002391。觸發位置與必要條件 OPEN。 |

上表省略的路徑前綴為 data/original-client/。生成器 tools/story/build_quest_vars.py 第 124–149 行按目錄順序取第一筆定義。每批重建前先比對正式與試玩任務的序列，勿用檔案排序決定獎勵或戰鬥觸發位置。
