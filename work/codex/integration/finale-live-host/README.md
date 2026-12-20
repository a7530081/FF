# 新生終章連續主機驗收（70057 至 66711，可續至 66725）

本驗收以新角色直接呼叫 `Reimagined.OriginalFront.Bridge.Load / Handle / Tick`。同一個角色經由正式任務、戰鬥、回區與領獎處理。首段使用單一主機實例，續段在交付物品後特意關閉主機，再以同一份測試資料重開。沒有監聽網路、啟動客戶端、讀取正式角色或複製遊戲素材。

## 執行

在專案根目錄使用 PowerShell 7，指定要測的城市設定。完整版本自 70057 開始。`-Profile all` 可另加 `-Parallel`，只建置一次，三城各自以獨立程序和全新角色並行。腳本會等所有程序結束，任一城市失敗即回傳錯誤。預設為循序驗收。

```powershell
pwsh -NoProfile -NonInteractive -File work/codex/integration/finale-live-host/check.ps1 -Profile all -FromArchon
```

- `-Profile all` 依序執行 `uldah-finale`、`gridania-finale`、`limsa-finale`，也可各自執行。同一次建置共用 DLL，三城各有一名新角色。三個設定都會以專案內 Python 執行 `work/original-client-run/content_profiles.py`，再由主機的 `LocalServiceProfile.Apply` 展開 `OF_LOCAL_SERVICES=systems`。城市名稱代表載入的功能組合，本驗收從共通主線開始。
- `-FromArchon` 使用 [Archon.RunArchon](../archon-live-host/Check.cs)。預置 50 級咒術師、裝等 115、前置任務 66058 和 66236。驗收先檢查缺少前置時的拒絕，再逐項加入前置。70057 及其後續均由任務動作取得完成紀錄與報酬。
- 省略 `-FromArchon` 時從 66573 開始，只將 70057 設為已完成，沒有發給其報酬。省略 `-Profile` 則用最小手動開關組，限 66573 起跑。這兩種局部診斷都不證明 70057 可通關。
- `-BeforeBattle` 停在 69409 開啟第一個副本前。加上 `-FromArchon` 時仍會打 70057。`-GuardsOnly` 只測到 66573 的跨區拒絕。兩項短測不會產生完整成功報告。
- 預設以專案內 SDK 和本機套件源建置。加 `-Stage` 並提供 `work/e27/suite/` 下已備妥的 `v2-…` 目錄名稱，可直接使用該套件。腳本檢查 `manifest.json` 對應的 OriginalFront、Runs、Server、Combat、Geometry 五個 DLL，建置後再核對輸出與實際載入的檔案雜湊。設定與內容資料仍取自本機專案，這項檢查不代表啟動器已切換至該套件。

## 延伸驗收至 66725

```powershell
pwsh -NoProfile -NonInteractive -File work/codex/integration/finale-live-host/check.ps1 -Profile all -ThroughDawn
```

也可指定 `uldah-dawn`、`gridania-dawn`、`limsa-dawn` 其中一個。延伸模式會自動從 70057 開始，並要求主機正式解析 `OF_DAWN`、`OF_CHASE` 和 69410。先完成 66711，才將同一個主機及角色交給 [DawnProbe.Continue](../dawn-live-host/Program.cs)。第一包的 `*-finale` 與手動開關模式不會引用這個驗收專案。

- 69410 在 137 觸發追逐，依主機實際擊倒的目標推進。接續完成 69411。
- 69412 在區域 156 向 NPC 1006530 交付任務物品 2002997。此時任務須停在 255，尚未領獎。先以快照檢查重載，再對真正的驗收主機執行 `CloseFrontSession`、`Dispose`，指向原本新建的測試資料夾建立第二個 `Bridge`。
- 新主機不再設定角色等級或發給裝備。它透過 `hello`、`ready`、`quest-sync` 讀回角色，同時比對職業經驗、背包、任務與金幣。區域固定為 156，這一項不測預設登出位置。須讀回 `reportTradeConfirmed=1006530`，拒絕重複交付後，由場景 5 正式領獎。
- 重登前後另送 `duty-sync`，比較 `duty-state.cleared`。正式發行版要求前後皆為 `[15,16,830]`，直接比對角色的 `FirstDutyClears`，並另外核對商店的副本紀錄。任一紀錄改變都會使驗收失敗。本測試沒有再打同一副本，不能從陣列變化推論已實際重發首通獎勵。
- 以重連後的同一角色完成 69413 和 66725，檢查從 70057 起共十一項任務的獎勵清單，並重新讀回最後快照。重啟限於同一測試程序中的主機物件。

## 驗收範圍

| 任務 | 必須發生 |
| --- | --- |
| 70057 | 區域 212 接取、140 對話、1049 進入 QB5060。第一場第二波棄戰，回到原地，保留進度且無獎。第二場建立新場次，六個實體在三波內實際承傷與倒下，確認束縛、生命回復、角色存活與唯一推進，再回 140 領獎。 |
| 66573 | 從 140 接取。確認不能在 140 向 147 的 NPC 交付。經兩個區域出口到 141、147，仍需抵達正確 NPC 身旁。 |
| 69408 | 對話後向三個不同對象使用表情 30。太遠、表情不符、已完成的對象都不能重複推進。 |
| 69409 | 對話前不能報名 CFC 15。入場後須三名首領由存活轉為死亡，離場回 147 完成交付。 |
| 70058 | 依序完成 CFC 16、1053 場景 10、CFC 830 兩階段、場景 19、1052 的 QB5061、212 場景 30、交付。任務戰離場提示 1053，接續抵達 212，兩者分別驗證。 |
| 66711 | 70058 交付後才可接取，在 212 完成五人對話及領獎。 |

每個副本要求所有指定首領先存活再死亡、無團滅、一次首通獎勵及一次任務進度更新。原本固定 720 秒的測試限制會在正式裝等同步降低傷害後提前結束。現在以副本設定時限為準，90 秒沒有指定目標的血量進展即失敗。沒有改變怪物血量或傷害。

交付時核對金幣、職業經驗、選擇的物品及未選物品，重送相同要求不得重複給獎。每個檢查點都將這次新建的角色資料落盤，再以獨立 RunService 開啟快照比對。結束時必須只留下預期的任務完成、領獎及副本通關紀錄。

## 證據與限制

每次建置僅在 `work/e27/suite/results/finale-live-host-<GUID>/` 建立暫存、輸出與新的 `of-selftest-<GUID>`。完整通過才會寫出 `result-<profile>[-archon].json`，其中 `release`、`modules` 與 `applied` 可核對載入來源，`archon` 與 `journey` 分別列出前段及後續紀錄。庫內摘要不含完整測試角色、原始日誌或場次識別碼。`verified.json` 保留第一包成績，`verified-dawn.json` 另列延伸結果。

這是主機端連續驗收。測試會指定位置、場景完成事件、目標與自動戰鬥，並以 `duty next bosses` 輔助移至首領附近。戰果、任務序列及獎勵由伺服器自行判定。尚未驗證副本全程徒步可達、雜兵與所有機制、原版客戶端的提示和過場、按鍵手感與正式啟動器登入。購裝與穿戴交易由獨立案例驗收，本案例僅預置裝備。
