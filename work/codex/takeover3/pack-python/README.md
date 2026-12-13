# 三個 Python 規則包的隔離驗證

結果為三份規則與原生表核對通過。三份原始 rules.patch 都以單一檔名為目標。modules.patch 保留原內容，只把目標移到各自的 rules/。驗證只在 work/e27/suite/tmp/pack-python-* 進行，沒有部署到 E27 宿主。

| 來源（相對於 work/codex/systems/） | 對應新增檔 | 驗證與範圍 |
|---|---|---|
| housing/rules.patch | housing/rules/housing.py | 室內物件 1,609、庭院物件 351、土地表 5 列。單一屋主、合法移動、外部邊界回呼、放置取回與庫存守恆。 |
| gold-saucer/rules.patch | gold-saucer/rules/saucer.py | 可用卡 449 張。仙彩尾數、微彩結算一次、4/6/8 局部規則、基本牌局雙方先手、9 手、四向翻面、剩牌及和局。 |
| repair/rules.patch | repair/rules/repair.py | 27,524 件裝備、234 個可連結魔晶石儲存格、101 列修理價格原值。NPC 恢復至 30000、自修資格與材料、一般鑲嵌孔位。 |

## 重跑

從專案根目錄執行。E27_TC_EXD 需指向本機唯讀 named_tables/exd。已整合模組時另加 `--installed` 檢查現行三個檔案。預設檢查已交付的 modules.patch 與 results.json。只有要在本目錄重新產出兩檔時才用 `--emit`。

```powershell
& work/original-client-study/venv/Scripts/python.exe -I -B -X utf8 work/codex/takeover3/pack-python/verify.py
```

工具先對照 inputs.json 的 13 個本機來源雜湊。每次在新暫存區建立兩個空白 Git 儲存庫，確認工作根目錄。第一個用 `git apply --check --directory=work/codex/systems/<包>/rules` 及同參數套用該包的 rules.patch。每包重用 extract.py、tools/store/exdio.py 及 check.py，完整 EXD 輸出只在暫存區，核對 sample.json。第二個驗證 modules.patch 並比對三檔雜湊。兩種套用共 4 次重複套用都必須拒絕。兩輪結果及規則內容一致（統一 LF）。無須複製到專案根目錄，無須執行 systems/handoff/replay.py。

## E27 宿主重疊與 OPEN

以下檔案相對於 src/Reimagined.OriginalFront/。只做靜態核對，未啟用開關或測試原版客戶端。各項都保留既有單一入口，不新增平行記帳或獎勵路徑。

- 房屋由 Program.cs 123、889 的 OF_HOUSING 控制。E27/HousingHost.cs 71–90 核對住宅區移動，74、76 仍拒絕房屋進出。Estate 的 outside/yard/inside 只描述抽象狀態。地塊、區號、產權費用、座標與背包交易仍 OPEN，不能用測試中永遠回真的邊界回呼取代實際幾何。
- 金碟由 Program.cs 122、885 的 OF_SAUCER 控制。E27/GoldSaucerHost.cs 40 處理記憶體餘額及操作去重，68 回應餘額同步，98 仍拒絕牌局視窗。Python 測試的獎額是輸入假值，沒有正式開獎排程、賠率、牌局視窗、實際入帳或持久化證據。
- 修理由 Program.cs 99、245、833 的 OF_REPAIR 控制。E27/RepairMateriaHost.cs 35 的 30000 與 Python 相同。77、87 拒絕鑲嵌與自修，105、110 在未接報價和原子寫入時拒絕。修理價格索引、自修增加量、材料消耗與禁忌鑲嵌成功率仍 OPEN。Python 只回傳計算結果，不扣費或寫入庫存。

Program.cs 4522、4528、4530 是宿主自己的檢查入口，本輪未執行。現有測試結果不代表跨宿主流程通過。
