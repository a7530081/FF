# 八人副本的隊伍建立與清理

原先副本已排好八個位置，進入戰鬥世界時仍只會選取前三位隊友。現在由 [CompanionPlanner.PlanFullDuty](../../../../src/Reimagined.Runs/Companions.cs) 核定兩坦、兩補、四輸出的八人計畫。[報名](../../../../src/Reimagined.OriginalFront/DutyHost.cs)與[實際建立隊員](../../../../src/Reimagined.Server/FieldWorld.DutyParty.cs)分別核對角色職能、同步等級、職業及排列。只有已進場的完整副本名單可建立七名隊友，野外仍限三名。

- 秘術師及召喚師擔任輸出時可另聘學者。只在八人組依職能區分共用成長紀錄的分支，保留一般選角規則。缺少合法組合時拒絕入場。
- [場上隊伍](../../../../src/Reimagined.Server/FieldWorld.cs)分兩排跟隨。活動期間拒絕替換或解散，離場時結束所有隊友的活動。隊伍建立失敗會清理已建立的成員。
- [測試](Check.cs)只在記憶體為 CFC 59 和區域 292 建立無敵人、無獎勵的測試資料，使用既有 w1fa 地形及同一碰撞面做野外反例。沒有更動正式目錄、任務進度或副本條件。尚未驗證完整副本、客戶端顯示、戰鬥或結算。

## 離線重跑

從專案根目錄執行。測試只在 `work/e27/suite/results/duty-party-<GUID>` 寫入建置結果及合成角色。每次都是新的獨立目錄。

```powershell
& ./work/codex/integration/duty-party/check.ps1 -Regression
```

`-Regression` 另跑副本與職業引擎檢查。舊參數 `-Classic` 僅供相容，使用同一套建置。

2026-12-17 兩次執行各通過 403 項檢查。咒術師、秘術師、劍術師、幻術師各帶隊兩次，逐一核對七名隊友到場、站位、等級、重整與退出。另以弓箭手帶隊模擬最後一人建立失敗，核對已入場的隊友全部離開。測試拒絕從野外要求七名隊友、換序、重複、遲到及缺位。副本回歸 12/12，職業引擎 55/55。職業引擎仍列出 14 個既有技能前置任務尚未進入規則鏈。

本次輸出目錄為 `duty-party-aac859b458934520a19ba0b47ac3d599` 與 `duty-party-3b40ce0c178f41528ab299b9f0a5a111`。
