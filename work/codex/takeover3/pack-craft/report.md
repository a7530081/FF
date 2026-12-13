# 第 6 包製作與第 8 包採集

## 結論

製作原規則加手動測試入口已在獨立副本通過建置與檢查。主樹原有 OF_CRAFT 接線僅到空 port，Program.cs 第 243、835 行已有分派，bridge_front.py 第 1106 行已有手動測試指令。沒有再加另一套前端或自動製作流程。採集已有正式程式，本包不套 gathering.patch。

## 套用與重跑

先以 git apply --check 核對 work/codex/systems/crafting/crafting.patch，再檢查本目錄 manual.patch。兩份在送交當時一起用 --whitespace=error --check 通過。請依原規則、manual.patch 的順序套用。後者包含 data/original-client/systems/crafting/recipes.sample.json。請留意忽略清單是否涵蓋此檔。

在副本根目錄使用專案 .NET 8 SDK、空 NuGet 套件來源與本機框架，建置以下三個目標，僅執行前兩個 Checks。第三項不可當測試執行。

1. tests/Reimagined.Crafting.Checks 以 data/original-client/systems/crafting/recipes.sample.json 為參數。原規則 9/9，含取消、重送、滿包回滾。
2. tests/Reimagined.ManualCraft.Checks 以副本根目錄為參數。共 41/41，含既有 wire 檢查 21 項。其餘使用記憶體中的 Career、ClientInventory 與實際手動製作規則，覆蓋開關、缺表、未知配方、職業／等級、換人、材料消失、偽造成品、重送、取消、HQ 排除與四格變更。
3. src/Reimagined.OriginalFront 僅建置，零警告、零錯誤。
4. 本機 Python -I -B -X utf8 work/original-client-run/e27_crafting_replay.py --applied，37/37。此處用預錄回覆核對既有 Python 前端，沒有連到 C#。
5. 在副本執行原 extract.py，把讀取基準指回本機表格，配方 1、2、3 及四份檔頭雜湊和 sample.json 完全一致。此處只讀參考 schema，未執行外部程式。

## 製作範圍

- 兩個開關均須明確設成 1。OF_CRAFT 未開時沿用 crafting-disabled。只開 OF_CRAFT 時維持 crafting-rules-not-attached。額外開 OF_CRAFT_MANUAL 才載入三份鍛造配方。
- 由既有測試入口手動執行 craft start <配方編號>，再選 craft cancel 或 craft complete。開始、取消不扣料。完成僅模擬一般品質，不能當作實際生產工序成功證據。
- 角色須已解鎖並選擇 BSM，具有 BSM 等級與既有背包。沒有替角色新增職業、升級或補料。是否能在原流程正常取得該職業與工具仍 OPEN。
- 完成時再驗角色、職業、等級、材料。以同一個 store.Mutate 扣料與入袋，採 host 的 attemptKey 作操作收據鍵。主機拒絕已結束的操作，失敗的扣料與發物不提交。SaveStore.cs 第 261 行起的收據保留期限仍適用。未完成的製作只保留於該主機，重啟不恢復，且未預扣物品。
- 本輪不讀存檔，因此沒有實跑 SaveStore、寫入收據、跨程序重送或重啟恢復。原生製作 UI、工序、成功率、品質、耐久、經驗、HQ、真實取消消耗、其餘配方與線上行為均 OPEN。

## 採集核對

- src/Reimagined.Runs/GatheringGate.cs 以 OF_GATHER=1 為開關。src/Reimagined.OriginalFront/Program.cs 第 254、834 行已有 TryAttach 與 gather-op 分派。bridge_front.py 第 746 行還要求 OF_GATHER_HANDLER_TYPE，未驗證時不截取事件。
- src/Reimagined.OriginalFront/E27/GatheringWireHost.cs 第 82–91、143、165–167 行。已有 data/original-client/systems/gathering/points.json，剩餘次數或產率來源不明會回 remaining-unverified、yield-unverified。不可自行假設次數、成功率、重生間隔。採集日誌未持久化。
- 獨立副本 Reimagined.Gathering.Checks 17/17，e27_gathering_test_wire.py --applied 35/35。測試用固定產率和回覆，未驗證實機。
