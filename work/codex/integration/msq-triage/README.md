# 先查首個阻礙

下列指令只讀編表來源與隔離測試摘要，沒有主機程序、連線或角色檔。從專案根目錄執行。

```powershell
$py = 'work/original-client-study/venv/Scripts/python.exe'
$tool = 'work/codex/integration/msq-triage/locate.py'
& $py -I -S -B -X utf8 $tool 67774 --seq 255
& $py -I -S -B -X utf8 $tool 68023
& $py -I -S -B -X utf8 $tool --top 5
& $py -I -S -B -X utf8 $tool --priority 5
& $py -I -S -B -X utf8 $tool --priority 100 --single-step
& $py -I -S -B -X utf8 $tool --priority 3 --version 4x
```

- `lastSuccess` 是最後成功操作。`sequence` 是實際停止點，`requestedCompleted` 只按收據內操作紀錄計算。指定較後序號不能跳過前置。
- `manifest` 表示資料編譯時關閉。`source-only` 的物件、座標和場景僅供定位，還不能判定主機已接受。只有拿到主機拒絕才列 `hostCode`。`placement` 表示測試角色無法就位。
- `--priority` 先列出只剩一種編譯阻礙的任務，再按首個卡點數排序。`firstStops` 表示第一次停在此處的筆數，`singleCause` 和 `ids` 只收錄其餘步驟也沒有其他已知原因的候選。每筆只算一次，未走到的後續操作仍可能被主機拒絕。`--version` 可限定 2x 到 7x。
- `--top` 按原批次首個卡點統計，排除專用路線。沒有本機收據只能看靜態來源。若來源或索引已變更，需查符合的增量結果。
- 若改了規則，再執行[單筆主機測試](../msq-focus/README.md)。把輸出中的 `result` 名稱帶入 `--focus msq-host-…`。核對同一任務、目錄名、資料索引、主機版本與五份模組摘要。單筆結果不會覆蓋全表統計。
- `--result` 可指定既有批次結果 ID。沿用的資料顯示其實際驗證版本。驗收用 `test_locate.py`，同樣帶 `-I -S -B -X utf8`。

本輪七次查詢，首次解析 232 毫秒，後六筆各 16 到 46 毫秒，不含 Python 啟動。這是本機觀察值。用新版主機實跑 67774 則含建置及載入共 12.55 秒，最後成功序號為 3。第 4 段交付尚缺任務物品核發和交易紀錄。
