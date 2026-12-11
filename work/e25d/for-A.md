# E25-D → E25-A 請求與安裝紀錄（2026-12-09）

E25-D 是離線寫手：沒有啟動遊戲、前端或任何監聽，沒有改 work/original-client-run 的 Python、src/Reimagined.OriginalFront，也沒有跑 work/original-front-build.sh。以下全部是工程檢查，沒有一項在用戶端玩過。

## 0. 先說結論

- **playable.json 沒有改**（仍是 164 個，內容與安裝檔逐鍵相同；產生器重跑結果也相同）。新變成「資料完整」的 21 個任務全部需要前端還沒提供的能力（主要是 `event-enemies`），依 R0 不列入。
- 所以 `work/original-client-run/test_event_flow.py:863` 的 164 **不用改**（你已經從 123 改成 164）。
- 規則端多了 K1 規則與一個新 op；前端要接的東西在第 2 節（R9）。在你接好並把 `event-enemies` 加進 `event_flow.SUPPORTED_CAPABILITIES` 之前，請**不要**把 `event-enemies` 加進 `QuestCatalog.FrontServedCapabilities`（E25-B 第 0 節的技能鎖約束）。

## 1. 安裝的檔案（+08:00，全部原子寫入；前端目前不讀其中任何一個）

| 時間 | 檔案 | 內容 |
|---|---|---|
| 05:21:07 | data/original-client/quests/kill-bindings.json | **只追加**：`bindings` 98 → 177（新 79 列帶 `addedBy: "E25-D"`）、`counters` 追加 3 列（`addedBy: "E25-D"`）、頂層 `e25d` 說明。原本 98 列逐物件相同（已比對）。備份：work/e25d/out/backup/kill-bindings.before-e25d.json。注意：重跑 work/e25c/tools/kill_bindings.py 會蓋掉追加列，之後要再跑 work/e25d/tools/apply_kill_bindings.py 與 small_gaps_e25d.py。 |
| 05:21:07 | data/original-client/quests/kill-bindings-e25d.json | 新檔：E25-D 的 79 個綁定本身（含證據鏈、tier、留一驗證數字）。 |
| 05:21:08 | data/original-client/quests/spawn-groups-e25d.json | 新檔：任務出生群組 96 → 172 群（E25-C 的 spawn-groups-e25c.json 沒動）。含 65646 哥布林賭徒的「任務期間野外群組」（Mappy 觀測 6 點，T3）。 |
| 05:21:07 | data/original-client/quests/npc-placements-e25d.json | 新檔：E25-C 的 69 個配置 + 2 個只有 Level 列的 ENpc（`source: "level-row"`、`frontLoads: false`）。 |
| 05:21:09 | data/original-client/quests/{data-ready,definitions,playable-blocked,playable-before-after}-e25d.json | 新檔：E25-D 產生器輸出。data-ready 70 → 91（E25-C 的 -e25c 檔沒動，因為 E25-C 的檢查讀它）。 |
| 05:21:10 | data/original-client/quests/coverage-arr-e25d.json、evidence/quests/coverage-arr-e25d.md | 新檔：覆蓋前後比較。 |
| — | data/original-client/quests/playable.json | **沒有寫**。備份仍在 work/e25d/out/playable-before-e25d.json（安裝前的 164 個）。 |

## 2. R9：事件敵人（capability `event-enemies`；data-ready 裡 39 個任務需要）

### 2a. 規則端（已完成，Runs；src/Reimagined.Runs/ClientQuests.cs、RunService.Quests.cs）

- K1 規則 IC-E25D-K1-1（INFERRED，Sapphire 3.3 ManFst401 onBNpcKill 依 layout id 前進，reference）：步驟有事件敵人且**沒有** ENpc 目標時，群組（不同 Level 列）全部死亡、且同步驟的計數討伐都滿了，才前進。
- K2（另有對話目標）：只記錄擊殺，不會因擊殺前進（OPEN，這些任務仍被擋）。
- 事件敵人**只依 Level 列**計入。同名的野外怪被打倒時，`QuestKill(bnpcNameId)` 不會算進事件敵人；只會算進一般計數討伐。
- 新 API：
  - `runs.QuestEventEnemyKill(op, questId, levelRow, bnpcNameId)` → `QuestOutcome`（op 名 `event-enemy-kill`）。
    - 拒絕原因：`unknown-quest`、`not-active`、`not-an-event-enemy`（Level 列不在目前步驟）、`wrong-bnpcname`、`already-credited`。
    - bnpcNameId 傳 0 表示不檢查名稱。
  - `runs.QuestEventEnemies(op, questId)` → `List<QuestEventEnemyView(LevelRow, BNpcNameId, Name)>`：目前步驟還活著、要生成的成員。
- 存檔：用 E25-B 的 `Credited`（前進時清掉）。沒有事件敵人的存檔位元組不變（檢查 e25d_k1_…）。

### 2b. 請 A 在前端接的東西（QuestHost.cs 與 event_flow 都是你的檔案，我沒改）

1. **QuestHost 路由**：新增 `{"type":"quest-op","ctx":n,"op":"event-enemy-kill","questId":Q,"levelRow":L,"bnpcNameId":N}`。
   - 呼叫 `runs.QuestEventEnemyKill`，回 `quest-result`（accepted／reason／entry）。
   - accepted 時送 UpdateQuest，和 talk 一樣。
   - 可以順便加 `event-enemies`（查詢）op，回 `QuestEventEnemies` 的清單。
2. **生成**：資料在 data/original-client/quests/data-ready-e25d.json 每個任務的 `eventEnemyGroups[]`。
   - 每組的欄位：
     - `seq`
     - `kind`：K1，或「任務 Level 列放置的計數討伐」
     - `members[]`：levelRow、bnpcNameId、TC 名稱、bnpcBaseId、placement 座標／yaw／territory
     - `stepEobjTargets`
     - `todo`
     - `questionableSpawnType`（社群 T3 提示）
   - 出現／消失的序列：spawn-groups-e25d.json 的 `spawnAtSeq`／`despawnAtSeq`（Quest 表 listener，client-sheet）。
   - 觸發時機是 OPEN，我只能給提示：
     - `AfterInteraction`：調查步驟 EObj 後生成。
     - `AutoOnEnterArea`：進入範圍就生成。
     - `AfterItemUse`：使用任務道具後生成。
     - `OverworldEnemies`：野外常駐。
     - 沒有提示：建議序列一開始就生成。
3. **擊殺回報**：
   - K1 成員倒下時，送上面的 op。entity 要記得自己是哪個 Level 列生成的。
   - 「計數討伐」類（例如 65584 污濁的土元精、65917 北方兀鷲、65646 哥布林賭徒）走現有的 `quest-kill`（依 BNpcName 計數）就可以，只需要前端生成它們。
4. 兩邊做完後，在同一批把 `event-enemies` 加進 `event_flow.SUPPORTED_CAPABILITIES` 與 `QuestCatalog.FrontServedCapabilities`，然後重跑 `sh work/e25d/tools/run_e25d.sh`。
   - 產生器會依 R0 把只差這個能力的任務列入 playable.json。
   - 依目前資料，只差 event-enemies 的有 32 個（主線 21、職業 11），表在 evidence/quests/coverage-arr-e25d.md。

### 2c. 39 個任務／52 組（eventEnemyGroups 摘要；完整資料在 data-ready-e25d.json）

work/e25d/out/event-enemy-table.txt（每列：任務｜名稱｜需要的能力｜seq｜種類｜成員數｜名稱｜步驟 EObj｜Questionable 提示）。

## 3. R10：只有 Level 列的 ENpc（capability `event-npc`；新標籤，前端未提供）

npc-placements-e25d.json `source: "level-row"`。這兩個 ENpc 不在前端會讀的 npcs/<T>.json：
- 1002027 法法弗諾：territory 140，Level 列 2826866，[-255.229, 33.234, 407.295]。THM 65883 迫近之危 seq 4 的交付對象。
- 1006676 雅・修朵拉：territory 137，Level 列 4258769，[559.005, 20.722, 451.142]。主線 66391 的接任／交付 NPC。

這兩個任務目前另外還卡在 order-dp，所以 event-npc 現在不是唯一卡點。要做的話：依 Level 列生成該 ENpc，期間依 Quest listener 的序列窗（npc-placements-e25c.json `questConditional`）。

## 4. 需要實機確認／量測的（也列在 click-items.md）

- 討伐名稱（新綁定 79 個；T1 19 個、T3 60 個）：怪物在用戶端顯示的名稱要和 TC 表一致。先看各職業第一個卡點：
  - CNJ 65584 污濁的土元精（T1 日誌文字）
  - THM 65883 盤旋兀鷲（T1 日誌文字）
  - ROG 65646 哥布林賭徒（記錄原有綁定；位置是 Mappy 觀測）
- 仍無法唯一決定的（不綁定）：
  - GLA 65792 BNpcBase 1390：候選 908 蠻橫的保鑣、1178 疾風怒濤 法爾莫爾。
  - LNC 65583 BNpcBase 26：Garland 有 4 個名稱。
  - ACN 65991 BNpcBase 39：962 海岸蛞蝓／39 樹生蛞蝓，Sapphire 註解與區域互相矛盾。
  - 實機打一次看名牌最快。
- ROG 65768：日誌寫「擊敗了形跡可疑的農婦」，這是 ENpcResident 名稱，沒有同名 BNpcName。Garland 唯一配對是 3166 帝國陰影，但沒有綁定；用戶端實際顯示的名稱要實機確認。
- 任務戰鬥入口：65592、65975、66103 的第二場任務戰鬥（QB 55／10／34），Lua 入口場景落在 order-dp 互動；65612、65662、65886、70127 的入口場景不在任何已對照的互動（work/e25d/out/small-gaps.json）。
- E25-C 的 5 個已列任務（65598、65621、65659、65660、65752）的精修場景，靜態已經沒有可做的，仍要實機確認。

## R11 到達區域（66728 seq 2，非 K1）

- 這一步是 enter-area，只有 Level 列 4502966（Type 51，半徑 202），沒有 EObj id。
- `QuestRules.Interact` 需要 EObj id，所以規則走查停在這裡。
- 和 67636 的 investigate 是同一類問題。
- 需要「到達區域」的規則與前端 R2。目前狀態 OPEN，E25-D 沒有改。
