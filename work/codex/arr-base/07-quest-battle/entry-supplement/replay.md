# 重跑 07c

使用專案既有 Python 與 .NET SDK。在 `D:\Download\remake` 開啟 PowerShell，先設定下列路徑。命令的工作副本、歷史測試快照與建置輸出均位於 `work/codex/`。每次使用新標籤；不覆寫上次的副本。

```powershell
$python = (Resolve-Path work/original-client-study/venv/Scripts/python.exe).Path
$layer = (Resolve-Path work/codex/arr-base/07-quest-battle/entry-supplement).Path
$gold = (Resolve-Path work/codex/arr-base/10-kill-binding/legacy-name-sync/local-verify).Path
$base = (Get-Content "$layer/test-results.json" -Raw | ConvertFrom-Json).base
$label = "replay-01"
& $python -B "$layer/prepare.py" $label --base $base
if ($LASTEXITCODE) { throw "prepare" }
& $python -B -X utf8 "$layer/verify-suites.py" "$layer/verify-$label" --gold-source $gold
if ($LASTEXITCODE) { throw "07c checks" }
```

`prepare.py` 從本機 Git 的明確基準建立新副本。按序套用 05、06、07、08、07b、09、10、10b、11、10c、07c；12 至 14 的前置盤點沒有額外修補。前十份只在私有索引暫存；07c 保留在副本的工作樹供檢視。完整驗證副本包含 `config/`、`data/`、`src/`、`tests/`、本輪前端、資料工具與三份歷史測試快照與 records.json。重播行尾時先以 canonical LF 和相同內容嚴格套用，然後將原本純 CRLF 的檔案恢復並核對 BOM。

`verify-native.py` 唯讀使用本機台服 EXD、固定 Git 版本的 Lua 解碼場景、QuestBattle 定義與場景索引，以及本機歷史 layout 檔。缺少指定原生表頁時驗證失敗。`verify-layer.py` 使用私有副本的場景產生器與前端驗證七個任務。Quests 只使用隔離的測試暫存目錄，NuGet 套件來源為空。後續要在同一副本接新層，可先用 `git diff --name-only` 對回本層的十二個目標，再在該副本暫存這十二個檔案。

四組 JobSim 的原始量測保留於 10c；07c 檢查基準與前置層累積修改涉及的 JobSim 程式、資料和建置輸入，並直接重算 10c 四份輸出位元組數與雜湊。07c 沒有另起 JobSim 模擬。若 10c 原始檔已清理，請依 10c 的重現說明重建該層輸出，不能用 JSON 中的舊雜湊代替實體檔重算。另一種 LF 工作樹的套用驗證可用另一個新標籤執行：

```powershell
& $python -B "$layer/prepare.py" eol-replay-01 --base $base --autocrlf false --thin
```


## 驗證紀錄

正式副本 `verify-windows/` 採 `core.autocrlf=true`，含 Quests 向上尋找的 `docs/MASTER-SPEC-V3.1.md`。前置嘗試中，`verify-final/` 缺少這個標記，副本內的 Quests DLL 向上讀到主樹的原始資料而得到 52/55，該次結果作廢。後續的 LF 副本 `verify-ready/` 加入標記，E14 歷史 fixture 和對照檔因工作樹換行不同，前端逐位元檢查為 66/67；其內容轉成同一行尾後一致。正式副本沿用 10c 使用的 Windows 行尾環境，Quests 55/55、前端 67/67。兩種行尾下 07c 十二個目標的邏輯 SHA-256 完全相同，詳 apply-eol.json。所有測試程序都在各自的私有副本啟動。
