# 中斷線盤點

結論：R6 已有程式及既有引擎紀錄；R8 數值已接、外觀仍缺。R1–R5、R7、R9–R11 仍有前端或實機缺口。以下全部是 MEASURED-static，未重新實機驗收。

## 1. 修改時間清單
列出台北時間 2026-12-09 00:00 起的 3765 個檔案，見 modified.csv。排除 state、證據、建置、下載 SDK、遊戲副本及紀錄，未掃描存檔。時間只能證明磁碟修改時間，無法證明修改者或完成狀態。

- data/original-client：238
- docs/claude：56
- docs/original-client-play.md：1
- docs/progress.md：1
- docs/research-sources.md：1
- docs/tasks.md：1
- src/Reimagined.Combat：6
- src/Reimagined.OriginalFront：2
- src/Reimagined.Runs：5
- src/Reimagined.Server：5
- tests/Reimagined.Combat.Checks：1
- tests/Reimagined.Duty.Checks：1
- tests/Reimagined.JobSim：3
- tests/Reimagined.Quests.Checks：1
- tests/Reimagined.Server.Checks：1
- tools/claude：16
- work/e14：2169
- work/e16：123
- work/e21：459
- work/e24：12
- work/e25：2
- work/e25a：18
- work/e25b：28
- work/e25c：520
- work/e25d：31
- work/item-data：2
- work/lane-travel：5
- work/lane-world-data：20
- work/original-client-run：37

## 2. R0–R11
| 項目 | 判定 | 最少證據 |
| --- | --- | --- |
| R0 | 已完成（靜態一致） | src/Reimagined.Runs/ClientQuests.cs:90 |
| R1 | 做到一半，規則已備、前端能力未宣告 | work/e25b/for-A.md:10 |
| R2 | 做到一半，位置規則與路由未接 | work/e25b/for-A.md:17 |
| R3 | 做到一半，重送與場景鏈待驗 | work/e25b/for-A.md:22 |
| R4 | 做到一半，host 已接、前端識別待驗 | src/Reimagined.OriginalFront/Program.cs:784 |
| R5 | 做到一半，戰鬥規則已備、前端導演未接 | work/e25b/for-A.md:32 |
| R6 | 已完成（程式及既有引擎紀錄） | src/Reimagined.OriginalFront/Program.cs:2055 |
| R7 | 做到一半，候選清單存在、量測未完成 | work/e25b/for-A.md:44 |
| R8 | 做到一半，數值已接、外觀未接 | docs/original-client-play.md:3413 |
| R9 | 做到一半，K1 規則已備、前端能力未宣告 | work/e25d/for-A.md:23 |
| R10 | 沒開始（前端事件 NPC 能力） | work/e25d/for-A.md:69 |
| R11 | 沒開始（無 EObj 的到點路由） | work/e25d/for-A.md:92 |

event_flow.py:358 與 ClientQuests.cs:90 均只宣告 guild-join、scene-zone-move、hand-over。缺少能力不得僅因資料存在而視為前端完成。R10/R11 的未完成判定依請求文件與目前能力宣告，仍保留動態實測 OPEN。

## 3. AGENTS.md
8964 位元組、39 行；是否超過 32 KiB：False。
舊 Godot 路線由 2026-12-06 修訂停止；Roguelike 抽選由 2026-12-08 修訂取消。檔內舊段落仍留存，需以後續修訂理解，未修改原規則檔。

## 4. Git 與排除
已批准的首次還原點 872eec1，合併遠端 README 後 main 為 16f0fd6，已推送。首次還原點追蹤 2801 檔。遠端與文件相符；原專案沒有分開的 E25-A 分支可供比較，因此逐項以檔案與既有紀錄盤點。
.gitignore 全文另存 gitignore.txt；本任務僅產出 work/codex，程式及 state 維持唯讀。
