# 副本戰鬥接線

正式讀取路徑由 FieldWorld.OriginalSpawns 進入 DutyCastTrial，檢查資料、場次及生成身分後交給 DutyCastSchedule。OF_DUTY_CAST_TRIAL=1 且 OF_MOB_SKILLS 未停用才載入。此變更沒有修改預設開關或存檔。

| CFC | 已接入正式排程 | 仍待處理 |
|---|---|---|
| 56 | 只用本體 4126276，焚燬 453 為 120 度扇形，火神爆裂 454 為半徑 16 的自身圓形附擊退。兩者皆保持台服原始詠唱值 0，進入戰鬥引擎後沿用 0.01 秒最小步長，不顯示地面讀條 | 4126284 是同名輔助物，4126281 是火獄之楔。這兩筆仍由 ClientDuties.IfritHeld 保留。455 與 456 只標示演出，733 與 734 由輔助物施放。未把演出當額外傷害，未提前發動 458 |
| 57 | 只用本體 4039257，岩石破壞者 641 和激震 642 為瞬發。80% 與 50% 各有一次 4.5 秒大地撞擊 651。第一次結算後才會開始 3 秒、長 35、寬 6 的地裂 650，擊中會造成擊退 | 地裂沿用目前仇恨目標。跳躍回場中央、縮場、依距離衰減、石牢、核心及核心限時失敗尚未接上 |

資料依據為 data/original-client/encounters/e28-arr-d1/cfc56-ifrit.json、e28-arr-d2/enc-57.json，以及 spawns/encounters/1045.json、1046.json。一般版[伊弗利特](https://ffxiv.consolegameswiki.com/wiki/The_Bowl_of_Embers)、[泰坦](https://ffxiv.consolegameswiki.com/wiki/The_Navel)與[泰坦技能整理](https://ffxiv.guide/arr/titan)用來確認技能先後與擊退類型。血量門檻參考現有 timeline.phaseTriggers，冷卻與傷害百分比是暫定值，兩組擊退 4 與 8 公尺亦為本地估算。時間軸同步時鐘不直接當作戰鬥秒數。此排程既不判勝也不發獎。輔助物與寶箱不會因排程而得到額外結算。

## 只驗本次變動

從專案根目錄執行。Python 預檢約束來源、本體、技能與兩次階段。獨立 .NET 驗收在程序內讀取正式伺服器組件，使用臨時記憶體角色。測試會切換程序內開關、調整該記憶體敵人的生命值、觀察戰鬥時鐘、傷害及擊退，並在離開時還原開關。無須開遊戲、連接埠、存檔或額外素材。

```powershell
python -I -B -S -X utf8 work/codex/integration/encounter-bridge/test_trials.py
python -I -B -S -X utf8 work/codex/integration/encounter-bridge/test_index.py
dotnet run --project work/codex/integration/encounter-bridge/EncounterBridge.Checks.csproj -- .
```

## 索引與未接入範圍

encounters.json 只供查找與後續接線。optIn 代表 10 場、13 個本體、29 項已設定的施法步驟，本機仍須符合各自的開關與地形。前一期已載入 8 場、11 個本體、22 項步驟的離線紀錄在 work/codex/integration/msq-triage/offline.json。獨立手寫的 4、66、72、77 不靠這張通用表計數。

candidatesOnly 為 3.0 至 7.3 的 72 場。只以 CFC、InstanceContent、區域、人數與 e27 資料吻合者前進。55 場共 146 個本體候選，各自用本地 BNpcName、BNpcBase 比對名稱、模型與位階。R10 僅讀 actor_action_declarations 與 actions 數字表，要求兩套 Global 7.3 來源同場、同模組、同基底、同技能、同施法時間與目標，並用本機 Action 及 Omen 核對。兩套社群來源可能共用上游。扇角與環形內徑從提示代號推估，作用範圍和傷害仍要驗證。篩選結果為 17 場、22 個本體、29 個候選，沒有自動生成或套用。CFC 714 的 9260、9261 共用 11481，CFC 869 有多筆同名，索引保留歧義且不自動配招。

highEnd 為 112 個獨立高難身分，含 41 極、60 零式、6 絕、3 異聞零式、1 幻、1 滅。極 63、64、65、68 有 32 筆附候選首領與技能列，依序為名稱、作用基底、技能、秒數。極系列 589 個時間軸紀錄不能當絕對戰鬥秒數。普通版規則不外推。

flow 僅保存前後場景與獎勵數值欄位。37 場有非零通關經驗，41 場有非零通關金幣。FinalBossExp 與 InstanceClearExp 沒有自動加總，cutsceneRow 不保證是結算過場。需要獨立綁定通關事件與寶箱條件，再走現有的單次結算。

資料有異動才重算。從專案根目錄執行以下命令可比對索引，加上 --write 僅更新本目錄的 encounters.json。

```powershell
python -I -B -S -X utf8 work/codex/integration/encounter-bridge/audit.py
```
