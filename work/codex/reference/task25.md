# R10 對任務 25 有用的資料

六個版本的任務、顯示用獎勵、住宅提示和地圖事件都有可回查的 R10 資料。已用台服本機表、原始任務腳本和正式載入器逐層重核。R10 有 4,260 個任務的 28,638 個路線步驟，979 個具名任務沒有步驟。5,239 筆的伺服器進度驗證欄皆為 false，13 個有副本驗收列的場次也都記錄零次實機通關。[路線覆蓋、缺項及驗收行號](task25-route-coverage/STATUS.md)

所有路徑以 `FFXIV_TW73_R10_2026-12-10` 為根目錄。

| 優先使用的 R10 相對路徑 | 這輪得到的結果 | 證據所及 |
|---|---|---|
| `modules/quests/data/quest_script_bindings.jsonl.gz`、同目錄 `quest_callback_contracts.jsonl.gz`、`modules/quest_dispatch/data/native_custom_todo_cases.jsonl.gz` | 用本機任務腳本核實函式註冊、指令數及指令雜湊。3,828 個補冊中，3,761 個有直接勾選回呼，13,066 個原生目標可重播勾選。另有 40 個自訂顯示可對回工作值樣本。[13,066 個目標的整合重播](../expansion-handoff/optional-objective-catalog/STATUS.md)・[勾選依據](../expansion-handoff/optional-objective-checks/STATUS.md)・[自訂回值](../expansion-handoff/optional-custom-objectives/STATUS.md) | 勾選與顯示只讀受信任的同角色狀態。67 個補冊任務無直接回呼及已列出的目標，繼承行為 OPEN。 |
| `modules/quest_execution/data/quest_runtime_catalog.jsonl.gz`、`native_fixed_reward_cases.jsonl.gz`、`reward_support_tables.json`（後兩個同目錄） | 5,239 個具名任務對上五類固定獎勵，4,018 個可選槽通過正例。[統一預覽與異常槽](../expansion-handoff/full-named-rewards/STATUS.md) | 14 個槽有空欄或矛盾。94 個任務依職業選子列，30 個莫古利族任務依友好度顯示 1–3 枚。可重播同一角色狀態下的顯示，實際發放及扣料 OPEN。 |
| `modules/quest_execution/data/native_exp_cases.jsonl.gz` | 4,382 個任務有 13,146 個基礎經驗樣本，逐筆覆核台服資料與運算分支。[經驗規則](../expansion-handoff/full-named-experience/STATUS.md) | 857 個零因子任務沒有樣本。動態等級及部族聲望只採已核的組合。 |
| `modules/quest_execution/data/quest_progress_execution.jsonl.gz` | 65 個任務、78 個階段的地圖判斷能對回本機腳本。62 個階段在 R10 路線沒有步驟。70058 第 4523 行保留監聽列，第 3、5 段均指 1053 但有不同標點，第 7 段指 212。[原生指令、列號與擺位](../expansion-handoff/territory-callbacks/STATUS.md) | 此處只證實回呼何時受理。70058 的 6→7→255 及領獎仍缺原版同角色、同場次紀錄。 |
| `legacy/r6/catalog/data/rows/housingfurniture.jsonl.gz` | 189 個室內傢俱有特殊撤除及取回提示。例如第 366 行的水族箱對回 HousingFurniture 196973、Item 15775、提示 6／13。[住宅警示](../systems/housing/removal-warnings/STATUS.md) | 已驗 378 種操作對應；正式內容物及背包交易待測。 |
| `legacy/r6/catalog/data/rows/chocoboraceitem_tc.jsonl.gz`、同目錄的 `chocoboraceability_tc.jsonl.gz` | 治療劑的 10% 與三階能力的 50%、65%、80% 對回原生值。[離線正反例](../systems/gold-saucer/r10-racing/STATUS.md) | 個別加成與道具疊用的取整、溢補和入帳時機 OPEN。 |

**交給 Claude Code 的入口。** [全版具名目錄與重跑方式](../expansion-handoff/full-named-catalog/STATUS.md) 已在同一個正式載入器通過 5,239 個唯一 ID。使用台服 Quest 查母集合，保留原有 187 份定義和 16 組別名。3,828 個補冊任務預設停用，其中 9,017 個未驗中間階段拒絕普通互動。黃金 359 個補冊的首次開放小版本無法從原生資料片欄判定。

**兩站任務的實際卡點。** 38 個蒼天候選中，67279 的原生場景明確要求交付任務物品 2001806 一封，仍缺核銷證據。67747 的正式離線規則可從接取自然到階段 255，但收件人互動未唯一綁到交件場景 2。單獨重播肯定回覆可支付 1,071 Gil，不能據此宣告通關。[情書交付](../hw-base/maple-letter/STATUS.md)・[場景選擇與 38 個候選](../hw-base/optional-talk-route/STATUS.md)

## 先前 1,258 個任務與系統的核對

| R10 相對路徑 | 已在本機核對的用途 | 缺口 |
|---|---|---|
| modules/quests/data/arr_predicate_cases*.jsonl.gz | 三組情境有 158,052 筆可和本機勾選分支逐筆對上。另由原生腳本把有回呼的 1,249 個任務共 5,480 個目標的勾選與雙顯示參數分別核實。[情境比對](../expansion-handoff/r10-roundcheck/objective-counters/README.md)・[最後 31 個勾選條件](../expansion-handoff/objective-items/README.md) | 提供相同輸入、只變更 SEQ_0 的 12,207 筆中，8,812 筆結果改變。當前角色的 SEQ_0 仍須宿主確認；其餘 [9 個行會入門任務](../expansion-handoff/objective-guilds/README.md) 已核實只有對話場景且無目標槽。 |
| modules/quests/data/route_steps.jsonl.gz、modules/quest_execution/data/quest_progress_execution.jsonl.gz | 33 場單人劇情的起點均對回同任務、同階段的監聽列與本機擺位，29 個 NPC、4 個物件。例：70058 階段 6 在區域 1053 互動，Level 9164247，目的地為 CFC 867、區域 1052。[入口與擺位](../expansion-handoff/r10-roundcheck/waypoints/README.md)・[同場重播](../expansion-handoff/solo-registration/README.md)・[阻止 30 個入口提早推進](../expansion-handoff/solo-entry-progress/README.md) | 路線缺少 70058 的階段 3、5、7；結果回呼辨識 InstanceContent 5061，仍缺能把勝敗與任務推進串在一起的同場紀錄。 |
| legacy/r6/catalog/data/rows/contentfindercondition_tc.jsonl.gz、instancecontent.jsonl.gz；modules/duties/data/required_cfc_evidence.jsonl.gz | 95 場必要副本及討伐戰核對了副本區域、正反向內容 ID、時限及兩個 Gil 欄。驗收檔第 4 行是沙斯塔夏，39 個路線步驟，實機通關欄為 0。[逐場數值與來源列](../expansion-handoff/r10-roundcheck/duty-terms/verified.json) | 此驗收表只涵蓋 13 場，13 場實機通關數均為 0，另 82 場無列。58、61、830 首次出生點仍需要有效實例和位置。 |
| modules/quest_execution/data/native_fixed_reward_cases.jsonl.gz | 1,258 個任務的固定物品與 R10 顯示結果對照；另由台服表核對 1,722 個選擇槽，含 441 個高品質與 338 個染色欄。[原生獎勵核對](../expansion-handoff/quest-reward-items/README.md)・[正式目錄 1,258 筆全數比對](../expansion-handoff/reward-catalog/README.md) | 4 筆欄位矛盾，正式模型缺少品質與染色。實際交付待驗。 |
| modules/quest_execution/data/native_exp_cases.jsonl.gz | 1,179 個任務的 3,537 組固定經驗算例對回台服 Quest 與 ParamGrow。正式舊公式有 590 個任務和資料不同，70058 的基礎值為 2,340 EXP。[逐版重算](../expansion-handoff/quest-experience/README.md) | 尚缺動態加成、滿級換 Gil 與當場寫入的證據。 |
| modules/quest_execution/data/class_job_categories.json | 206 個分類在 42 個職業上的成員與本機表相同。分類 142 允許 30 職；完整新生投影配合五版資料，818 個新增任務逐職驗證，舊流程會誤准的 9,816 組都由提案拒絕。[資格整合重播](../expansion-handoff/story-eligibility-combined/README.md) | 職業符合後仍須通過等級、前置、原始職業限制等既有條件。離線受理沒有證實原版畫面與任務發獎。 |
| world_views/flight_current_conditions.jsonl.gz | 303 個條件逐列對回本機；五個資料片使用 302 個，含 150 個任務條件、152 個野外風脈。野外每點的 EObj、Level 與座標另由台服資料確認。[分區玩家清單](../expansion-handoff/flight-currents/area-guide.md) | 原版角色調和、起飛與重登保存需實機。其餘 1 列是新生組 19。本機 1,234 個區域反查確認 70058 涵蓋 [17 個新生野外區](../expansion-handoff/arr-flight/README.md)，坐騎條件另指 66060。 |
| legacy/r6/catalog/schema/、legacy/r6/catalog/data/rows/；world_views/gold_saucer_*.jsonl.gz | 300 個土地初始價及搬遷退款相關台服文字核對一致；空軍四種基本分與幻卡同類規則亦對得上。[逐項證據](../expansion-handoff/r10-roundcheck/systems/README.md) | 住宅遇小數 Gil 的取整、空軍正式 MGP 獎勵級距、幻卡落卡與翻牌先後仍待實機。 |

原版實機交接以 70058 同一場次優先，記錄來源互動、詢問與回答、實際抵達的場次、可區分勝敗的事件、離場後任務階段。建置識別與開關也要能對到同一場；既有的 R10 路線和合成測例無法補上這些欄位。[場次與結果證據](../expansion-handoff/solo-outcomes/README.md)
