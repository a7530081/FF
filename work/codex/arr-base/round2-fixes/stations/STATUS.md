# 第 7 項　兩件站點的資料提案

**兩份提案可各自套用。66039 的載入錯誤已在副本修正。65856 的第 3 段只找到候選，派送仍 OPEN。** 基準 2e94889。僅新增 `data/original-client/quests/proposals/station-編號.json`，不加入 playable、station-trial、試驗索引或前端。三項狀態均為 false。QuestCatalog.Load 不解讀 enabled，停用靠未註冊及隔離路徑，勿把整份提案當成正式清單載入。

## [66039.patch](66039.patch)

- 原始 definitions-e25d.json 的第 1 段有三筆空名稱編號，且都指 3952090。src/Reimagined.Runs/ClientQuests.cs 第 158 行對 null 取整數，實際載入拋 InvalidOperationException。只補名稱會在第 157 行把同位置去重為一筆。
- 沿用 [A13 既有結果](../../../live-support/objectives/verified.json#L551) 的槽 1、3、5 和名稱編號 901。未重查敵名。以本機 Level 分別核對 3952090、3952281、3952286，區域 140、類型 9、基底 187，同步替換位置與朝向。未改原表的數量。
- 在副本用實際 QuestCatalog.Load 驗三個目標均有擺位，逐一重播六種順序，拒絕錯位置、錯名稱編號及重複。兩次時 UI8AH 為 2，仍在第 1 段。第三個不同實例後現有 K1Done 才進入 255。這是規則模擬。表列 2 與 [A13 回呼 3](../../../live-support/objectives/STATUS.md) 仍衝突。OPEN 要記現場每次擊倒後的 AH、階段與場景 10 是否要求交付三件，未確認前不啟用。

## [65856.patch](65856.patch)

- 原生第 3 段有監聽槽 6，NPC 1002947，TodoParams[2] 指向 3815997，區域 141。原始定義的 scenes 和 interactions 皆空。場景 15 PC11 及 16 PC79 都有 WYSTAN 字鍵。17 PC0 是戰鬥提示。[既有分析](../../../live-support/battles/STATUS.md#L72) 記錄第 4 段受理與提示的差異。
- 只在提案第 3 段加入場景 15 與該 NPC 的交談候選，標示 INFERRED-OPEN、completesStep=false。原 scenes/65856.json 以推定對齊把 15 配給第 4 段另一名同名 NPC 1002955。保留原第 4 段供比對，禁止兩段都自動播放 15。
- OPEN 要先確認四人交付各成功一次，記第 3 段點 1002947 的實際場景、結束回傳及變段。再記第 4 段 1002955 與 1002952 各自是否派送 15、16、17。QuestCatalog.Load 只核對目標，不能證明前端會播場景。

## 驗證

在儲存庫根目錄執行 `py -3 -B -X utf8 work/codex/arr-base/round2-fixes/stations/verify.py`。程式只重建本資料夾修補檔與 [驗證結果](verified.json)，用暫存副本個別 git apply --check 後套入，離線建置 Runs 與 [測試](Probe.cs)。41 項 C# 檢查通過。原版客戶端、事件派送、戰鬥與交付未實測。
