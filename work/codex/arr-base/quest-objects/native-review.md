# B4 原生資料複查

144 個任務的 661 筆目標中，有 220 筆列出 Level，涉及 93 個任務、174 個不同 Level。逐筆重讀本機台服 Quest、Level 表，220 筆均同時符合兩個條件：任務的同一完成序列 ToDo 明列這個 Level；Level 的 Type=45、Object 及 Territory 與目標相符。前端 NPC 目錄另有 179 筆同區、同 base、同實例 ID；另 41 筆雖有原生 Level，本區前端目錄沒有同 base 的候選。剩餘 441 筆沒有填 Level，不能用第一個同名或同型實例補值。這些數字按目標列計算；不等於獨立物件數。

## 65913 的四個蘑菇

Quest[65913].TodoParams[0].ToDoLocation[0..3] 恰為以下四列，[4..7] 皆為 0，ToDoCompleteSeq=1、ToDoQty=4、CountableNum=255。四個物件的前端實例可逐一對上 `data/original-client/npcs/148.json`，沒有任何交叉配對需要猜測。任務定義這一階段的計數器為 UI8AL、上限 4。

| 原生 define | EObj base | Level／前端實例 | 原生座標 X、Y、Z | SEQ 命名的 NO、OK 場景 |
|---|---:|---:|---|---|
| EOBJECT0 | 2000748 | 3800559 | −189.227、30.442、−98.833 | 99、100 |
| EOBJECT1 | 2000749 | 3800562 | −164.081、23.030、−86.162 | 97、98 |
| EOBJECT2 | 2000750 | 3800569 | −151.234、14.383、−73.007 | 95、96 |
| EOBJECT3 | 2000751 | 3800617 | −169.299、18.604、−72.128 | 93、94 |

四對容許的身分組合已由 Quest、Level 和前端三方核定。例如回報 base 2000748 配 3800562 時，Level 明確屬於 2000749，必須拒絕。這四筆不能推出所有區域都是 Level 等於前端實例。對 41 筆缺前端擺放或 441 筆缺 Level，亦不能把「尚未配到」改成「已證實錯配」。

## 可排除的讀條誤配

`quests.json[].questActionCandidates` 是候選聯集。其中 65913 與 65915 各有八個 `SEQ_*_EVENTACTIONNO/OK` 符號，共 16 筆。逐一核對 `data/story/scenes/{65913,65915}.json` 的 defines 與 scenes：16 個符號都被解碼為 `kind=sequence`，數值各對到該任務的場景號，對應的 handler 均只有空參數 return。故應從「可據以採用 CastTime 的證據」剔除這 16 筆。雖然同號 EventAction 表列可能存在，數字巧合不足以把它的 CastTime 配給這個物件。原始檔與既有候選表此次均維持原樣。

65913 另有 `EVENT_ACTION_SEARCH=1`，既有 EventAction 對照的 CastTime 表值為 2。這能提出搜尋動作候選，但仍未綁定每個物件的起始時刻、時間單位、完成或取消通知。一般場景 1–4 與上述場景 93–100 也都只有 return。NO／OK 命名指出值得量測的結果分支，並未提供伺服器何時應選該分支或何時增加 UI8AL 的證據。

實機應分開記錄一個物件的起始、取消、重試、完整成功，再測四個不同物件。每次留 actor base／實例、場景號、讀條起訖、返回內容、UI8AL 前後值及下一個 seq。只有相同目標成功後再次互動，才能核對重複完成是否被拒。這輪沒有實機樣本。

核對入口為 `tools/job_audit/local_excel.py:39` 的 read_sheet，僅讀指定 Quest 行、ToDo 欄與 174 個 Level。Quest 欄名採 R10 的 `legacy/r6/catalog/schema/Quest.json`，先核對本機 Quest.exh 的 SHA256，再逐欄核對原生 offset 與 type。序列、座標與前端實例另以 `work/quest-data/cache/records.json`、`data/original-client/npcs/<territory>.json` 和本層 `quests.json` 交叉比對。
