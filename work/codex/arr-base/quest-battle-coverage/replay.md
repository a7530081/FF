# 離線重播 07e

基準 56860fb，疊層順序見 verification.json。下列命令由 D:\Download\remake 執行。使用新的副本名稱。建置和輸出均位於該層私有資料夾，主程式及服務不啟動。

```powershell
$py=(Resolve-Path work/original-client-study/venv/Scripts/python.exe).Path
$b=(Resolve-Path work/codex/arr-base/quest-battle-coverage).Path
$t="$b/verify-replay"
& $py -B "$b/prepare.py" replay --base 56860fb
if ($LASTEXITCODE){throw "prepare"}
& $py -B "$b/apply-07e.py" --root $t
if ($LASTEXITCODE){throw "apply"}
& $py -B -X utf8 "$t/work/e25d/tools/build_playable_e25d.py" "$t/b2-final"
if ($LASTEXITCODE){throw "generate"}
& $py -B -X utf8 "$b/audit.py" --root $t --out "$t/audit-final"
if ($LASTEXITCODE){throw "audit"}
& $py -B -X utf8 "$b/run-probe.py" $t
if ($LASTEXITCODE){throw "rules"}
& $py -B -X utf8 "$b/publish.py" $t
if ($LASTEXITCODE){throw "front"}
```

資料交叉核對讀取本機台服 Quest、QuestBattle、Level、BNpcName，以及 R10 線索庫。離線測試將重新建立 matrix.json 與 report.md。既有 Quests 測試通過 55/55；07e 兩種行尾重播均與驗證副本五個目標的邏輯位元相同。六份生成輸出中，definitions 的 11 個 questBattleId 為唯一資料差異。JobSim 未在本層重跑。

完整 definitions 有尚未達可玩條件的任務；直接交給可玩清單載入器會遇到已有的空擊殺名稱 ID。正式規則探針使用本層重新生成的 playable.json。其餘結果綁定只有原生表與產生器驗證，沒有宣稱已通過正式任務推進。
