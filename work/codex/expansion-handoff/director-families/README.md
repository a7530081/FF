# QUESTBATTLE 常數與導演結果

1,258 個任務中，151 個任務共宣告 155 個 `QUESTBATTLE#`。其中 **33 個的原生結果條件明確要求 InstanceContent**。當任務、階段、導演家族及內容 ID 均吻合時，獨立提案可識別這些結果；不會發放獎勵、寫入階段或啟動副本。正式主線與實機尚待接手者驗證。

| 任務範圍 | 任務數 | InstanceContent 三重條件 | QuestBattle 回指本任務 | 僅證明 QuestBattle 家族 | 兩表同號待定 |
|---|---:|---:|---:|---:|---:|
| 新生 | 521 | 3 | 93 | 1 | 6 |
| 蒼天主線 | 138 | 3 | 10 | 0 | 0 |
| 紅蓮主線 | 162 | 7 | 8 | 0 | 0 |
| 漆黑主線 | 157 | 7 | 4 | 0 | 0 |
| 曉月主線 | 155 | 8 | 0 | 0 | 0 |
| 黃金主線至 7.3 | 125 | 5 | 0 | 0 | 0 |
| 合計 | 1,258 | 33 | 115 | 1 | 6 |

## 哪些條件已確認

* 逐列讀取本機 Quest 欄 50–99 的指令及 100–149 的值，與任務自己的已解碼場景來源核對。原生 IsAcceptDirectorResult 由 CLOSURE／SETTABLE 找到，不執行遊戲腳本。對 33 筆可用規則，逐指令核對 GetQuestSequence、SEQ 比較、導演參數比較、第一個可變參數與 QUESTBATTLE 常數的比較、失敗返回 false 與成功返回 true；階段數字再查 QuestSystemDefine。詳細 SHA-256、原生資源路徑、函式及零起算指令 PC 在 evidence.json。
* 33 筆均同時滿足 InstanceContent 欄 8 指向該 CFC，以及 CFC 欄 2 為 1、欄 3 回指原內容，且反查唯一。bindings.json 列出每筆任務、階段、內容及 CFC。新生的三組為 70057／階段 3／5060、70058／階段 6／5061、70127／階段 1／5063。70058 回指 CFC 867。本提案只識別該族的結果條件，兩份補丁若整合到同一入口，應共用單一判斷。
* 101 筆在 QuestBattle 和 InstanceContent 均有同號列。115 筆的 QuestBattle 欄 0 直接回指本任務，其中 35 筆有 IsAcceptDirectorResult 的家族／階段條件，80 筆沒有可用的該條件。家族條件沒比較內容 ID，故這些資料不會生成接受指定 ID 的規則。原生成功返回只證明該回呼接受這個結果，實際結算及任務寫入仍待實機。
* 69398 的第 4 階段檢查 QuestBattle 家族，其 QUESTBATTLE0=13 的 QuestBattle 列卻回指 854246。其餘六個缺少結果 hook，兩表均有同號列且 QuestBattle 未回指本任務。54 對應任務 65627、65683；19 對應 65797、65824；50 對應 65992、65993。六份場景投影均有 YesNoQuestBattle 問句，只能證明使用該常數詢問入場。
* 所有家族 ID 使用腳本的符號名。數值封包、傳輸解碼、自然勝負、角色狀態與進出區均未測。範圍是 521 份新生交付清單及之後五版 737 個明列的主線任務。

## 重跑

從專案根目錄執行下列命令。驗證器在本層暫存獨立副本套用 director-families.patch，預設關閉，33 個正例及 165 個反例檢查任務、階段、家族、內容和開關，再核對剩餘 122 筆均未進入此表。

```powershell
py -3 -B -X utf8 work/codex/expansion-handoff/director-families/verify.py
```
