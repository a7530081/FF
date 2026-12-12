# 任務目標計數與 R10 測例核對

在 1,258 個本機任務腳本中，1,249 個有可靜態核對的勾選分支。套用 [原勾選提案](../../objective-display/README.md)，再套本目錄的 additional-checks.patch，能辨識 5,449 個目標索引，比原提案增加 35 個任務、540 個索引。提案預設關閉，沿用同一個唯讀 checked 呼叫。原有的 4,909 個判斷逐筆相同。

| 原生回傳或計數欄位 | 分支數 |
|---|---:|
| 固定未勾選 | 1,249 |
| AL、AH | 3,753、256 |
| BL、BH | 69、103 |
| CL、CH | 4、13 |
| DH | 2 |

逐任務從 data/story/scenes 的來源欄定位本機原始腳本，驗證階段守衛、目標索引分派與計數門檻的指令。某一索引的動作無法辨識時，只有在原生指令清楚跳過整段時才繼續辨識後續索引。verification.json 的 newLocations 存新增目標的 SHA-256、函式與指令位置。計數欄交叉測試以 0 到 15 的每一數值作為目標欄，讓其他欄取相反值。

## 可採用的 R10 資料

modules/quests/data 的三份壓縮測例合計有 **158,052 筆**可對上本次支援的勾選分支，涉及 164 個新生任務。逐筆比對原始腳本 SHA-256、腳本讀取的計數名稱、值與回傳；一般組 126,399 筆、分開設定各欄的組別 19,446 筆、假設 SEQ_0 等於 0 的組別 12,207 筆。其餘目標、其他回呼及其他版本未計入。R10 的回呼輸入是測試情境。

12,207 筆同輸入可直接比較「SEQ_0 缺值」與「明設為 0」，其中 **8,812 筆改變結果**。例：arr_predicate_cases.jsonl.gz 與 arr_predicate_cases_seq_zero_candidate.jsonl.gz 各第 2 行，任務 65557、階段 0、目標 0、計數 1，兩組分別回傳已勾選與未勾選。後者的 field_profile_evidence 明列為推測。SEQ_0 在實際角色上的值仍 OPEN，宿主未確認時不可直接填入 0。任務結果寫入與實際目標介面仍待實機。

重跑方式為 `py -3 -B -X utf8 work/codex/expansion-handoff/r10-roundcheck/objective-counters/verify.py`。程式只讀取 R10 的 gzip 資料，在本目錄下的暫存副本依序套用兩份提案，並重建 verification.json。
