# 制裁之雷 69421 與真拉姆 77 的主機試驗

此路線預設關閉。已接上正式主機的報名、戰鬥、通關與回報。另有獨立開關可驗證三隻增援與制裁之雷。原版客戶端的顯示、正式腳本時序與位置仍待確認。舊的 `duty-77` 觀察模式只記錄候選，無法用於判勝。

## 重跑

在專案根目錄執行 `pwsh -NoProfile -NonInteractive -File work/codex/integration/thunder-host/check.ps1 -Stage v2-hn1a59ea`。此模式只參照該包的 OriginalFront、Server、Runs、Combat、Geometry 五個組件，啟動前、載入時與結束後核對套件清單的 SHA-256。任何組件缺失、額外增加或不同皆中止。改用 `-Source` 則從本機原始碼建置。

腳本使用既有 .NET、本機套件庫及 `duty-77/NuGet.Config`，每次建立獨立的 `work/e27/suite/results/thunder-host-<GUID>`。其下 `fixture-<GUID>/host.log` 保存該場主機紀錄，`summary.json` 保存版本、實際載入的五個 DLL 雜湊與測試結果。只在程序內呼叫 `Bridge.Load`、`Handle`、`Tick`、`Drain`，不開遊戲或連接埠，也不讀取現有角色。

| 階段 | 實際覆蓋 | 引用 |
|---|---|---|
| 購裝 | 新建 51 級 THM，預置剛好的 93,035 Gil。場地 397 的 1011228 對應商店 262520、262522。六次購買及穿戴後剩餘 0 Gil，雙手武器與五件防具合計裝等 67。關閉試驗時 77 不在主機清單 | `Check.cs` 的 `Open(397)` |
| 接任務 | 同一新角色指定地圖 152 重開，核對裝備仍在。只給予前置 66984。69421 按 1、2、4、6 場景走過發放者與三次對話，再以 8361398 的地面位置觸發場景 12。遠距對話、遠距觸發與提前排隊都拒絕 | `QuestHost.cs` 的 `ThunderSite` |
| 入場 | 77／374／20022，等級 50，裝等至少 65，完整八人編制。實到 374 並檢查七名隊友及首領在場。拒絕假擊殺、假勝利、未完成先回報、過期場次。放棄後可重排 | `DutyHost.cs` 的 `CanEnterField`、`FieldWorld.DutyParty.cs` |
| 擊殺 | 原生 `CombatWorld` 傷害與死亡事件。核對場次、角色本次 run、場地、隊伍、擊殺時間、精確生成物件與世代、未撤退、未全滅、註冊代號和任務段次。候選回呼、同名助手、一般 `boss-down` 及 `DirectorCleared` 均無法結算 | `Bridge.Thunder.cs`、`FieldWorld.Thunder.cs` 的 `CompleteThunderField`、`ClientDuties.cs` 的 `DutySession` |
| 回報 | 主機核發一次 award 與一次 quest-update，任務 5→6，返回 152 才接受場景 18，6→255，場景 20 交付。拒絕重複回報，重新開啟本場快照核對獎勵、錢包和完成狀態 | `QuestHost.cs`、`duties/result-contracts/77.json` 第 12、20 行 |

以上測試直接定位至商人、NPC 和觸發範圍附近，前置任務、跨版本旅行與原版 UI 操作不在驗證範圍。單體與增援的成功測試皆使用主機自動戰鬥與正常隊伍輸出，無傷害縮放或直接擊殺。使用者角色與實機環境不受影響。

## 封裝重播結果

`v2-hn1a59ea` 的發行識別為 `v2-6b12dbec55250cb5`。五個實際載入的組件皆與清單相符，建置零警告、零錯誤，75 項檢查全部通過。戰鬥歷時 150.8 秒，無團滅。2446、2274 均回覆瞬發，2275 回覆 3 秒，三招都有結算。只核發一次通關獎勵、一次任務進度更新。

主機紀錄中兩次 `DUTY WORLD entered 374` 分別代表測試放棄及重新進入。首領戰出現九次 `MOBSKILL cast m374.4712010 action 2275`。最後一次 `TRAVEL arrive (duty return)` 回到 152 的地面點 (198.37, -31.53, -221.86)。

## 本機規則和依據

- 額外啟用 `OF_DUTY_THUNDER_TRIAL=1`，並具備 `OF_QUEST_TRIAL=69421`、`OF_SCENES_NEW=1`、`OF_DUTY=1`、`OF_DUTY_COMBAT=1`、`OF_QUEST_RANGE=1`、`OF_EXPANSION_TERRAIN=1`。測試也啟用 `OF_QUEST_RANGE_FALLBACK`。舊 `OF_THUNDER_REPLAY=1` 與實戰路線互斥。
- `data/original-client/duties/blk-duty-bosses/boss-77.json` 第 28–29、59–62 行提供 4712010／2987／2832 與模型 345，拒絕 2988 助手。入口 4712006、出口 4712009 和主體均需通過 `f1fb` 地板驗證。無地形或存在 374 的衝突生成檔、血量覆寫時，不開放報名。
- 血量為**同級推估**。`data/original-client/encounters/e28-arr-d4/60.json` 第 60–64 行的 `hp.observedMaxHp` 是 2024 年國際服同級八人泰坦觀察值 349,333，該列的首領身分為推定。77 本身沒有實測 HP。以 `monster-hp-v3.json` 的 50 級基準 2,589 計算最近整數倍 135，`FieldMonsterHpV3.Health(50,135)` 取到十位得 349,520。只將該數值用於本試驗，沿用既有欄位，不新增執行時讀取 60 的相依。
- `data/original-client/encounters/e28-arr-d4/77.json` 第 68、107、146 行提供 2446、2274、2275 三個本體技能的作用範圍與讀條。排程器對瞬發使用最小正時距 0.01 秒，主機回覆 0 秒。電光讀條 3 秒，半徑採 3 公尺加現有碰撞半徑。傷害、節奏、感知、站位和首領死亡觸發 5010000 均為本機改編。第 6 段的 5020000 只負責返回確認。

## 增援試驗

`OF_THUNDER_PHASES=1` 需另外開啟上述 77 實戰路線。單獨設為 1 不開放報名。既有單首領方案維持不變，兩者皆要求 8 名隊員與實際首領擊殺。

執行 `pwsh -NoProfile -NonInteractive -File work/codex/integration/thunder-host/check.ps1 -Source -Case all`。已含增援程式的封裝可以 `-Stage` 代替 `-Source`，另指定該包識別碼。每一場都另開全新角色。第一包 `v2-hn1a59ea` 僅適用於 `control`。

| -Case | 覆蓋範圍 | 產物 |
|---|---|---|
| control | 預設單首領。檢查報名、單次核獎和存檔重開 | summary.json |
| success | 增援預先隱藏，拒絕提前放行。正常隊伍擊殺三隻，結算制裁之雷，實際擊敗首領後 5→6 並回報 | summary-success.json |
| wipe | 僅這場在增援登場後將測試隊伍的 parity、condition 各調成 0.1，讓增援存活至制裁之雷命中。核對 0/8、六秒後 8/8、首領滿血、增援隱藏、放棄離場、零獎勵與段次不變 | summary-wipe.json |
| all | 依序執行以上三場，在任一場失敗時停止 | 三份摘要和各自的 host.log |

- [專案查核紀錄](../host-routes.md) 引用[官方 4.56 更新說明](https://na.finalfantasyxiv.com/lodestone/topics/detail/e597114c5473edae40f259a45abe138f4d2a46e6)，採用仲裁者存活期間的首領保護。該紀錄沒有確認台服原始時序及數值。
- 三隻 2989／2833 與 2282 的直線長 48 加半徑 2、寬 4，2279 的圓形半徑 50 加既有判定半徑，兩招 3 秒讀條。見 `data/original-client/encounters/e28-arr-d4/77.json` 第 298、409、530 行。第 556、563、746 行缺少觸發、階段和生成配置。
- 本機試驗以 60% 為觸發點。三個編號 907729891–907729893 是本機識別碼。位置從 `data/original-client/duties/cfc-77.json` 第 323–372 行的移動樣本選取三個相距至少 24 公尺的點並驗證可站立。每隻採 `FieldMonsterHpV3.Health(50,5)` 的 12,940 點。2282 首次等待 1 秒、冷卻 12 秒、傷害 10%。2279 自增援開始 60 秒後排入施放，若提前清完則提早排入，須等候當前施法和恢復。存活時全隊覆滅，全部擊殺後改用 25% 傷害。這些時間、血量、傷害和位置皆為推估。
- `CombatWorld.ProtectedWave.cs` 以同一場的實際戰鬥物件限制傷害，在吸血、仇恨、極限技量表等計算前生效。增援存活時鎖在門檻，清完後可造成傷害但至少保留 1 HP 至 2279 實際結算。施法與命中依同一 instance 核對，一次施法對八個目標分別回覆 effect。最終通關只承認三個增援的真正擊殺及 4712010 身分符合的首領。增援無獨立獎勵、掉落或任務擊殺進度。

### 新主機的隔離驗證

使用 `-Source -Case success` 從正式來源執行，84 項通過。戰鬥 181.8 秒，首領 60% 觸發，持續保護 1,727 個 tick，三名 2282 施法來源均有結算。2279 一次施放、八人命中。首領實際死亡後給獎一次，任務推進一次，回報及重開新角色完成。證據在 `work/e27/suite/results/thunder-host-142ee555c13d44c88ffd5924ac5db607/summary-success.json` 和同目錄 `fixture-d8557ee935964087802723833eba2bcb/host.log` 第 767、1126、1161–1162、2195、2198 行。

全滅測試的入口距首領約 16 公尺，會被測試夾具的自動開戰半徑 24 公尺涵蓋。保留 `AutoEngage=true` 且不關閉自動戰鬥時，重生當刻可能再度開戰，見 `Program.cs` 的 `DutyWorldTick` 和 `EngageChoice`。這場在確認 0/8 後以原有 `auto off` 指令停用自動開戰，再核對六秒後的入口狀態。正常輸出場次維持自動戰鬥。

使用 `-Source -Case wipe` 從正式來源執行，79 項通過。全滅後 360 tick 從入口恢復，首領滿血、三名增援隱藏。零核獎、零推進。證據在 `work/e27/suite/results/thunder-host-ab1dba60e062452abc66094114a7a890/summary-wipe.json` 和同目錄 `fixture-cd81fb5c42f746a58387aaf0ef4a0442/host.log` 第 766、1597、1644–1648、1651 行。

### 第二版封裝重播

目標 `v2-d0sw5_99`，發行識別 `v2-03f1496dca856630`，封裝自測 `1536/1536`。各案以 `check.ps1 -Stage v2-d0sw5_99 -Case <案例>` 分開執行。每案使用新角色，記錄於 `work/e27/suite/results/` 下各自的 `thunder-host-<ID>/`。每份摘要保存實際載入 DLL 的 SHA-256。下列行號取自該案唯一的 `fixture-*/host.log`。

| 案例 | 檢查數 | 結果目錄 ID | 紀錄行號與結果 |
|---|---:|---|---|
| control | 76 | `88601645546449a38f98c7f3171e609d` | 第 55、63 行進場，未生成增援，第 1806、1809 行首領死亡和任務推進。150.8 秒，核獎一次、進度一次 |
| success | 84 | `6b8ac07d8b094646a7f40855d8111c23` | 第 766 行增援，第 834、839、842 行三個 2282 來源，第 1120、1155 行 2279 施放與結算。第 2185、2188 行擊殺並推進。181.35 秒，保護時間 1,756 tick，回報、重開皆通過 |
| wipe | 79 | `7cc4b756eaf141a989b4bb16007906d1` | 第 766 行增援，第 836、841、844 行三個 2282 來源，第 1602、1651 行 2279 施放及結算。第 1649、1654 行全滅及重生，零核獎、零推進 |

五個組件在執行前、實際載入時及結束後均符合相同清單。三案皆零建置警告與錯誤。各案會重跑前段流程，因此檢查數含共用步驟。滅團由伺服器立即記錄，畫面效果每兩個 tick 整批送出，所以第 1649 行的滅團訊息早於第 1651 行的效果紀錄。

這些結果驗證正式封裝的主機流程。場地中的增援模型、讀條、地面預警與玩家實際操作仍須另外核對。重播中角色由測試夾具定位到 NPC 和觸發範圍，沒有執行完整徒步旅程。

## OPEN 與實機清單

1. 原版畫面能否由選單報名、進場、顯示八人、看到電光讀條及地面預警，退出是否恢復原區位置與 UI，仍需實機。主機紀錄的 `MOBSKILL cast`、`MOBSKILL resolve`、`DUTY WORLD boss down 2832` 和 `DUTY quests duty-cleared cfc 77: 1 quest entries advanced` 可用來對照。
2. 增援可核對 2833／2989「仲裁者之影」。`duties/cfc-77.json` 第 323–372 行記錄 10 筆觀測，其中六個樣本去重後四點距地面 0.250–0.255 公尺且均可直視首領。東南側兩點接近，這些位置是遊走樣本，無法據此宣稱三個固定生成點。
3. 使用有增援的獨立設定，先看 2989 三個模型是否可見、可選取、能切換目標，2282 地面直線和 2279 讀條、命中及重生是否和主機同步。若看到 `DUTY WORLD 77 local-estimate guards=3` 卻未顯示增援，請核對該場模型索引。2283 充電、雷暴、滾雷、混亂衝擊和其餘劇本尚未納入。
