# 製作

基準 `3c5cfe3239abf9f46a628e525d492f858d7c977c`。配方 1、2、3 的材料、碎晶、產量及職業可從本機表反查。以既有物品欄規則測過實際配方的正常品質結算、取消、重送及失敗回滾，9/9 通過。真實工序成功條件、品質、耐久變化、經驗與封包均 OPEN。

1. 從專案跑 `python -B work/codex/systems/crafting/extract.py` 重生 `out/recipes.json`。
2. 在相同基準的獨立副本套 `crafting.patch`；若已移動主線，先 `git apply --check <patch>`。
3. 從該副本以專案 SDK 離線還原 `tests/Reimagined.Crafting.Checks`，再執行 `dotnet run --no-restore --project tests/Reimagined.Crafting.Checks -- <out/recipes.json 絕對路徑>`。需含 `data/original-client/items/items.json`。目前只提供獨立規則，沒有掛載前端。

[規格](spec.md) · [實測清單](live-checklist.md) · [驗證記錄](verification.json)
