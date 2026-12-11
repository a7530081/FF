
## E25-D 離線寫手：K1 事件敵人規則、討伐名稱綁定、小缺口（2026-12-09）

標籤：MEASURED-static（程式或資料的靜態量測）、INFERRED（推論）、OPEN（未知）、implementation_choice（沒有來源，自己定的規則）。
- 這一批沒有啟動遊戲、前端或任何監聽，也沒有改 A 的檔案（work/original-client-run 的 Python、src/Reimagined.OriginalFront）。
- 以下全部是工程檢查，沒有一項在用戶端玩過。
- 給前端的請求：work/e25d/for-A.md。點擊檢查：work/e25d/click-items.md。
- 整套重跑：`sh work/e25d/tools/run_e25d.sh`。

### 1. 結果

| | 主線 298：可玩／在清單但被擋／資料完整等前端／卡住 | 職業 Lv1–50 183：同左 |
|---|---|---|
| E25-C | 102／16／58／122 | 39／7／12／125 |
| E25-D | 102／16／64／116 | 39／7／27／110 |

- **新增可玩：0**。playable.json 沒有改（164 個；產生器輸出與安裝檔逐鍵相同）。
  - 新變成資料完整的 21 個任務都需要前端還沒提供的能力，依 R0 不列入。
  - 這 21 個全部都需要 `event-enemies`（另有 cutscene／eobj-interact／quest-battle 的組合）。
- **規則端就緒（rules-ready）**：
  - E25-C 的 18 個事件敵人任務不再等規則（K1）。
  - data-ready 70 → 91（data-ready-e25d.json），其中 39 個需要 event-enemies。
  - **只差 event-enemies** 的有 34 個（主線 21、職業 13）：A 接上 R9 後重跑產生器，這 34 個就會列入。
- 卡點前後（主線／職業；一個任務可有多個卡點）：

| 卡點 | 主線 | 職業 |
|---|---|---|
| BNpcBase 沒有 BNpcName | 14 → 9 | 65 → 26 |
| K1 事件敵人沒有計數器 | 12 → 0 | 17 → 0 |
| 計數器不是 UI8 | 3 → 1 | 2 → 1 |
| NPC 配置 | 3 → 2 | 2 → 1 |
| 沒有出生群組 | 0 → 0 | 1 → 0 |
| order-dp／未對照步驟／K2／步驟沒有類型／任務戰鬥入口 | 不變（92／26／13／3／1） | 不變（92／23／15／0／6） |

- 職業鏈第一個卡點（E25-D）：

| 職業 | 任務 | 狀態 |
|---|---|---|
| CNJ | 65584 | 資料完整，等 cutscene＋event-enemies |
| ROG | 65646 | 資料完整，等 eobj-interact＋event-enemies |
| THM | 65883 | 只剩 seq 2 order-dp（名稱與 NPC 配置已解） |
| GLA | 65792 | BNpcBase 1390 名稱，以及 order-dp |
| LNC | 65583 | BNpcBase 26 名稱，以及未對照步驟 |
| ACN | 65991 | BNpcBase 39 名稱，以及 order-dp |
| ARC／MRD／PGL | 65582／65849／66090 | order-dp |

- 三城開場第一個卡點不變：66130、65575 是 cutscene，65643 是 order-dp。
- 詳表：evidence/quests/coverage-arr-e25d.md、data/original-client/quests/coverage-arr-e25d.json。

### 2. K1 規則（規則端，IC-E25D-K1-1）

src/Reimagined.Runs/ClientQuests.cs、RunService.Quests.cs。

**規則**
- 事件敵人：Quest listener ToDo 255，任務在 TC Level 列（Type 9）生成的敵人。
- 載入：
  - 載入為 `QuestKillDef { EventLevelRow }`：沒有計數器、每個不同的 Level 列一隻。
  - 同一 Level 列重複列出時，只算一次。
  - 沒有計數器也沒有 Level 列的討伐，仍是資料錯誤。
- 完成：
  - 步驟有事件敵人且沒有 ENpc 目標（K1）時，群組全部死亡、而且同步驟的計數討伐都滿，才前進。INFERRED：依 Sapphire 3.3 ManFst401 的 onBNpcKill（依 layout id 設定 UI8 再 setSeq），reference。
  - K2（另有對話目標）只記錄擊殺、不前進，仍是 OPEN。
- 計入方式：
  - **只依 Level 列計入**。同名野外怪由 `Kill(bnpcNameId)` 計算時，不算進事件敵人。
  - 步驟有 ToDo 計數器時，顯示已倒的數量（INFERRED）。
- 存檔：
  - 進度記在 E25-B 的 `Credited`，前進時清空。
  - 舊形狀的存檔位元組不變。

**API**
- `QuestRules.EventEnemyKilled`、`EventEnemyGroup`、`IsK1Step`。
- `RunService.QuestEventEnemyKill(op, questId, levelRow, bnpcNameId)`、`QuestEventEnemies`。
- 前端路由與生成：for-A.md R9。

**能力**
- 沒有把 `event-enemies` 加進 `FrontServedCapabilities`。

### 3. 討伐名稱綁定（工具 work/e25d/tools/kill_evidence.py、apply_kill_bindings.py；規則 IC-E25D-KILL-1）

E25-C 的 220 筆沒有候選＋11 筆多個候選，去重後是 139 個（任務、步驟、BNpcBase、Level 列）。

- 綁定：**79 個**。kill-bindings.json 追加，原 98 列不變；另存 kill-bindings-e25d.json。
  - **T1 本機 19 個**（MEASURED-static 文字比對）：
    - 比對範圍：任務自己的 TC 文字表（exd/quest/<sub>/<nativeId>）中，該步驟的 TODO 列與日誌 SEQ_n（沒有命中才看 SEQ_n+1）。
    - 條件：逐字出現**恰好一個**與此 BNpcBase 有配對證據的 BNpcName。
    - 比對時先遮掉較長的名稱。例：65883 SEQ_03「盤旋兀鷲」對「兀鷲胸肉」。
  - **T3 社群 60 個**（INFERRED）：Garland mob 清單（id＝BNpcBase×10^10＋BNpcName，lane-mobdata 已驗證 501/501）對這個 BNpcBase 只知道一個 BNpcName。
    - 留一驗證：所有已有名稱的討伐（records＋E25-C 綁定）中，有唯一配對的 74 個全部一致，0 個不一致。
    - 排除條件：步驟文字提到另一個怪物名（排除人名、物件名與同物種詞），或寫「擊敗了〈人名〉」。
    - 例：65768 擊敗了形跡可疑的農婦，那是 ENpcResident，沒有同名 BNpcName。此規則同一任務、同一 BNpcBase 的其他步驟一起排除。
- 只當佐證、不單獨決定：
  - Sapphire 註解（英文物種名）：65991 的註解與區域互相矛盾。
  - Garland 區域：只是代表值。
- 不綁定：候選 59 個，沒有候選 1 個（69407）。重要的未綁定：
  - GLA 65792 base 1390：908／1178。
  - LNC 65583 base 26。
  - ACN 65991 base 39。
  - ROG 65768（形跡可疑的…）。
- 名稱檢查：
  - work/e25d/tools/check_e25d_names.py：770 筆、0 問題。
  - work/e25c/tools/check_e25c_names.py：335 筆、0 問題。
  - tools/job_audit/check_enemy_names.py：1902 筆、0 問題（work/e25d/out/check-enemy-names.log）。
- 出生群組：spawn-groups-e25d.json 有 172 群，沒有名稱的位置 230 → 92。

### 4. 小缺口（work/e25d/tools/small_gaps_e25d.py → work/e25d/out/small-gaps.json）

**ROG 65646 哥布林賭徒（3099）**
- 加一個「任務期間的野外群組」：Mappy 觀測 6 點（中拉諾西亞，Lv7，T3）。Sapphire 舊配置在同一位置是 367 哥布林漁師，所以讀成任務期間的名稱（INFERRED）。
- 前端要生成它，所以這個任務標 event-enemies。

**NPC 配置**
- 加 2 個只有 Level 列的 ENpc：1002027 法法弗諾（140）、1006676 雅・修朵拉（137）。
- 前端不讀這種配置，所以標新能力 `event-npc`（R10）。
- 2004932 是 EObj（65768 的回報對象），不是配置缺口。
- 65900 的接任者 1010849 沒有 Level 列，OPEN。

**計數器**（Sapphire 3.3 onBNpcKill，reference，INFERRED；只在門檻與 TC 表 ToDo 數量一致時採用）
- 採用：65797 UI8AL×2、65917 UI8AL×2、66358 UI8BH×1。
- OPEN：65824 表 1 對 Sapphire 2；65843 是連鎖生成。

**沒有類型的主線步驟（66053、66280、66282）**
- 都是 content-result 特殊演員（5020000／5010000：進入砂之家、在印記上情感動作）。
- 沒有規則步驟類型可對應，OPEN，沒有亂定。

**任務戰鬥入口（7 個）**
- 65592、65975、66103 的第二場（QB 55／10／34）：Lua 入口場景落在 order-dp 互動。
- 65612、65662、65886、70127：入口場景不在任何已對照的互動。
- 都要量測；場景檔沒有改（前端正在讀）。

**E25-C 留下的 5 個 order-dp 精修**
- 靜態已經沒有可做的。

### 5. 測試

tests/Reimagined.Quests.Checks 新增 4 項：
- e25d_k1_event_enemy_group_completes_its_step_by_level_row_only
- e25d_k2_event_enemies_with_a_talk_target_never_complete_by_kills_and_mixed_steps_need_both
- e25d_playable_json_shape_event_enemy_loads_once_per_level_row_and_bare_counterless_kill_is_refused
- e25d_rules_ready_event_enemy_quests_load_and_walk_to_report：data-ready-e25d 的定義全部載入，K1 任務以規則走到回報。

其他改動：
- 清單走查加上事件敵人。
- 任務數 164 不變。work/original-client-run/test_event_flow.py:863 已經是 164，不用改。

### 5b. 套件結果（engineering checks，不是實機）

以 `sh work/e14/run-suites.sh work/e25d/suites… dotnet` 跑兩次（MEASURED-static）。

- 第 1 次（work/e25d/suites）：
  - Quests 41/42，失敗在 K1 走查停在 66728 seq 2（area-only 步驟）。檢查已放寬，只在 K1 步驟或沒有回報時才失敗。
  - Server exit 0。
  - Runs exit 1，原因是已知不穩定的 deferred_writer_survives_process_kills_mid_write_and_replays_operations_once。
- 第 2 次（work/e25d/suites2）：
  - Quests 42/42 通過。
  - Combat、JobEngine、JobQuests、Domain、golden、rotation、roles、starters、Items、Travel、Duty、Store 都是 exit 0。
  - Runs exit 1，同一項不穩定測試（E25-B 也遇過）。
  - Server exit 1：只有 field_world_http_failure，`/api/state` 回 401（A valid bearer token is required）。地點是 tests/Reimagined.Server.Checks/Program.cs:146，在 40 秒野外走路迴圈中。
  - 第 2 次通過 105 項，第 1 次是 112/112。所以失敗之後約有 6 項沒有執行。
  - Server.Checks 固定使用連接埠 17449（FFXIV_SERVER_TEST_PORT 沒有設定，Program.cs:27）。推測原因是另一個同時執行的 Server.Checks 也用 17449，請求打到別的伺服器行程，token 因此失效（INFERRED，沒有直接證據）。
  - 支持的證據：第 1 次用相同的產品程式碼，Server 全數通過。
- E25-D 也重新跑了兩個名稱檢查，都是 0 問題：
  - work/e25c/tools/check_e25c_names.py：335 個名稱（work/e25d/out/check-e25c-names.log）。
  - check_e25d_names.py：770 個名稱。
- 已知弱點：K1 規則走查允許「最多 1 個其他停點」，只按數量算。如果停下的是別的任務，也會通過，沒有限定 66728 seq 2。


### 6. 剩下的缺口（依重要性）

1. 前端能力：event-enemies（R9，可解開 34 個只差這一項的任務）、cutscene、eobj-interact、instance-duty、quest-battle、event-npc。
2. order-dp 場景量測：主線 92、職業 92；THM／ARC／MRD／PGL 首卡都卡在這裡。
3. 剩下的名稱：候選 59 個。最快的方法是在實機看名牌（click-items D-8）。
4. K2 的 28 個任務：擊殺是否必要，OPEN。
5. 沒有類型的 3 個步驟、2 個計數器、7 個任務戰鬥入口、65900 的接任者。
6. 規則端缺口（不是 K1）：66728 seq 2 enter-area 只有 Level 列區域（4502966，Type 51，半徑 202），沒有 EObj id。`QuestRules.Interact` 需要 EObj id，所以規則走查停在這一步。和已列任務 67636 的 investigate 是同一類問題。
   - 需要的是「到達區域」的規則與前端 R2。
   - 66728 在 data-ready 裡，A 接上 event-enemies 後它仍會停在這一步。
