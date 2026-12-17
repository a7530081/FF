# 66750 海霧村的碧海屋

**首入路線已有離線證據。任務仍為 OPEN。** 從拉諾西亞低地步行進海霧村可先於 66750 完成。船夫走另一條路，要求已完成 66750。原任務表仍為 `closed / STEPS-NOT-TYPED`，沒有可註冊的步驟。這份檢查只比對資料，不寫入任務進度或授予資格。

## 接取與報酬

- [現行官方任務資料庫](https://na.finalfantasyxiv.com/lodestone/playguide/db/quest/ea31dd080c0/)列出所有職業 5 級，未列前置任務、陣營或起始職業限制。可在拉諾西亞低地 X31.6、Y20.2 接取，報酬為 175 經驗與 132 Gil。[早期 2.1 更新說明](https://na.finalfantasyxiv.com/lodestone/topics/detail/03843d6bf7ba69adc37d7955ff7af43f3c43828a)內兩處等級相互矛盾，採用現行資料和本機表一致的 5 級。
- `data/original-client/quests/e27-side-lanoscea/66750.json` 的職業分類為 1，前置陣列空白，經驗係數為 50，175 是這份本機檔案的推算值。`data/original-client/items/quest-rewards.json` 對到接取者 1002579、分類 1、132 Gil，無固定或可選道具。這些數字尚未與本機實際領獎核對。
- `data/original-client/catalogue/job-quests.json` 的職業鏈、入會、職業和特職解鎖欄沒有這一筆。`quests/playable.json`、`quests/unlocks.json` 和兩份 `quests/e27-gap-unlock-*/register.json` 也沒有可接的 66750。雖然 `quests/quest-vars.json` 的 `inputs` 有相符的檔案雜湊，實際 `quests` 沒有 66750 的變數定義。以上省略的路徑前綴為 `data/original-client/`。

## 最短驗收路線

[公開任務攻略](https://ffxiv.consolegameswiki.com/wiki/Where_the_Heart_Is_%28Mist%29)把順序列為先與魯堅隆納交談，進村後找黑渦團兵卒，再回報阿科特庫恩。下表把該順序與本機 NPC、場景和既有步行驗證交叉比對。場景號為演出編號，主機實際任務進度仍待確認。

| 站 | 本機可核對的對象 | 建議觀察 |
| --- | --- | --- |
| 接取 | 135 阿科特庫恩，原型 1002579、實例 3882427，兼接取及交件 | 場景 0 拒絕應停下。確認後檢查場景 1 的接受與主機首次建立進度。 |
| 入口 | 135 魯堅隆納，1005529、4505904 | 場景 2 後記錄是否到達 `SEQ_2`。場景 4 是同人重談候選。 |
| 首入 | 135 出口 4387469 → 339 落點 4323020 | 等主機確認換區，觀察區域事件和場景 3 的過場 414 何時觸發、何時結束。禁止用船或直接改區替代首入。 |
| 村內 | 339 黑渦團兵卒，1005881、4575561 | 場景 5 後核對是否已到交件階段。場景 7 是同人重談候選。 |
| 回報 | 339 出口 4323017 → 135 落點 4374794，再找 3882427 | 場景 6 的 `QuestReward` 成功後才有 `QuestCompleted`、解鎖圖 159 和訊息 3706。比對完成集合、金錢與經驗變動，取消不應結算，重送不應重複給付。 |
| 渡輪 | 129 雷雷納斯，1000868、2470161，Warp 131160 → 339 碼頭 4664433 | 正常完成前拒絕，完成後由 129 核對船夫和距離，費用為零。資格不包含購地或房屋內部。 |

地點以 `data/original-client/npcs/{135,339,129}.json` 的 `enpcBaseId`、`instanceId`、`levelRow` 和 `handlers` 比對。入口與村內兩位 NPC 的生成均受 66750 控制，只有靜態位置仍不足以證明角色會看到他們。區線依 `data/original-client/travel/zone-lines.json` 和[離線步行重播](../mist-landing/README.md)，只用實際區域 339。136 是共用同一地形的另一個編號。

## 可排除與仍需核對的分支

`data/story/scenes/66750.json` 的 `hooks.IsAcceptEvent` 和 `hooks.IsAnnounce` 兩者要一起讀。

| 階段 | 可接受事件 | 會提示 | 不會提示 |
| --- | --- | --- | --- |
| `SEQ_2` | 區域類型事件、ACTOR1 | 區域類型事件 | 魯堅隆納 |
| `SEQ_FINISH` | ACTOR0、ACTOR2 | 阿科特庫恩 | 黑渦團兵卒 |

- 場景 2 和 4 共享 `ROEGANLONA` 及同一系統提示鍵。場景 5 和 7 共享 `SHGUIDE`。這支持將 4、7 列為重談候選，**不能由提示旗標推導任務已推進**。入口與村內對話的 `speakerKey` 可比對，部分 `speakerUnresolved` 尚無直接資料連結。
- `GetTodoArgs` 的四個目標都讀取 `UI8AL`，未提供主機應寫什麼值。不可假設從 0 逐步加一，也不能把 `SEQ_FINISH` 直接等同某個未驗證的數字。
- 場景 3 只證明存在過場 414 的呼叫。首入的事件來源、開始與結束回傳、重登或略過時的進度仍須核對。對照 `QuestHost.cs` 的 `room-arrival` 白名單尚無 66750。現有 `OnSylphArrival` 僅可借鑑由主機觀察到達的方式。
- `data/territories/travel-index.json`、`data/original-client/travel/warps.json` 與船夫的 Warp 處理器均指向條件 25 和已完成 66750。早期索引的 `destServed=false` 記錄建表時狀態，目前可經 `RegisterMistFerry` 另外登錄。由 `src/Reimagined.OriginalFront/Program.cs` 的 `RoomWarpNow` 讀取完成集合，`E27/HousingHost.cs` 核對船夫和資格。`HousingChecks` 使用合成完成集合，不能據此認定任務已自然完成。

## 唯讀檢查及後續接口

從專案根目錄以 PowerShell 7.2 以上執行。第一行核對靜態表，第二行再檢查指定的離線往返結果，並將候選路線輸出到標準輸出。

```powershell
& ./work/codex/integration/mist-unlock/check.ps1
& ./work/codex/integration/mist-unlock/check.ps1 -LandingRun 929b315b84034b3b9f75959512eb3122 -AsJson
```

2026-12-17 靜態比對通過 63 項，指定 ServerV2 或預設版 `9a955393d8f347d1827edcb39fb822d8` 的往返結果時各通過 68 項。只讀指定結果的 `result.json`。若日後正式註冊任務，本檢查預期的未開放狀態應隨新證據更新。

`-AsJson` 回傳 `mist-unlock-evidence/1`，欄位 `actors`、`proposedObservations`、`eventFlags` 和 `repeatCandidates` 可交給後續隔離測試。建議在同一場保留每站的前後任務階段、區域、NPC 原型與實例、觸發區或落點、實際場景序列、成功或取消、UI8AL、完成旗標與報酬差額。主機可依 `QuestHost` 的接取、交談、完成流程及 `RunService.Quests.cs` 的 `QuestCompleteCore` 核對一次性結算。測試授予指令也能寫入完成集合，驗收應排除此途徑。檢查不啟動服務，亦不把候選路線登錄成可玩任務。
