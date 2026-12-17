# QB59 伺服器地形與擊殺核對

**現有碰撞能支援地區 307 的四個位置。競賽行為仍待接線。** 通用戰鬥會讓大石主動追擊。這次在場內量到它離開原位 10.137 公尺。把這四個位置直接交給一般全滅波次會改變競賽，測試維持任務與正式戰鬥入口關閉。

## 如何重跑

從專案根目錄以 PowerShell 7 執行下列檢查。

```powershell
& ./work/codex/integration/route-qb59/geometry/check.ps1
```

[執行檔](check.ps1) 只使用專案附帶的 .NET、離線套件來源與 [檢查程式](Check.cs)。每次在 `work/e27/suite/results/qb59-geometry-<GUID>/<GUID>/` 產生全新建置、合成角色和 `geometry.txt`。不開遊戲、不啟動服務、不讀既有角色，不將結果納入提交。成功應以程序結束碼 0 及最後的 `PASS QB59` 同時確認。

2026-12-17 的最終執行通過 120 項條件檢查，建置為 0 個警告、0 個錯誤。SDK 另顯示工作負載驗證提示，沒有更新或安裝。先前未配置武器的試跑未造成傷害，合成角色倒地。檢查目前使用專案內的 2055 風化咒杖與 30 級咒術師，無額外任務進度。

## 場地與落點

- `data/territories/served-index.json` 第 835–874 行列出共同背景 `s1f2`。135 是主區，307 的用途為 9。`data/original-client/quest-battles/e27-3/qb-59.json` 第 28–73 行將 307 對到 QB59、CFC 354 和等級同步 34。
- 讀取 `state/conversion-cache/territories/s1f2/collision/collision.rcol` 及同層 `scene/markers.json`。僅將 135 的實際標記與地形載入隔離目錄物件，經 `TerritoryCatalog.QuestBattleHost` 和 `FieldWorlds.StartQuestBattleInstance` 建立地區 307 的私人場次。依 `src/Reimagined.Server/FieldWorld.QuestBattle.cs` 第 86–97 行共用地形，無須另建場景。307 不在這次的公開野外清單。
- 4295468 在前述戰鬥資料中屬起點候選，未出現在這份標記檔的 PopRange。`data/original-client/quest-battles/59.json` 第 191–220、255 行明列 4295504 是敵方移動點、4312558 是 ACTOR0 定位點，正式起點仍空白。標記檔第 104427–104459 行可交叉核對 4295504 所在的 `QB_GaiUsb004_001` 圖層。主區交談位置 4259892 另見 `data/story/msq/quests/66347.json` 第 164–184 行。

[落點與角色核對](Check.cs#L97) 使用 `FieldTerritory.Stand` 與實際 `SpawnWave`。位置列、參數、基底及名稱分別核對戰鬥資料和 `data/original-client/encounters/e28-arr-qb/qb-59.json`。角色用途依[先前比對](../README.md)，台服實際名牌與競賽角色分工仍待確認。

| 候選身分 | 位置列 | 基底／名稱列 | 地面高度（公尺） | 自 4295468 水平距離（公尺） |
| --- | --- | --- | ---: | ---: |
| 對手 | 4295469 | 1769／2073 | 65.783 | 3.906 |
| 玩家目標大石 | 4295470 | 1770／2074 | 66.364 | 11.287 |
| 對手目標小石 | 4295472 | 1771／2075 | 66.190 | 12.906 |
| 炸彈 | 4295473 | 1772／1385 | 66.086 | 11.690 |

四個落點均無水平偏移，小石高度校正 +0.012 公尺。炸彈與小石、大石的三維距離分別為 1.677、7.528 公尺。這些距離不足以決定爆炸半徑或時間。

## 移動與誤選風險

[路徑測試](Check.cs#L201) 涵蓋候選起點與四個位置的雙向路徑、另兩個定位點各到四個位置、對手到小石與移動點、炸彈到兩塊石頭，共 20 條。兩種視線高度、`DirectlyWalkable`、`FindWalkPath` 和 `FindWalkPathToward` 都通過。再用 `PcbCombatGeometry.Move` 每步最多 0.1 公尺，累計 1,969 步，無碰壁、墜落或跨錯樓層。範圍限靜態地形，沒有測動態碰撞或客戶端移動。

[條件式移動](Check.cs#L257) 在測試內先以地區、擺位及完整角色資料識別大石，套用 `Bridge.RangeForJob` 的距離與 `ApproachAllowed`。劍術師條件走 93 步至 2.000 公尺，咒術師已在射程內，未移動。缺目標、錯選其餘三個角色、功能關閉、施法、倒地、手動操作與再次接近限制，共九種情況都保持原位。另以第二個無敵人場次的合成角色呼叫 [FieldWorlds.Command](Check.cs#L375) 逐步走到上述靜態近戰站位，123 次更新後距大石座標 2.061 公尺，停步後位置不變。

這些是隔離判斷與伺服器步行測量。`src/Reimagined.OriginalFront/Program.cs` 第 1727–1754 行的既有 `Approach` 從公開地圖查視線、依最近目標接近。此處公開地圖缺 307，最近者又是對手。日後應取本場次碰撞，先限定可選目標，再按視線和職業射程決定移動。

## 死亡接點與保留限制

[擊殺測試](Check.cs#L311) 將四個位置同時生成，設定無法觸發的結算條件。為隔離一次擊殺，另三個角色透過 `RetreatForCheck` 退出，三者均顯示 Dead 且未發出擊殺。合成角色以 `thm.fire` 造成大石最後一擊。

1. `src/Reimagined.Combat/CombatWorld.cs` 第 503–526 行由 `DamageEnemy` 產生正傷害及 `enemy-defeated`，可核對施放者、目標、技能和施放識別碼。
2. `src/Reimagined.Server/FieldWorld.cs` 第 1448–1458、1682–1702 行由 `UpdateMonsters` 與 `Kill` 記錄死亡。撤退也會標為 Dead，應以 `Defeats.Record` 成功為準。實際目標鍵是 `qb59.INIT_POP_1_ROC_01`，擺位 4295470、生成代次 0，與舊提案的 `m307.4295470` 有別。
3. `FieldWorld.Defeats.cs` 第 33–61 行的 `TakeDefeats` 一次取走本場事件。錯角色、錯世界、提前讀、重複讀、竄改識別與跨場沿用均未通過檢查。原橋接程式已會取走該批事件，日後應共用同一批資料。這次戰鬥世界與場地分別為第 722、726 次更新，應在同一場地更新內核對事件來源，避免直接比較不同時鐘的數值。

`FieldWorld.QuestBattle.cs` 第 219–234 行會替所有角色配置追擊、打擊及強制交戰。大石需要固定位置和獨立目標規則。對手行動、炸彈時序、同刻判定、失敗條件、正式進場、回區與推進任務皆未測。這裡沒有實作判勝或發放任務獎勵，戰鬥所得經驗只可能落在隔離角色。
