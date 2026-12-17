# 擴充地形離線驗收

`TerritoryCatalog.Load(projectRoot, false)` 預設讀取既有地圖。僅在程序內將 `OF_EXPANSION_TERRAIN` 設為 `1` 才加入這份已核對清單。未啟用時，無須額外地形檔。

## 驗收方式

在專案根目錄以 PowerShell 執行。兩個命令分別驗證原有建置與 ServerV2。

```powershell
& ./work/codex/integration/terrain-runtime/check.ps1
& ./work/codex/integration/terrain-runtime/check.ps1 -ServerV2
```

驗收直接參考 `src/Reimagined.Server/Reimagined.Server.csproj`，讀取本機轉換成果和現有地區、NPC、任務、副本及移動資料。每次另建 `work/codex/cache/terrain-checks/ground-*`，保留 `build.log`、`locations.json` 與重算的 `packs.json`。測試中的檔案損壞、失效和副本隔離檢查都只改動當次新建的測試資料。只使用既有工具與本機套件，無須啟動伺服器或遊戲。

若要從已完成的轉換成果補回本機快取，使用該次轉換在 `work/e27/suite/results` 下建立的目錄名稱。以下為這次驗收使用的完整來源。重新轉換後應換成新批次的目錄名稱。

```powershell
& ./work/codex/integration/terrain-runtime/check.ps1 -Stages geometry-iezdl0rr,geometry-6yxjnngm,geometry-r7a7ndc7,geometry-k9en4zcx,geometry-k7jzrknb
```

`stage.py` 只接收上述目錄規格的本機轉換結果，依序檢查背景、領地用途、來源檔、例外、面數與 SHA-256。只新增符合清單且尚不存在的檔案。已存在的檔案若指紋不同就拒絕，不會自動改寫。本機快取共 863,122,457 bytes、17,040,246 個三角形，位於 Git 忽略的 `work/codex/cache/territories/<bg>/` 下，檔名為 `scene/markers.json` 與 `collision/collision.rcol`。清單保留來源相對路徑和雙檔指紋。正式載入器及驗收工具固定核對 `packs.json` 的 LF 正規化 SHA-256。

## 本輪已核對範圍

- 在本機原有 34 張圖上啟用後增加 6 座城鎮、11 處野外、3 處室內，合計 54 張公開圖。另有 7 張私人戰場，只有 `RegisterInstance(territoryId, bgName, placeName)` 使用正確組合時才登記。未登記前，地圖與碰撞查詢都無法取得這些戰場。
- CFC 27、32、66、72、77、79、84 分別對應領地 1062、1063、1067、281、374、377、426。入口使用原有副本資料與事件物件 2000182 交叉檢查，私人戰場無通往公開區的出口。
- 222 個公開落點及 12 個戰場落點通過站位驗證。82 筆任務 NPC、12 筆金碟事件物件與 7 筆副本入口全數通過，共 101 筆、98 個相異位置。落點要求在原 X/Z、與標記高度差最多 2 公尺，且避開出口觸發區。互動標記與場景實例的位置差須小於 0.02 公尺，站立距離上限為 4 公尺，副本入口為 2 公尺。
- 雙向步行出口共五對，分別為 612 ↔ 635、612 ↔ 620、620 ↔ 635、620 ↔ 621、614 ↔ 622。核對觸發器、目的地、回程落點與站立高度。任一端失效即移除對應出口。
- 金碟移動列 131177 對應 388@5448900，131178 對應 144@5448873，131179 至 131181 對應 144@5649379。驗收比對原有傳送資料、標記圖層及站位。角色是否解鎖或能搭乘各段交通仍由移動規則判定。
- 844 室內場缺少地形圖塊表，僅接受清單中已核對的 2,580 個實例面與 48 個形狀面。1187 單一 PCB 表頭 664 面與葉節點 656 面有差異，僅採已核對特定來源雜湊的葉節點結果。281 的空圖塊表以原有模型和形狀提供碰撞。1067 和 377 的原始場景沒有 PopRange，未新增虛構座標。

## 驗收邊界

此處驗收載入、已列出的站位和地區分類。未驗角色能否連續步行走完全圖、完成任務、進出戰鬥或操作原版客戶端。新增地形不授予傳送權、任務進度或通關記錄。若個別地圖檔案不符合清單，其他有效地圖可繼續使用。清單本身驗證失敗時，全部額外地形保持關閉。
