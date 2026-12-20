# 51 至 100 級正式主機驗收

**通過**。以本機原始碼建置，0 警告、0 錯誤。七個獨立新角色經過正式 `Bridge.Load`、`Handle(hello)`、`FieldWorlds` 與 `RunService`。共 2,203 個斷言，包含逐職業、逐等級的回歸檢查。未啟動遊戲、監聽連接埠或開啟既有角色。發行套件與客戶端實機需分別驗證。

## 如何重跑

在 Codex 專案根目錄執行以下指令。

```powershell
pwsh -NoProfile -NonInteractive -File work/codex/integration/post50-stats/check.ps1
```

腳本沿用專案內的 .NET 8 SDK 和本機套件來源。建置、日誌及角色均在新建的 `work/e27/suite/results/post50-stats-<GUID>/`，路徑若已存在即拒絕執行。首次結果位於 `work/e27/suite/results/post50-stats-58d91e4148b74784b2b3cadf3f8ce016/` 中的 `build.log`、`check.log`。

## 實測數值

野外 138 咒術士，傳出的屬性與戰鬥角色的生命上限相符。表內為測試角色的裸裝基準。

| 等級 | HP | 信念 | 詠唱速度 | check.log 行 |
| ---: | ---: | ---: | ---: | ---: |
| 49 | 1236 | 196 | 331 | 31 |
| 50 | 1276 | 202 | 341 | 43 |
| 51 | 1284 | 204 | 342 | 55、重讀 90 |
| 60 | 1358 | 218 | 354 | 114 |
| 100 | 3337 | 440 | 420 | 126 |

- 51 級劍術師 HP 1833。城內 130 的 51 級咒術士 HP 1284。
- 驗收時僅替測試場地設定等級上限，再透過原有的離場、進場重新建立場次。51 級依序同步至 50、18，設上限 60 仍為 51，解除同步維持 51。100 級依序為 50、18、60、100。兩個角色的職業等級均未變。這項檢查未走實機副本排隊。
- 正式招募的劍術師隊友在 51、50、60、100 級有不同 HP，與其使用的推薦裝備和有效等級一致。推薦裝備採現有表內不超過該等級的最高一套，未增加裝備資料。
- 於測試程序內停用完整玩家屬性，直接提供進食狀態 48 和食物列 9，確認 51 與 100 級的加成和到期恢復。這項檢查未操作背包或消耗道具。
- 驗證原 19 職業 1 至 50 級結果維持一致，90 級白魔法師參考點 VIT 406 對應 HP 3538。延伸表缺失、截斷、錯序、與既有參考衝突、出現不完整數值時均記錄警告並保留 1 至 50 級。

## 數值來源與估算範圍

- `src/Reimagined.OriginalFront/Bridge.LevelStats.cs` 共用一次載入。主機 `Program.cs` 的 `CurrentStats` 讀取場地已同步的 `PermanentLevelAtEntry`，城鎮讀取職業等級。隊友依其場次等級。裸裝 HP 和進食備援使用相同範圍。
- `src/Reimagined.Server/PlayerStatPipeline.Post50.cs` 使用 `data/original-client/e27-level-cap/level-mods.json`。51 至 100 級的 SUB 與 DIV 以 `paramgrow.json` 的 BaseSpeed、LevelModifier 逐級核對。主屬性、基礎 HP、坦克及其他職業的每點體力 HP 和攻擊係數，採現有 50、60、70、80、90、100 參考點。其餘 45 級僅在相鄰兩點間線性內插，主屬性和基礎 HP 四捨五入。**這些欄位是估值**。公開 [XivGear 等級表](https://math.xivgear.app/math/lvlmod) 可供對照整十級參考點。
- `src/Reimagined.Server/PlayerStatPipeline.cs` 將攻擊斜率與上面資料對應。既有武器傷害基準及 `monster-hp-v3.json` 的場地輸出成長均只到 50 級。延伸模式以 50 級作校準分母，仍使用當前屬性、武器與職業計算分子。整體輸出平衡仍待遊玩紀錄核對。
