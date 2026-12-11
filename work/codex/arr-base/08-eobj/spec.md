# 08 互動物件與誤分類的對話

**本層交付**　修正召喚士任務 67636「亞拉戈的遺物」第 1 步。它其實要求與 NPC 拉姆布魯斯對話；原始分類器把地名「聖寇伊納克調查地」中的「調查」解讀為動作，擋住既有對話流程。修正後清單仍有 187 筆，通過能力篩選的候選從 170 增至 171。67636 是等級 50 的召喚士職業任務，依然要求同時完成 65964 與未列入可玩清單的 66632。三城主線連續長度維持 1／1／0；全域 eobj-interact 能力仍關閉。

基準 `c62ae1760c82ea606bfab278c74213632d634958` 加 05–07。路線圖原先的 144 筆 EObj 分類中，6 筆只缺這項，138 筆另有缺口。已列的 7 筆中，只有 67636 可透過更正資料解除此能力閘門，其餘 6 筆同時需要 quest-battle。67636 從這個缺口移除後為 143 筆。其他任務的物件、進度資料與先前 QB35 的修補均保留。

## 67636 的原版資料與程式接點

| seq | 目標、場景與核對方式 |
|---|---|
|0|雅・蜜朵拉 1006756，區域 133、實例 4254780。場景 0 的 QuestOffer 後接場景 1 的 QuestAccepted。|
|1|拉姆布魯斯 1006725，區域 156、實例 4272588、Level 類型 8。單一 ToDo 明寫與他對話，targetEobj 空白。原生 ACTOR1=1006725，IsAcceptEvent 依 seq1、ACTOR1 與 UI8AL 決定互動。場景 2 含拉姆布魯斯與雅・蜜朵拉的對話並正常返回；完成互動配對為 order-exact。|
|2|雅・蜜朵拉 1014018，區域 156、實例 5899305，場景 5，完成互動配對為 join。此版本 spawn policy 為 quest-gated。|
|255|回到區域 133 的 1006756。場景 8 有 QuestReward；只在接受獎勵時走 QuestCompleted。|

資料位置為 `data/original-client/quests/playable.json` 的 questId=67636、`data/original-client/quests/scenes/67636.json:127`、172、175、366、371、563、569，以及 `data/story/scenes/67636.json:1` 的 defines／hooks／scenes。三個實例在 `data/original-client/npcs/133.json`、`156.json` 的 npcs[] 都帶有 67636 handler。半途中兩個 seq 的 scenes[] 需採用 `OF_SCENES_NEW=1` 從 interactions[] 解析完成場景；前端與規則端接原有 talk 路徑。

## 資料重建與範圍

- `work/quest-data/build_quest_steps.py:279` 對整句搜尋「調查」等字。直接全域改此規則還會影響 66630 與 66632 等任務；本層使用已版控的 `work/e25d/tools/build_playable_e25d.py` 校正唯一已核對的列，依任務、步驟、目標 NPC、Level、ToDo 及場景 2 完成互動作判定。保留舊條目的 R0 合併也攜入同一項修正。
- 在隔離副本內，對同一批輸入分別執行原版及修正後生成器：`python -B work/e25d/tools/build_playable_e25d.py <全新輸出資料夾>`。本機兩份必要輸入為 `work/quest-data/cache/records.json` 和 `work/e25d/out/playable-before-e25d.json`；本輪同時提供原有可選的 community spawn 提示以維持兩次輸入一致。雜湊記在 `data-evidence.json`。
- 六份生成輸出中，definitions、playable 都只變更 67636：seq1 類型改為 talk，移除這個對話用不到的 areaRows 和 eobj-interact。另有未安裝的 rules-ready 診斷清單由 85 減為 84，唯一差異也是 67636。其他三份生成結果逐欄相同。安裝檔採用舊列比對、單列置換：definitions 518 筆與 playable 187 筆的其他任務、檔頭與順序逐一驗證相同，兩個檔案保持純 CRLF。
- 安裝資料與從舊 R0 基準重建的全檔可能包含歷次獨立修改；直接用整份輸出覆蓋會遺失這些內容。以此次修補檔或同等的單列比對程序重現。

## 真正的物件任務

**65913「蒼月茸的威脅」**　任務表與區域 148 的 LGB 放置資料能逐一配對。四個蘑菇的 base ID 是 2000748、2000749、2000750、2000751，實例依次為 3800559、3800562、3800569、3800617。`data/story/msq/quests/65913.json:419` 起的原生常數給出每個物件的場景 1、2、3、4，成功分支 100、98、96、94，拒絕分支 99、97、95、93。EventAction 1 的 CastTime 原值為 2，單位及原版執行時機未測。這十二個場景的解碼內容均只有 return，單憑點擊或空返回無法知道讀條是否完成。此步要清除四個不同蘑菇，UI8AL 的上限為 4。

**65799 第 2 步**　目標 2001434 只有一個已列的 Level 3983423，但同一階段有兩個不同 ToDo：收集情報（qty 4/UI8AL）與尋找證據（qty 1/UI8BH）。既有 loader 取最大 qty，先前規則在缺實例時容許同一 base 重複計數。這份資料不能支持連點單一物件四次。重複成功回報、取消後重試、同 base 的不同合法放置三種情況需分開核對。

前端通用物件生成見 `work/original-client-run/event_flow.py:499`，需要啟用物件生成且存在進行中任務；原版任務互動規則見 `src/Reimagined.Runs/ClientQuests.cs:317`。沙斯塔夏的專用物件／導演路徑有不同 handler 與物件池，不能據此推定野外任務物件的讀條與成功回報。此層可驗證的互動防護以同層修補與測試紀錄為準；真實 EObj 任務未因 NPC 資料修正而開放。
