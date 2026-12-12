# R10 敵人資料與 2.x 任務戰鬥重號核對

四份壓縮檔的列號、欄位與本機 QuestBattle 表吻合，但沒有一筆生成連結驗證了台服當場生成或結果觸發。三組同號的六個任務仍 OPEN。69398 已能由本機 Lua 證明第 4 階段判斷 QuestBattle 結果種類，該分支未比較內容 ID。70058 的 5061 位於 InstanceContent，在 R10 這四份中均為零筆。

| QB | 任務 ID | 原生 QuestBattle.Quest | 常數／舊配置連結／型別提示 |
|---:|---|---:|---:|
| 13 | 66276、69398 | 854246 | 31／13／19 |
| 19 | 65797、65824 | 852184 | 9／8／9 |
| 50 | 65992、65993 | 852183 | 22／11／17 |
| 54 | 65627、65683 | 852182 | 8／6／7 |

每組兩個任務的原生繁中名稱各自相同，兩個任務的原生腳本 ID 各異。R10 四份資料沿用同一組 quest_ids；QuestBattle 的原始 owner 與這些任務皆不相等。四個同號的 InstanceContent 又分別對到澤梅爾要塞、靜語莊園、紫水宮及多瑪王城，不能依數字把它們派給這些任務。

另有一個真正反向引用值得區分。dossiers 第 50 行的 QuestBattle 49 本機確實回指 65824，但該任務定義的 QUESTBATTLE0 為 19。49 在另外三份 R10 資料均為零列，沒有證據以 49 取代 19。

## 各來源能證明的範圍

- dossiers 的實體號、EXD 頁名和位移、原始 owner、場景、時限、同步、非空參數及配置連結 ID 均可交叉核對。每列仍標記原版生成順序未驗證。
- constants 的 slot、symbol_raw_index、value_raw_index、名稱與值逐筆對照本機 EXD。這些證明資料列中的宣告。
- spawn_links 的 instance_id 可對回同 slot 原生值；關聯是同一舊版 Sapphire 配置的匹配。BNpcBase 列、BNpcName 名稱也吻合。38 筆的 current_TW_spawn_verified 全為 false。舊層名分別是 QB_GaiUsa308_001、QB_CLSGLA100_001、QB_CLSARC_100、QB_CLSCNJ_002。13 的層名呼應舊任務 66276 的 GaiUsa308 字首，69398 是 XxaUsa308；層名不足以確認新任務共用舊敵人、排程、座標或結果。
- typed_parameter_hints 的 slot、symbol、value 均對回原生常數，48 筆為 layout_instance 字面提示，另 4 筆 Action 目標列確實存在。R10 自己將它們標記為未證明執行期消費端。
- 70058 的本機原生結果分支匹配階段 6 與 InstanceContent 5061；雙向連到 CFC 867、區域 1052。R10 四個 QuestBattle 檔沒有補到其當場敵人、勝利事件或離場後進度。

執行 py -3 -B -X utf8 audit.py。以唯讀串流讀完四份 gzip（201、8835、1237、3169 列），逐筆比對並輸出 evidence.json 等價摘要。每組保留來源檔雜湊與首末行、本機反向值與解碼所得的 director 條件。全程沒有執行 R10 內容。