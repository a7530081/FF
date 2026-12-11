# 任務限定 NPC

兩個任務共涉及兩個只有 Level 資料的 NPC。65883 的第 4 階段需在區域 140 向 1002027 交付，Level 2826866。66391 在區域 137 接取和回報均找 1006676，Level 4258769。兩人的本區前端 NPC 檔都沒有同名基底的實例。

Quest 監聽列只給出 65883 第 6 列的 4／3 和 66391 第 44 列的 255／3。若直接當成含首尾的數值區間，兩列都不成立；若直接做常駐生成，會忽略任務進度並可能和客戶端放置的實例重複。現有生成器 work/e25d/tools/build_playable_e25d.py 的 level_row_only 將兩者列為能力缺口。work/original-client-run/event_flow.py 的 NpcTable 使用本區 NPC 表，spawn_batch 以該表決定可生成項目；規則端還要認得同一 NPC 和目前階段才能交談或交付。

維持 OPEN。未加入生成、消失或永久可見的預設規則。逐項結果見 audit.json；audit.py 接受獨立副本路徑，重新對照定義、區域前端資料與監聽列。

## 台服原生 Quest 欄位重驗

只讀兩個 Quest row，按現有 10-kill-binding/native-levels.py 第 36–46 行的讀法核對原始欄位。輸入為本機素材提取/named_tables/exd/Quest.exh，SHA-256 為 bda1e52b1ef2d0cd85f49da645a9cb5e0fc9fd6dfab1e625b7f8db41d7d74923，由 tools/job_audit/local_excel.py 讀表。R10 的 legacy/r6/catalog/schema/Quest.json 僅提供欄名映射：比較 header_sha256，按各欄 original_index 取 sourceColumn，逐欄核對 physical offset 與 type 相等後才讀值。可重現時取 QuestListenerParams[6]／[44] 前綴的全部欄位，分別限定 row_ids={65883}／{66391}。本機 tools/territory/npcs/schemas_expanded/Quest.yml 第 102–119 行可核對欄名。既有匯出 work/quest-data/build_quest_steps.py 第 202–215 行未含這組布林。

| Quest／槽位／Listener | ActorSpawnSeq／ActorDespawnSeq | ConditionOperator | VisibleBool | ConditionBool | ItemBool／AnnounceBool／BehaviorBool／AcceptBool／QualifiedBool／CanTargetBool |
|---|---|---:|---|---|---|
| 65883／6／1002027 | 4／3 | 3 | false | false | 全 false |
| 66391／44／1006676 | 255／3 | 3 | true | true | 全 false |

兩列的 ConditionType、ConditionValue、Behavior 均為 0，QuestUInt8A 均為 1。可實作的離線改進是匯出並保留這些原始欄位供核對。取值本身仍未解釋陳述的正反、跨階區間或 client/server 誰負責放置，因此欠缺授權生成、移除實例及設定可選取狀態的依據。
