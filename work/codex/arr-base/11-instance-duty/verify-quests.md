# 第 11 層離線重跑

以 `4e6d583` 的獨立副本為基準，在私有索引按序套用 05、06、07、08、07b、09、10、10b。05、06 用 `git apply --index`，其餘用各層的 `apply-*.py --root .`。每次只在私有副本暫存該層已套用的路徑，讓下一層的前置檢查能辨識額外修改。從副本執行 `python -B ../apply-11.py --root .`。所需三份未追蹤歷史快照與上一層相同，沿用本機副本，只複製原相對位置的以下三檔。

- `work/e25d/out/playable-before-e25d.json`
- `work/e25c/out/playable-before-e25c.json`
- `work/e24/quest-tools/out/playable.installed-before-e24.json`

在此獨立副本根目錄執行以下 PowerShell。還原來源是空目錄。只建置 OriginalFront，只有 Duty 與 Quests 的工程檢查及純資料 Python 測試會執行。

```powershell
$env:DOTNET_CLI_HOME="$pwd/.dotnet"
$env:DOTNET_NOLOGO='1'
$env:DOTNET_SKIP_FIRST_TIME_EXPERIENCE='1'
$env:DOTNET_CLI_TELEMETRY_OPTOUT='1'
$env:DOTNET_ADD_GLOBAL_TOOLS_TO_PATH='0'
$env:DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE='true'
$env:NUGET_PACKAGES="$pwd/.packages"
$env:REIMAGINED_QUESTS_TMP="$pwd/lane-events/quest-checks-11"
$env:REIMAGINED_DUTY_TMP="$pwd/lane-events/duty-checks-11"
$sdk='D:/Download/remake/work/engine_route/dotnet/dotnet.exe'
New-Item -ItemType Directory -Force -Path .offline-packages | Out-Null

foreach ($project in @('src/Reimagined.OriginalFront','tests/Reimagined.Duty.Checks','tests/Reimagined.Quests.Checks')) {
    & $sdk restore $project --source "$pwd/.offline-packages" -p:NuGetAudit=false -p:UseSharedCompilation=false --disable-build-servers
    if ($LASTEXITCODE) { throw "restore $project" }
    if ($project.StartsWith('src')) {
        & $sdk build $project --no-restore --disable-build-servers -p:UseSharedCompilation=false
    } else {
        & $sdk run --project $project --no-restore --disable-build-servers -p:UseSharedCompilation=false
    }
    if ($LASTEXITCODE) { throw $project }
}
& 'D:/Download/remake/work/original-client-study/venv/Scripts/python.exe' -I -B -X utf8 work/original-client-run/test_duty_flow.py
if ($LASTEXITCODE) { throw 'test_duty_flow' }
```

實測 OriginalFront 編譯 0 警告、0 錯誤，Duty 10/10、Quests 55/55、Python duty 44/44。三組 CFC 共用實際服務的副本註冊、入場、死亡判定、獎勵與離場方法。測試以對應任務的等待序列建立記憶體狀態，並把實際 award 的 CFC 交給 QuestRules。進度與掉落使用測試角色。未啟動完整 Bridge、屍體產生流程及客戶端，導演封包、進場座標落地、返場地面與 NPC 可互動性待實機驗證。三任務仍未列入 playable。

檔尾驗證以六個修改檔在前置私有索引的內容建立兩個小型 Git 副本，一組 LF、一組 CRLF，分別套用同一補丁。兩組六檔正規化 SHA256 均與實際建置、測試的內容相符，見 `apply-false.json` 與 `apply-true.json`。
