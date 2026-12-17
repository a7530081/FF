# 新工作區與發布核對

2026-12-17。開發與測試根目錄為遊戲目錄下的 `codex`，版本化主機在同層 `server/releases`。兩者都在本機。新版已建置並複製，尚未切換既有啟動流程或實機驗證。

## 原目錄目前要保留

- 已從原有 main 建立無硬連結的 Git 副本。當時未提交的六個測試與工具檔及兩個基準檔在複製後逐檔核對，後續修改只在新副本。
- 舊目錄仍有一筆 stash、未追蹤的 claude-uncommitted.patch、未移轉的 state/original-client、state/server-v31 和 work/original-client-run/game。僅查存檔目錄是否存在。原始碼根目錄之外的未追蹤與忽略檔未全面驗收。
- 兩份舊啟動腳本 run_e1.ps1、run_e3.ps1 仍含舊路徑，請勿把它們當作新版的啟動入口。沒有變更遊戲安裝、角色存檔、防火牆或系統設定。
- 刪除前仍需保全舊版獨有資料，並確認完全不依賴舊路徑的實機測試通過。

## 搬移後的獨立驗證

- 任務戰鬥檢查器改用專案內的讀表工具和 44 欄 TerritoryType 定義。逐列比對 1,234 筆 QuestBattle，結果相同。既有另一套 46 欄定義不適用。預設讀取相鄰的素材提取目錄，其他配置可指定 BLK_QB_EXD。BLK_QB_ROOT 可指定證據包所在的專案根目錄。
- check_blk_qb_enemies.py --selftest 核對 1,589 筆，七種錯誤全部檢出。沒有重掃選用的原始觀測壓縮檔。尚有 18 筆敵方候選與 79 筆敵方未解，資料一致性通過不代表全部綁定。
- build.py --verify v2-2b5f2d987fcfa24a 七檔相符。test_package.py 六項通過，測試只使用暫存的假資料。

## 選用工具

旅行資料、商店、地形和效能工具八支改用工具所在位置推導根目錄。另複製 259 檔共 329,988,122 位元組，逐檔 SHA-256 相同後只改了本機 work/item-data/_lib.py 的根目錄。包含商店輸入、Godot 執行檔、.NET 10 核心執行環境與 AssetBridge 的 DLL 和兩份描述檔。這些檔案留在本機，不進 Git。

僅檢查語法與路徑。沒有載入 pickle、執行外部工具、重建資產或開壓力測試服務。未驗證 AssetBridge 其他非 DLL 資料、效能測試的獨立主機及其他舊工具輸入是否齊全。此項不代表可以刪除舊目錄。

## 複製內容核對

下列 10,071 份來源檔相對路徑與 SHA-256 逐檔檢查，差異 0。略過 Python 生成的 pyc。數字不含其他未移轉資料。

|項目|檔數|位元組|
|---|---:|---:|
|.NET SDK 與執行環境|5140|748813829|
|本機 NuGet|3654|633607364|
|Python 虛擬環境|528|15440009|
|territories|731|2316779803|
|field-hunts|16|446641|
|towns|2|194645|

## 7.3 任務 70908 的查證界線

[FFXIV Online Wiki](https://ffxiv.consolegameswiki.com/wiki/Blades_in_Waiting) 與 [Gamer Escape](https://ffxiv.gamerescape.com/wiki/Blades_in_Waiting) 的步驟都先搜尋古魯加，再與他交談。與 dt-base/definitions/definitions.patch 中 70908 的次序一致。第 3 段 1054612 沒有 levelRow，第 4 段 1054614 才有 11860977。dt-base/fixed-meals/DawnTrailJourney.cs.in 第 77–78 行另將 11860975 當提示、11860973 當候選擺放，要求同一區域和場次的可見、啟用、互動與實例證據。公開資料無法判定當次狀態。維持 OPEN，不拿後一段替代。

## 既有資料片提案

```powershell
work/original-client-study/venv/Scripts/python.exe -B work/codex/takeover3/arr-status/coverage.py --check
work/original-client-study/venv/Scripts/python.exe -B work/codex/server-v2/check_proposals.py
```

後者將五份 apply-order.md 列的基本提案試套在暫存索引和獨立 Git 物件目錄。基準 764654c8，135 份中 134 份可套用，蒼天首份已存在。此範圍不含五版合併重播的額外轉接或正式註冊。新報告寫至 work/e27/suite/results/expansion-patch-check.json。

|主線|站數|基本階段|未解階段|曾有條件式交付或整段證據|仍待補|
|---|---:|---:|---:|---:|---:|
|3.x|138|622|139|133|5|
|4.x|162|798|174|157|5|
|5.x|157|862|198|147|10|
|6.x|155|986|296|144|11|
|7.0 至 7.3|125|784|195|117|8|

737 個編號、原生代碼、等級、前置編號均與各版路線表相符。未解階段是基本定義的 unresolved 計數。另兩欄以 snow-e27 加 two-entry-gates 差異表重算，paid 652、full 46、pending 23、end 5、open 11。只核對歷史分類和參照路徑，沒有重跑全部舊重播。正式主線表 3.x 至 7.3 仍為 0，未證實同角色連續實機。版本標籤 730 下十站，八站 paid、一站 full，70908 的圖層與提示物件不同，仍缺啟用證據。
