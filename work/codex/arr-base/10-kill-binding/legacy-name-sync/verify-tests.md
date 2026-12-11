# 10c 獨立驗證重跑

在本層資料夾內建立獨立 Git 副本，簽出 `27f4109f342eaa089a96ca742d7f300c3d245f8e`。依 11 的 [驗證步驟](../../11-instance-duty/verify-quests.md) 重播 05 至 11，包含 07b、10b 與三份歷史快照。將每一層已套用的來源路徑暫存於這份私有副本，使索引成為下一層的基準。可從本機複製 `work/e25d/out/kill-evidence.json` 供 `audit.py` 使用，原始輸入 SHA256 為 `b78fcb43b9bf9290b8349e4a0d50dc1215ba9e0a938b27300383ab4e0e4c5f36`。

從私有副本根目錄執行以下 PowerShell。套用 10c 之後保留未暫存狀態，驗證程式會用前置索引逐列比較兩份 bindings 及 installed 資料。

```powershell
$python = 'D:/Download/remake/work/original-client-study/venv/Scripts/python.exe'
& $python -B ../audit.py --root . --out audited-pre-layer.json
if ($LASTEXITCODE) { throw 'audit' }
& $python -B ../apply-10c.py --root .
if ($LASTEXITCODE) { throw 'apply-10c' }
& $python -B -X utf8 ../verify-stack.py --checkout . --patch ../10c-legacy-names.patch
if ($LASTEXITCODE) { throw 'verify-stack' }
```

`route.json` 逐職記錄三城起始路線，`test-results.json` 記錄 Quests、Duty 與四支 Python 離線測試。JobSim 沿用 11 層的 Release 設定和四種工作負載，在私有副本產生新檔，再將位元組數和 SHA256 與 11 層逐組比較，輸出至 `gold-results.json`。這些結果涵蓋服務規則、靜態資料及戰鬥模擬。原版客戶端中的敵人出生、遭遇綁定與擊殺記點均未實測。
