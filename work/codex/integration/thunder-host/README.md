# 制裁之雷 69421 與真拉姆 77 的主機試驗

此路線預設關閉。已接上正式主機的報名、戰鬥、通關與回報。原版客戶端的顯示、腳本時序與增援仍待確認。舊的 `duty-77` 觀察模式只記錄候選，無法用於判勝。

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

以上測試直接定位至商人、NPC 和觸發範圍附近，前置任務、跨版本旅行與原版 UI 操作不在驗證範圍。戰鬥使用主機自動戰鬥與正常隊伍輸出，無傷害縮放或直接擊殺。使用者角色與實機環境不受影響。

## 封裝重播結果

`v2-hn1a59ea` 的發行識別為 `v2-6b12dbec55250cb5`。五個實際載入的組件皆與清單相符，建置零警告、零錯誤，75 項檢查全部通過。戰鬥歷時 150.8 秒，無團滅。2446、2274 均回覆瞬發，2275 回覆 3 秒，三招都有結算。只核發一次通關獎勵、一次任務進度更新。

主機紀錄中兩次 `DUTY WORLD entered 374` 分別代表測試放棄及重新進入。首領戰出現九次 `MOBSKILL cast m374.4712010 action 2275`。最後一次 `TRAVEL arrive (duty return)` 回到 152 的地面點 (198.37, -31.53, -221.86)。

## 本機規則和依據

- 額外啟用 `OF_DUTY_THUNDER_TRIAL=1`，並具備 `OF_QUEST_TRIAL=69421`、`OF_SCENES_NEW=1`、`OF_DUTY=1`、`OF_DUTY_COMBAT=1`、`OF_QUEST_RANGE=1`、`OF_EXPANSION_TERRAIN=1`。測試也啟用 `OF_QUEST_RANGE_FALLBACK`。舊 `OF_THUNDER_REPLAY=1` 與實戰路線互斥。
- `data/original-client/duties/blk-duty-bosses/boss-77.json` 第 28–29、59–62 行提供 4712010／2987／2832 與模型 345，拒絕 2988 助手。入口 4712006、出口 4712009 和主體均需通過 `f1fb` 地板驗證。無地形或存在 374 的衝突生成檔、血量覆寫時，不開放報名。
- 血量為**同級推估**。`data/original-client/encounters/e28-arr-d4/60.json` 第 60–64 行的 `hp.observedMaxHp` 是 2024 年國際服同級八人泰坦觀察值 349,333，該列的首領身分為推定。77 本身沒有實測 HP。以 `monster-hp-v3.json` 的 50 級基準 2,589 計算最近整數倍 135，`FieldMonsterHpV3.Health(50,135)` 取到十位得 349,520。只將該數值用於本試驗，沿用既有欄位，不新增執行時讀取 60 的相依。
- `data/original-client/encounters/e28-arr-d4/77.json` 第 68、107、146 行提供 2446、2274、2275 三個本體技能的作用範圍與讀條。排程器對瞬發使用最小正時距 0.01 秒，主機回覆 0 秒。電光讀條 3 秒，半徑採 3 公尺加現有碰撞半徑。傷害、節奏、感知、站位和首領死亡觸發 5010000 均為本機改編。第 6 段的 5020000 只負責返回確認。

## OPEN 與實機清單

1. 原版畫面能否由選單報名、進場、顯示八人、看到電光讀條及地面預警，退出是否恢復原區位置與 UI，仍需實機。主機紀錄的 `MOBSKILL cast`、`MOBSKILL resolve`、`DUTY WORLD boss down 2832` 和 `DUTY quests duty-cleared cfc 77: 1 quest entries advanced` 可用來對照。
2. 增援可核對 2833／2989「仲裁者之影」。`duties/cfc-77.json` 第 323–372 行記錄 10 筆觀測，其中六個樣本去重後四點距地面 0.250–0.255 公尺且均可直視首領。東南側兩點接近，這些位置是遊走樣本，無法據此宣稱三個固定生成點。
3. `encounters/e28-arr-d4/77.json` 第 409、449、530、556、563、746 行可對出三名增援的候選、2282 霹靂與 2283 充電。生成觸發、增援配置、階段、無敵切換時點均未落實。現有 `HeldPlacements`、`ReleaseAtHome` 與 `EngageSingle` 可沿用。`ReserveLastHealth` 限制單人單敵，不能直接套在八人戰。`bnpc-models.json` 和 `bnpc-models-trials.json` 均未列出 2989。名稱列 2833 不能替代模型基底 2989。2279、雷暴、滾雷、混亂衝擊及完整劇本亦未納入本次範圍。
