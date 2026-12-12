# R10 對任務 25 有用的資料

R10 中最能節省時間的是帶任務 ID、來源列號與可重現輸入的資料檔。[1,258 筆整合目錄與單指令重播](../expansion-handoff/combined-quest-catalog/README.md) 已可供 Claude Code 檢查。以下路徑以 FFXIV_TW73_R10_2026-12-10 為根目錄。核對時只讀資料，以本機台服原生表、任務腳本或正式服務的離線重播決定可採用範圍。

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
