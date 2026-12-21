# 3.0 到 7.3 主線副本入場檢查

[分段及地形驗證](host-steps.md) 記錄 14 組主線階段、4 張私有地形和 3 組模擬通關。以下表格仍以實際可排隊的場次計算。

目前能查 72 場的隊伍規模、等級、品級及主線階段，**新增可進場數為 0**。這是伺服器端入場條件檢查。主樹尚未提供這些場次可信的入場點、可執行遭遇、完成依據與回程。未開放的場次一律拒絕排隊，不建立隊伍、不發獎、不更新任務，也不會回傳預設座標。

| 資料片 | 獨立場次 | 有候選檔，未啟用 | 暫留 held | 待查 open |
| --- | ---: | ---: | ---: | ---: |
| hw | 13 | 9 | 2 | 2 |
| sb | 12 | 8 | 3 | 1 |
| shb | 15 | 11 | 4 | 0 |
| ew | 18 | 16 | 1 | 1 |
| dt | 14 | 11 | 3 | 0 |
| 合計 | 72 | 55 | 13 | 4 |

48 場四人、24 場八人，沿用原始隊伍規模。這份清單只涵蓋有主線資料可對照的場次。2.x 和其他難度有各自的入口。CFC 59、60 在歷史資料重複出現，保留原 2.x 路徑。今後若正式 DutyCatalog 已接管其中一場，register 仍交給原處理器。離線數量檢查會提醒重新核對基準。

## 主樹資料與檢查

- `src/Reimagined.Runs/ExpansionDutyIndex.cs` 保留已審查的數字清單，來源僅有 `data/original-client/catalogue/duties.json` 及 `data/original-client/duties/e27-{hw,sb,shb,ew,dt}/register.json`。變更清單需要人工核對上述來源，再明確執行 `compare.py --generate`。正常測試不寫索引。
- `src/Reimagined.Runs/ExpansionDutyAccess.cs` 於載入時重查正式目錄、登記資料與 55 份候選檔。檢查 CFC、地區、InstanceContent、等級與品級、隊伍規模、主線任務和流程步驟。登記衝突、重複、遺漏、欄位不符均保持關閉。候選檔的敵人數字僅做一致性比對。
- 角色條件由 `ReadExpansionDutyProfile` 讀取既有欄位，不初始化角色、任務或物品。已完成任務可通過重玩條件。未完成時須精確對上主線序號和現行任務的 instance-entry 綁定。同一任務可能包含多場，單憑任務編號不足以決定場次。
- `src/Reimagined.OriginalFront/ExpansionDutyHost.cs` 需同時設定 `OF_DUTY=1` 和 `OF_EXPANSION_DUTIES=1`。環境開關僅開啟查詢，不啟用副本實體。以下為既有橋接的 JSON 行格式，無需開新監聽器。

```json
{"type":"duty-op","ctx":11,"op":"expansion-list"}
{"type":"duty-op","ctx":12,"op":"expansion-check","cfc":1028}
```

回覆 `duty-result` 保留 ctx 與 op。查詢清單讀取靜態資料。單場檢查和未啟用的 register 回覆 `accepted=false`、`eligible=false`、`action=none`，並列出首要原因 reason、完整 blockers 和條件 availability。一般 list、sync、commence、已註冊場次不被攔截。

## 離線重跑

在專案根目錄用獨立 PowerShell 程序執行下列指令。流程只用專案現有工具與本機套件來源，建置輸出集中在本目錄的 `.temp`。自測只有合成角色條件，不讀存檔、不開遊戲、不監聽。

```powershell
powershell.exe -NoProfile -NonInteractive -File .\work\codex\integration\expansion-duty\check.ps1
```

實測建置 0 警告、0 錯誤，10 組檢查通過，包含 72 場逐場拒絕未登記排隊及未登記進場，2.x 路徑保留、等級和品級邊界、同任務不同階段、重玩、已在隊伍中、錯誤地區與誤開登記的拒絕。尚未在客戶端驗證。

## 歷史資料比對與後續

`compare.py` 的預設模式在離線核對時讀取 74 份提案內完整新增的 JSON 段落，不套用補丁。CFC 242 額外指向任務 68089，243 額外指向 68068，其結果指向別區，只保留主樹登記確認的 68080 第 6 段與 68025 第 2 段。25 場缺歷史入口標記。666 未找到緊接的回程，789 和 829 有多個候選目的區。這些線索只供核對，伺服器執行時完全不讀提案、修補或離線輸出。

優先補齊伺服器可驗證的進場、遭遇、結算與回程，再安排玩家確認實機碰撞邊界、隊友跟隨、離場清隊與客戶端任務顯示。目前無需玩家逐一重試這 72 場。
