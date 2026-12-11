# 採集

基準 `586272e67de339d1c740ed6a73665ec07ed4092d`。核對三處台服採集點的區域、基底、工具類型、品項格及庫存道具。普通點的離線流程經 14/14 規則檢查；特殊點加成、可見性、原生位置實例、成功機率及刷新仍待實機。

1. 以專案 Python 執行 `python -B work/codex/systems/gathering/extract.py` 重生 `out/points.json`。
2. 在獨立副本 `git apply --check <gathering.patch>` 後套補丁，保留 `data/original-client/items/items.json`。
3. 用專案 SDK 離線還原及執行 `dotnet run --no-restore --project tests/Reimagined.Gathering.Checks -- <out/points.json 絕對路徑>`。補丁只增加可測的規則端，不開啟 UI 或連接埠。

[規格](spec.md) · [實機核對](live-checklist.md) · [重生及測試紀錄](verification.json)
