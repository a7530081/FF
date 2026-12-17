# 職業覆蓋診斷

[精簡結果](RESULTS.md) · [31 職矩陣](jobs.csv) · [任務鎖對照](gates.csv) · [比對基準](checks.json)

## 重跑

在專案根目錄的 PowerShell 執行下列命令。

```powershell
& .\work\codex\integration\job-coverage\Run-Checks.ps1
```

這會用專案內的 .NET 8、離線套件來源和 Python，獨立建置診斷程式。正常模式只將中間結果寫入本目錄下的 `.artifacts`，每次使用不同的合成角色目錄，不讀取任何玩家資料。程式直接呼叫 Runs、Combat 函式庫，不啟動前端、遊戲或監聽。建立的合成角色檔及建置資料由本目錄的忽略規則排除。測試所用環境變數只影響子程序，PowerShell 腳本離開時恢復原有建置設定。

預設重算並比對四份結果，任一檔不一致就失敗。`-ProbeOnly` 只執行 .NET 取樣，供診斷使用。只有確認差異有意為之後才用 `-Refresh` 更新本目錄的四份基準。若要複查最近一次成功取樣，以下命令會重讀原始表與既有測試輸出，無法替代修改 C# 之後的完整重跑。

```powershell
& .\work\original-client-study\venv\Scripts\python.exe -B -X utf8 .\work\codex\integration\job-coverage\audit.py --check
```

## 如何看數字

- `default` 清除診斷程序內的 `OF_*` 開關，使用正式預設目錄。`role` 另開 `OF_ROLE_ACTIONS=1`。職能組載入時 ACN 與 SMN 的 7562 已由其他能力提供，載入器略過重複項。
- `four` 設定 `OF_E28_KIT_WAR=1`、`OF_E28_KITS=MNK`、`OF_E28_BLM_KIT=1`、`OF_E28_WHM_KIT=1`。`combined` 同時開四份職業包及職能。獨立選配目錄、資料提案和測試任務合併均不納入正式分母。
- 合成角色以基礎職取得足夠經驗至等級 100，轉職時只補該職業要求的旗標。ROG 可在規則層建立合成角色，正式起始城仍為空。合成升級與轉職不能證明前端自然取得資格。
- `strict` 除必要轉職旗標以外不補任務，並關閉臨時放行。`provisional` 採預設不可達任務臨時放行。`fully_qualified` 關閉臨時放行並補足相關任務旗標。後者在等級 30、50、60、70、80、90、100 各測一次，最高級使用原等級，其他使用同步。
- `eligibility` 是套用等級、職業與直接任務條件後，帶來源且可獲得的能力數。`fully_qualified` 為替換鏈處理後的實授數。`max_required` 是實授能力的最高學習等級，無法推論每個等級都完整。`advanced_picked` 只記錄最終等級策略在單一靜止目標前選過的高階能力。每場有傷害仍無法證明全部技能、特性、治療及職業量譜正確。
- 任務可達性採正式 `playable.json` 的能力、前置與別名遞迴判定。職業、角色個別條件、場景能否播放及任務能否交付仍需另外驗證。舊表、候選檔與正式清單互有重疊，不能相加。
- `gates.csv` 的 `action_count` 依非限定動作編號去重，`trait_count` 依特性編號去重。兩欄均為零的列只作轉職對照。`family` 代表 2.0 職系檔，`candidate_directories` 列出 `data/original-client/quests` 下有同名數字檔且內文任務 ID 相符的資料夾。只計對得上的任務 ID，不把摘要、註冊表或未啟用檔案算入正式載入。3.0 以後的候選包含職能等不同類型。
- 職業之證、動作與特性鎖合併後共 160 個任務 ID。只有 BLU 的轉職 68728 在上述職系檔及數字檔皆未找到，舊表有列。此項未計入非限定職的動作鎖。
- 會拒絕重複資料、跨表編號衝突、主來源任務鎖或等級不符、誤授未解技能、策略使用未持有技能、空戰鬥、缺少同步樣本、已知候選索引遺失等情形。九項故障注入完全使用記憶體合成資料。`checks.json` 記錄各組合的取樣指紋與已知來源例外，防止只有總數相同而成員已改變的狀況通過。

## 可核對的程式與資料

| 主題 | 專案相對路徑與依據 |
|---|---|
| 正式目錄 | `data/jobs/catalog-manifest.json`、`src/Reimagined.Runs/JobData.cs:17–31`、`src/Reimagined.OriginalFront/Program.cs:161–164,206–213,320–325` |
| 原始動作及特性 | `data/jobs/generated/*/{actions,traits}.json`。動作以首筆來源對應 `UnlockLink`，限定職由 `src/Reimagined.Runs/JobData.cs:90–115` 排除。極限技原表等級為零，規則層允許明訂門檻 |
| 授予、替換與臨時放行 | `src/Reimagined.Runs/RunService.cs:482,837–854,920–966`、`src/Reimagined.Runs/RunService.OwnedSkills.cs:16–26` |
| 正式任務與前置 | `src/Reimagined.Runs/ClientQuests.cs:240–250,327,1385`、`src/Reimagined.Runs/RunService.JobQuestProgression.cs:8–16`、`data/original-client/quests/playable.json` |
| 轉職與職業之證 | `data/jobs/job-quests.json`、`data/original-client/items/items.json`、`src/Reimagined.Runs/RunService.Items.cs:148–156`。舊表 22 筆轉職有對應物品且欄位含 13，實體轉職另須符合已載入職業與父職業配對 |
| ACN 來源例外 | `data/jobs/arcanist-rotation.json:84,124,163,182,202,222` 有 25808、25809、25810、25814、25815、25816，`data/jobs/curated/acn.kit.json:151,159,167` 有資源對照。生成動作表缺這六列，僅列待查，不能據此判定技能失效 |
| 3.0 候選 | `data/jobs/e28-kits/DRK/catalog.json`、`MCH/mch-catalog.json`、`AST/astrologian.json`。只核對資料中的職業 ID、任務 ID、能力筆數和等級，未以候選目錄覆蓋正式載入 |

## 一次實機驗證

先驗證能自然滿足前置並領到職業之證的路線。確認領取後技能欄改變，卸下及重裝後技能不殘留或重複，進同步區再離開後高階技能正確停用及恢復。若正式規則仍不可達，先修前置與內容繫結，不需要玩家反覆練級。
