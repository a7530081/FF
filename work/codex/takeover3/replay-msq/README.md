# WAVE6A 重播資料核對

298 份任務、1,240 步、5 份索引已逐項重建比對。兩次輸出的 303 份 JSON 位元組一致。318 個變異全被攔下，含逐任務斷開首段 seqAfter 的 298 個負例，以及 20 個內容與索引變異。未進行實機重播，全部 replayStatus 為 OPEN。playableListed 僅記錄主樹名單。

## 操作

在儲存庫根目錄，以 PowerShell 及現有專案 Python 執行。prepare.py 只在 work/e27/suite/tmp 下新增獨立目錄，回傳測試資料夾。verify.py 可讀該目錄或已整合的 tests/fixtures/e28-replay。兩者都不啟動服務、不讀存檔。

```powershell
$py = 'work/original-client-study/venv/Scripts/python.exe'
$tool = 'work/codex/takeover3/replay-msq'
$fixtures = & $py -I -B -X utf8 "$tool/prepare.py"
if ($LASTEXITCODE) { throw 'prepare failed' }
& $py -I -B -X utf8 "$tool/verify.py" $fixtures --overlays
if ($LASTEXITCODE) { throw 'verify failed' }
```

根目錄 index.json 的 quests[].file 指向各分段檔。依 data/original-client/catalogue/msq.json 的 expansion 0 排序，三城分支交錯，實際先後看 prerequisites 與 setup。data/story/msq/quests 的 order 有同排序鍵差異，核對採 id、name、scenarioTree.orderKey。

| 分段 | 順序 | 來源與差異 |
|---|---|---|
| msq-1 | 1–72 | 72 份 e25d。刷新 66086 名單比對。65983 加入既有區域列。 |
| msq-2 | 73–145 | 70 份 e25d。66280、66282 來自 e27-blk-msq-missing，66284 來自 e27-b。刷新 66284 名單、66282 區域列，65879 補表列線索。 |
| msq-gap | 146–199 | 53 份 e25d，第 163 筆 66053 取 e27-blk-msq-missing/66053.json。 |
| msq-3 | 200–298 | 60 份 e25d 與 39 份既有覆蓋，按舊版 source.definitions 核對主樹同名資料及巢狀 definition。舊 488 步、607 項完成候選保存於 laneEvidence，重播只讀 steps.actions 與 path。 |

三份 replay-msq 補丁只讀取新增的任務 JSON。project.py 沿用第一份 build_msq1.py 資料轉換函式，涵蓋第二份格式並加 setup。舊工具不動態執行。第三份保留場景推定、完成候選和未解缺口。無 playPlan 時不推定完成。原有 liveEvidence 僅為歷史引用。

## OPEN

12 步缺少可供 path 使用的動作。--overlays 另核對 e27-gap-* 候選，不將候選自動改作主線，也不變更來源。

| 任務與段落 | 本機可核對的候選 |
|---|---|
| 66086 / 1 | gap-data-1，1003996 場景 2 |
| 65856 / 3 | gap-data-5，1002947 場景 16 |
| 66005 / 4 | gap-data-2，1002647 場景 19 |
| 65697 / 3 | gap-data-2 與 gap-order-4 同為 1003002 場景 5 |
| 65950 / 3 | gap-data-1，1002237 場景 5 |
| 66196 / 4 | gap-data-5，1004621 場景 11 |
| 66412 / 2 | gap-data-4，1006345 至 1006348 各對應 11、13、15、17 |
| 66448 / 3 | gap-data-5，1006416 場景 4 |
| 65939 / 2 | EObj 2001260，Level 3929792，缺完成互動 |
| 70057 / 4 | QUESTBATTLE0=5060，story 註記無 QuestBattle 列，缺足以確認入口的資料 |
| 70058 / 6 | 監聽列候選 1039201，缺場景綁定，未寫入推進路徑 |
| 66894 / 3 | 1008684、1008685 的 playPlan 為 null，保留 sceneCandidates，不賦予完成資格 |

66086、69390 的 playable 步驟與重播定義不符，66039 事件敵人的 BNpcName 缺漏仍保留。上述 12 步只統計缺 path 的情形，其他 gates 與 open 仍需個別判讀。
