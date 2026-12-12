# E27 verify（2026-12-12，工程檢查）

範圍：本輪五個階段 codex-round2、small-aids、handover、eobj、quest-battle（路徑清單 work/e27/*-paths.txt）合併後的全套測試。
指令：Git Bash 於 repo 根目錄 `sh work/e14/run-suites.sh work/e27/w-final all`，記錄在 work/e27/w-final/logs/（summary.txt 為總表）。
另跑：`python -B tools/claude/check_capabilities.py`、`python -B tools/job_audit/check_enemy_names.py`、`work/e27/run_arrround2_check.py`（暫存樹在 work/e27/tmp/arr-verify）。

結果：全部通過，沒有任何重跑（沒有 *.retry.log；已知偶發的 Runs deferred_writer、Combat totorak、Server story_quest_layer_enemies_spawn、test_e3 埠衝突這次都沒出現）。沒有已接受的基準失敗。
今天移到資源回收筒的舊轉換快取（work/e26/recycle-log-2.txt）沒有造成任何失敗。
執行期間協調者另外提交了 70e562f3..20e14239（只動 work/codex 與 work/e27/lanes），src/tests/data/docs/tools/work/original-client-run 沒有變動，所以本表對應的程式狀態不受影響。

## 逐套結果

| 套件 | 結果 |
| --- | --- |
| 建置（Combat Runs Domain JobEngine JobQuests Server JobSim OriginalFront + 11 個 lane 檢查專案） | 無 BUILD FAIL |
| Combat.Checks | exit 0，120 PASS |
| Runs.Checks | exit 0，37 passed／0 failed |
| JobEngine.Checks | exit 0，55/55 |
| JobQuests.Checks | exit 0，23 PASS |
| Domain.Checks | exit 0，19/19 |
| Server.Checks（完整：story＋HTTP＋town，FFXIV_SERVER_CHECKS_SKIP_WALK=1） | exit 0，113 passed／0 failed |
| JobSim golden | exit 0，736 scenarios |
| JobSim rotation／roles／starters | exit 0，12／26／27 scenarios，0 failures |
| Items／Quests／Travel／Duty | 56/56、56/56、31/31、11/11 |
| Store.Checks | 23/23 |
| IntroTour／QuestTrial／QuestRange／RoomWarp | 14/14、20/20、10/10、11/11 |
| StationTrial.Checks（含 quest-battle 新 9 項） | 20/20 |
| TradeMulti.Checks（handover 新） | 11/11 |
| OriginalFront --self-test | 144/144 |
| Python work/original-client-run/test_*.py（56 檔，含 test_store_host／test_store_overlay） | 全部 exit 0；本輪新／改：test_eobj_install 58/58、test_qb_instance 56/56、test_trade_multi 35/35、test_station_flow 92/92、test_opening_enter 87/87、test_scene_flag_table 51/51、test_intro_tour 66/66、test_store_host ALL PASS（35）、test_store_overlay ALL PASS（23） |
| check_travel_data／check_duty_data | 20/20、86/86 |
| tools/claude/check_capabilities.py | exit 0，兩份清單相同（4 項） |
| tools/job_audit/check_enemy_names.py | exit 0，1902 names，0 issues |
| tests/ArrRound2（run_arrround2_check.py，definitions-e25d.json 雜湊只在記憶體接受） | exit 0：k2 2、emote 13、event_npc 3、replay 17、result-rule 17、definitions 94、bindings「6/8/57 blocked, 11 synthetic once PASS」 |

以上都是工程檢查；沒有任何一項代表用戶端實際行為（實機項目仍依各 live 檔，MEASURED-live 以擁有者實機為準）。

## 提交路徑

合併去重的提交清單：work/e27/all-paths.txt（標 `[add -f]` 的是 .gitignore 內、要 `git add -f` 的檔）。
樹中另有不屬於這五個階段的變動（work/e27/lanes/adapt-market/、tools/suite/、work/e27/suite/、work/e26/review/02-code-only.patch、work/e26/w-ranges/suite-run.out、work/e28/live3.md），列在該檔最後的註解，本階段沒有驗證它們，由協調者決定。
