# 內容分類與產生工具
MEASURED-static：副檔名、檔頭工具路徑、程式位置與mtime。分類含INFERRED候選；無工具不證明手寫。父子目錄列僅供查核，不能相加。
所有重新產生耗時均OPEN：本輪禁止重新生成，亦未找到可信逐項計時。具產生器不代表可從Git及遊戲單獨重建，可能還依賴素材包、工具環境、schema或人工規約。
| 目錄 | 類別 | 依據 | 產生器／更新器（是否在Git） |
| --- | --- | --- | --- |
| config | A/B 混合候選 | 規則設定JSON；部分具產生／更新工具，初始手寫範圍及完整再生未證明 | OPEN：未唯一定位 |
| config/travel | A/B 混合候選 | 規則設定JSON；部分具產生／更新工具，初始手寫範圍及完整再生未證明 | tools/engine_route/prepare_field_hunts.py:136（已追蹤）、tools/engine_route/prepare_mounts.py:110（已追蹤）、tools/job_audit/build_flight_regions.py:51（已追蹤）、tools/job_audit/build_mount_seat_scales.py:46（已追蹤） |
| config/towns | A/B 混合候選 | 規則設定JSON；部分具產生／更新工具，初始手寫範圍及完整再生未證明 | tools/territory/export_daynight.py:124（已追蹤）、tools/engine_route/town_daylight.py:63（已追蹤） |
| config/story | A/B 混合候選 | 規則設定JSON；部分具產生／更新工具，初始手寫範圍及完整再生未證明 | tools/story/build_campaign.py:271（已追蹤）、tools/story/build_battles.py:193（已追蹤）、tools/story/build_battle_weather.py:70（已追蹤） |
| config/jobs | A/B 混合候選 | 規則設定JSON；部分具產生／更新工具，初始手寫範圍及完整再生未證明 | tools/job_audit/build_creation_guide.py:122（已追蹤）、tools/story/build_battle_weather.py:70（已追蹤） |
| config/dungeons | A/B 混合候選 | 規則設定JSON；部分具產生／更新工具，初始手寫範圍及完整再生未證明 | OPEN：未唯一定位 |
| config/characters | A/B 混合候選 | 規則設定JSON；部分具產生／更新工具，初始手寫範圍及完整再生未證明 | tools/job_audit/build_creation_identities.py:64（已追蹤）、tools/job_audit/build_creation_outfits.py:96（已追蹤） |
| data | OPEN(A/B/E) | 尚未唯一定位產生器／手寫來源；不以mtime推定作者 | OPEN：未唯一定位 |
| data/ui | OPEN(A/B/E) | 尚未唯一定位產生器／手寫來源；不以mtime推定作者 | OPEN：未唯一定位 |
| data/ui/uld | OPEN(A/B/E) | 尚未唯一定位產生器／手寫來源；不以mtime推定作者 | OPEN：未唯一定位 |
| data/territories | B | 找到產生器家族或檔頭工具路徑，僅靜態來源連結，不證明逐檔未手改 | tools/server/build_served_index.py:137（已追蹤）、tools/server/build_travel_index.py:1（已追蹤）、tools/territory/transport/build_transports.py:1（已追蹤）、tools/territory/npcs/build_npcs.py:1（已追蹤） |
| data/territories/transports | B | 找到產生器家族或檔頭工具路徑，僅靜態來源連結，不證明逐檔未手改 | tools/server/build_served_index.py:137（已追蹤）、tools/server/build_travel_index.py:1（已追蹤）、tools/territory/transport/build_transports.py:1（已追蹤）、tools/territory/npcs/build_npcs.py:1（已追蹤） |
| data/territories/npcs | B | 找到產生器家族或檔頭工具路徑，僅靜態來源連結，不證明逐檔未手改 | tools/server/build_served_index.py:137（已追蹤）、tools/server/build_travel_index.py:1（已追蹤）、tools/territory/transport/build_transports.py:1（已追蹤）、tools/territory/npcs/build_npcs.py:1（已追蹤） |
| data/story | B | 找到產生器家族或檔頭工具路徑，僅靜態來源連結，不證明逐檔未手改 | tools/story/build_class_job_quests.py:1（已追蹤） |
| data/story/scenes | B | 找到產生器家族或檔頭工具路徑，僅靜態來源連結，不證明逐檔未手改 | tools/story/build_quest_scenes.py:32（已追蹤）、tools/story/build_quest_scenes.py:833（已追蹤） |
| data/story/quests | B | 找到產生器家族或檔頭工具路徑，僅靜態來源連結，不證明逐檔未手改 | tools/story/build_class_job_quests.py:1（已追蹤） |
| data/story/opening | B | 找到產生器家族或檔頭工具路徑，僅靜態來源連結，不證明逐檔未手改 | tools/story/build_class_job_quests.py:1（已追蹤） |
| data/story/msq | B | 找到產生器家族或檔頭工具路徑，僅靜態來源連結，不證明逐檔未手改 | tools/story/build_msq.py:52（已追蹤）、tools/story/build_msq.py:662（已追蹤） |
| data/story/jobquests | B | 找到產生器家族或檔頭工具路徑，僅靜態來源連結，不證明逐檔未手改 | tools/story/build_class_job_quests.py:1（已追蹤） |
| data/story/cutscenes | B | 找到產生器家族或檔頭工具路徑，僅靜態來源連結，不證明逐檔未手改 | tools/story/build_cutscenes.py:1（已追蹤） |
| data/reference | B/E | 參考／衍生稽核資料，不等於現行執行入口必要資料 | OPEN：未唯一定位 |
| data/original-client | OPEN(A/B/E) | 尚未唯一定位產生器／手寫來源；不以mtime推定作者 | OPEN：未唯一定位 |
| data/original-client/weather | B | 找到產生器家族或檔頭工具路徑，僅靜態來源連結，不證明逐檔未手改 | work/e19/re-world/build_weather.py:1（已追蹤） |
| data/original-client/travel | B | 找到產生器家族或檔頭工具路徑，僅靜態來源連結，不證明逐檔未手改 | tools/original-client/travel/build_travel_data.py:24（已追蹤） |
| data/original-client/store | B | 找到產生器家族或檔頭工具路徑，僅靜態來源連結，不證明逐檔未手改 | tools/store/build_catalogue.py:1（已追蹤） |
| data/original-client/spawns | B | 找到產生器家族或檔頭工具路徑，僅靜態來源連結，不證明逐檔未手改 | tools/original-client/build_spawns.py:1（已追蹤） |
| data/original-client/quests | B | 找到產生器家族或檔頭工具路徑，僅靜態來源連結，不證明逐檔未手改 | work/e25d/tools/build_playable_e25d.py:1（已追蹤） |
| data/original-client/quest-battles | B | 找到產生器家族或檔頭工具路徑，僅靜態來源連結，不證明逐檔未手改 | work/lane-scenes/build_quest_battles.py:14（已追蹤） |
| data/original-client/progression | B | 找到產生器家族或檔頭工具路徑，僅靜態來源連結，不證明逐檔未手改 | work/lane-jobs/gen_progression.py:19（已追蹤） |
| data/original-client/opening | OPEN(A/B/E) | 尚未唯一定位產生器／手寫來源；不以mtime推定作者 | OPEN：未唯一定位 |
| data/original-client/npcs | B | 找到產生器家族或檔頭工具路徑，僅靜態來源連結，不證明逐檔未手改 | work/e24/quest-tools/build_playable_general.py:1（已追蹤） |
| data/original-client/mounts | OPEN(A/B/E) | 尚未唯一定位產生器／手寫來源；不以mtime推定作者 | OPEN：未唯一定位 |
| data/original-client/items | B | 找到產生器家族或檔頭工具路徑，僅靜態來源連結，不證明逐檔未手改 | work/e19/gen_item_actions.py:1（已追蹤） |
| data/original-client/duties | B | 找到產生器家族或檔頭工具路徑，僅靜態來源連結，不證明逐檔未手改 | work/e24/tools/sheetq/gen_duty_eobjs.py:34（已追蹤） |
| data/original-client/corrections | OPEN(A/B/E) | 尚未唯一定位產生器／手寫來源；不以mtime推定作者 | OPEN：未唯一定位 |
| data/original-client/catalogue | B | 找到產生器家族或檔頭工具路徑，僅靜態來源連結，不證明逐檔未手改 | work/lane-catalogue/build_catalogue.py:18（已追蹤） |
| data/jobs | OPEN(A/B/E) | 尚未唯一定位產生器／手寫來源；不以mtime推定作者 | OPEN：未唯一定位 |
| data/jobs/strategies | B | 找到產生器家族或檔頭工具路徑，僅靜態來源連結，不證明逐檔未手改 | work/engine_jobs/make_strategies.py:1（未追蹤） |
| data/jobs/spec-rotations | B | 找到產生器家族或檔頭工具路徑，僅靜態來源連結，不證明逐檔未手改 | tools/job_audit/spec_rotations.py:28（已追蹤）、tools/job_audit/spec_rotations.py:235（已追蹤） |
| data/jobs/rotations | B | 找到產生器家族或檔頭工具路徑，僅靜態來源連結，不證明逐檔未手改 | work/lane-rotations/physical-dps/build_rotations.py:1（已追蹤） |
| data/jobs/reference | B/E | 參考／衍生稽核資料，不等於現行執行入口必要資料 | OPEN：未唯一定位 |
| data/jobs/generated | B | 找到產生器家族或檔頭工具路徑，僅靜態來源連結，不證明逐檔未手改 | tools/job_audit/build_skill_defs.py:85（已追蹤） |
| data/jobs/curated | A/B | 人工規約與工具輸出混合；make_curated保留既有kit欄位，不得當全可再生 | work/engine_jobs/make_curated.py:191（未追蹤）、tools/job_audit/apply_quest_gates.py:50（已追蹤） |
| state | OPEN(A/B/E) | 尚未唯一定位產生器／手寫來源；不以mtime推定作者 | OPEN：未唯一定位 |
| state/test-work | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/test-work/weapon-run-regression | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/test-work/weapon-host | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/test-work/weapon-career-check-2 | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/test-work/weapon-career-check | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/test-work/verified-blm-catalog | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/test-work/town-daylight | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/test-work/town-851b91fd6bd34c8ead82400836805911 | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/test-work/town-84adb098663e44d38029f790bc5b4cf4 | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/test-work/town-3b914e3eeb304d6e963105cd40e30269 | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/test-work/totorak-pod-server | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/test-work/totorak-pod-authority | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/test-work/thunder-rotation-server | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/test-work/thunder-hud-user | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/test-work/target-live | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/test-work/target-line-sources | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/test-work/target-authority | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/test-work/tank-pull-field | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/test-work/story-schemas | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/test-work/story-material-bridge | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/test-work/story-client-saves | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/test-work/story-client-authority | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/test-work/spell-chain-z_q_67_a | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/test-work/spell-chain-ndrttwoz | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/test-work/spell-chain-e0m_l2iy | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/test-work/spell-chain-b4xvdf_b | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/test-work/spell-chain-a9rcrw1g | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/test-work/solo-heal-build | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/test-work/settlement-server | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/test-work/seated-jump-authority | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/test-work/sastasha-angles | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/test-work/role-catalog | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/test-work/race-gpu-9 | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/test-work/race-gpu-8 | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/test-work/race-gpu-7 | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/test-work/race-gpu-6 | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/test-work/race-gpu-5 | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/test-work/race-gpu-4 | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/test-work/race-gpu-31 | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/test-work/race-gpu-30 | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/test-work/race-gpu-3 | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/test-work/race-gpu-29 | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/test-work/race-gpu-28 | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/test-work/race-gpu-27 | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/test-work/race-gpu-26 | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/test-work/race-gpu-25 | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/test-work/race-gpu-24 | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/test-work/race-gpu-23 | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/test-work/race-gpu-22 | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/test-work/race-gpu-21 | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/test-work/race-gpu-20 | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/test-work/race-gpu-2 | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/test-work/race-gpu-19 | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/test-work/race-gpu-18 | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/test-work/race-gpu-17 | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/test-work/race-gpu-16 | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/test-work/race-gpu-15 | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/test-work/race-gpu-14 | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/test-work/race-gpu-13 | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/test-work/race-gpu-12 | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/test-work/race-gpu-11 | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/test-work/race-gpu-10 | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/test-work/race-gpu-1 | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/test-work/race-gpu-0 | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/test-work/quest-66622-sources | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/test-work/quarry-pull | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/test-work/quarry-comparison-inputs | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/test-work/pull-final-server | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/test-work/polyglot-layers | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/test-work/party-regression-server | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/test-work/party-mechanics-build | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/test-work/paean-server | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/test-work/paean-checks | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/test-work/packed-fields | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/test-work/overpower-server | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/test-work/overpower-runs | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/test-work/overpower-checks | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/test-work/npc-p2 | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/test-work/npc-cmp-check | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/test-work/native-resolver-server | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/test-work/native-quest-names | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/test-work/mount-call-release | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/test-work/mobile-auto | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/test-work/map-audio-bridge | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/test-work/launcher | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/test-work/jump-server | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/test-work/job-icon-variants | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/test-work/hotbar-mp | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/test-work/horde-authority | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/test-work/gungnir-server | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/test-work/godot-integration | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/test-work/gate-godot-home | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/test-work/flight-server | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/test-work/field-links-server | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/test-work/field-contact-server | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/test-work/enmity-authority | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/test-work/enemy-name-tool | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/test-work/duty-banner-image | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/test-work/duty-banner | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/test-work/duty-audio-authority | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/test-work/draft-thunder-server | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/test-work/draft-reroll-server | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/test-work/dotnet-cli | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/test-work/creation-server | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/test-work/creation-races-server | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/test-work/creation-audio-bridge | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/test-work/controls-authority | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/test-work/companion-roles-names | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/test-work/companion-roles-human-names | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/test-work/companion-roles-field | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/test-work/class-playback-user | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/test-work/city-gate-authority | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/test-work/build-preview | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/test-work/blm-heart-check | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/test-work/bind-hud-authority | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/test-work/bard35-server-checks | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/test-work/bard35-server | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/test-work/bard35-job-checks | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/test-work/bard-song | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/test-work/bard-server | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/test-work/bard-job-checks | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/test-work/bank-probe | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/test-work/astral-finisher | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/test-work/arc-server | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/test-work/arc-runs | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/test-work/arc-job-quests | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/test-work/appearance-peer-server | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/test-work/appearance-options-server | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/test-work/aetherial-step-mb3ksvbo | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/test-work/aetherial-authority | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/test-work/actions-probe | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/test-work/.dotnet | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/technical-review | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/side-bridge-build | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/side-bridge-build/zh-Hant | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/side-bridge-build/zh-Hans | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/side-bridge-build/runtimes | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/side-bridge-build/Resources | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/side-bridge-build/ko | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/side-bridge-build/ja | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/side-bridge-build/fr | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/side-bridge-build/de | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/server-v31 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/fc5036d8e79a404e9bb58049293753a6 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/fc2c63e1a70f44d8ad6f9915eebe0e7e | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/fc119097d57548a784ba14c6b40422e5 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/fbc53c8fc62043dd84c2ccaee87d9d54 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/fb68a67497c3462ea0bc8747145cee70 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/faf41e523e584550a5d81a4901768668 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/fa3105cf12f8491daff6a195089eae02 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/f7faf450e01d4831841e6ca9439c9ac7 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/f69f761df28b4b9a86534352c9543b8e | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/f5d06643c0d642139b1db7125f9f8df4 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/f50ecca499374be98050d1415addeead | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/f4a5d3e420c84e36b3b073fc5a87ebc7 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/f43d0e6103204c479a42df2f61fd0357 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/f272c40148724e989f898d9f0cc3084d | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/f20b629b7d90414e83f2f07cf0476027 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/f2042a8d814c403a8a1df03670f8a6e5 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/f1c66adfa4ec4a7289f4d8150f442111 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/f184e2222e5d4da8b52598df1239842a | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/f11dc1de89c947e4a8e300045290ee53 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/f085df1065dc407380bcf0d3526773e6 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/eb82e0ca85bf46d4b1252008f59fa119 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/ea5f1373016f4803b5b8b4b4eddb7cc2 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/e935809282b34b4f99ab7d5216a232bc | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/e8bf3b77869f40d39050a08cb412cffd | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/e863b1adf8c847489a17559516332204 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/e7fa5fd1821444788f63ae0bd6a4460b | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/e71e4529a2254b4296d7866bf6390c55 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/e4d7464594d04b1f8f9893c27e655f0d | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/e3d88a8baa8f49a282ce5f2206a301c6 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/e3d4d701aa264591b86bcd8ab27ab577 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/e307ac8f967841bb98b97c3036710ff0 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/e2a2a4c9467145e795d52f3103ebbb40 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/e23ba324d3d44788911545b9364c67c1 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/dff690385a4b42dab08ebf80e6069a8b | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/ddf59e53422e4eed93948b52cf519fdf | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/dd3dea94be004be6a33dedf2de9a6b38 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/dc5fdb35a2674dff8f9aad28e2970b47 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/dac3a534bc5349f1bd8be3802a4cf391 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/d9ef7f0cd1ee4820b0b90101e5b62feb | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/d9c76e47dbcd49cd928a925fc51928b5 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/d7a69083a02b4f979fd8c2605e92a185 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/d5faba9177704d5ea452e87aaed82957 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/d56a1c91ea284086bc8cb9f86e6aa50d | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/d22bcca4c3b847af81314e4a88290881 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/d12554f8393c4c35a875402780a8f3da | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/ce7ebadbe71e47dd867ef3e244f452ac | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/cd231417bd6540d0a202b3adf27bca5a | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/cc2fef61d6c04d03893f136c2ae3b9c9 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/cbab7dc8862e4e7f80374bdad0ab76ba | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/cb3af04dcca04fa2be51e53c10272cbe | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/c9c28a904c904439b7e3d4823056b908 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/c945d8ca1719493a8839c51f1e352854 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/c68b6fc5f5774d93b8541f4d76733c7a | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/c563003510364a87a4d7ed5b0f20fe3d | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/c3d27824c0ed408d8216742cee840db7 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/c2803efe323f46c89e82855259ccc438 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/c232b1a65c5e47eca4db19b99e21ad2c | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/c2072b13fdaf4b5aa7f76ea009d99bfe | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/c1eb836123d4457c8436f87560eeaf45 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/c1df2f76c44c4bc187e6b8392f527b38 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/c1785f552f7444769b8b5275088f1d84 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/c13018cf71bc4e92a2e505361503451b | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/c0f3bf45ed564c5f8fc2e974ab42dd61 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/bfe1cf14e7cc46c49e27f16512d4fc16 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/be93c1118b6c408b8ee84529e68d7e3c | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/bccb38a8f5614233a4c837e7b5a7b2cf | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/bc62081dc7d845f4a4394971a7523945 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/b8e98627044c4ba5a500465e9048ed9c | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/b8cf05e95069447792cfd018cad30f8f | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/b71cf1c31b9e4e22afac3142c5ee8d26 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/b678d6ec041c4f8eaee2e8d8a10ca7c8 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/b65d2ed514cc461ba36f402df886d37f | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/b56d7b42de4c49f2b681d222b8a38bab | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/b4fe02a0a38a41f8bab86342b1d5d536 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/b4e04430a7a94be188c9a38e27706e25 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/b4b795f270c44a74a0ce19c59d094499 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/b41c5faae74e447384d5d24992524489 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/b2c572b65d214436a485b8c2ed2ed699 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/b0d2ad51c4694a1e92f4ce1144b340c0 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/afe1d3ed98b240fc96e98cae45b402ff | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/afb1cb5b7a58478fb1f8b120a7dc1038 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/ae33429c2c8d4d498eead03afa070a50 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/add8f5fcf2024e48839b815b5ecb6349 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/ad2d740b10fe4e82ae5e9732fb7db265 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/acd82845a189477dbe12d0a85c19fc6a | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/abeacc57551e485d9045b2449c24ca3c | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/abad27297b0f44c2874cf883719e02dd | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/ab5842caa2bb43b3bbfe28b52705ad57 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/aa8d794292af43348fb899405555e79a | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/aa75cfbab54c4f9f8013b9fd8b0fc0fa | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/aa6ea126d2f946cdbdf64a2ee48b7237 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/a9f309a463c54bcfb92488a64f6f4de2 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/a90750a57aec454991443698145a12a4 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/a9007fe6f56448088562f50ac15821b0 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/a8eafa1562874325ab9240ddaef9e66a | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/a7917610574b40949ff0dfe5f70b3f72 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/a41cc3ca0fe3446d83c7a7dcd601dcf2 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/a3883c2c35f7419490ad8fb738dd9e96 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/a2bef619412541bbbadf8459dc8ac5ee | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/9f8333c0fedd40e79ca400a67954ee30 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/9ee341cc78834321b9c9bdd688375880 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/9e028b562cb7448b8099f56c6fe73e70 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/9d56bb4082df4f3d8b7e26bece4efd55 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/99998119d5d24a298fefdc01a6101386 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/992d839da44e4039bf353ba49d448337 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/990f7759675c4cb78849842d002f9c3b | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/98c0d789654a4257bc92e44d7b615b5a | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/98813ba747b94bea96d57469bdcf3c96 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/966b6fa34b4c43f091f04b96b78cc9d8 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/95758f0162274f67beb40684f267425b | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/94fef0e9f64944c3a82456c22e98521b | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/938a960e1e09463fa40b0af7321266ed | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/9234ae6bb5c44bbeb7faec5d0a8d1833 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/911045b5c9124579a8d0d3f24d14084d | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/910bac9153b94cefa5787cdbefa01297 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/902bdb88807c455396c394c4041046db | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/8f9a98a9910949feacd7e819d04b366c | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/8dff892530e94627b9ab5e83a56df56c | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/8d7bc510457c4e79917a03f31c7e92f2 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/8c611c0ac68f4d6f8e97cc85612fe345 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/8b6b0c892fc54918ab56d3093e39314f | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/8a85592fc1be463b9f0715a2820cd6cc | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/892e53bc9bf4460eb8b010dc5dcc7b28 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/88f6e8b80649481080ee1ae4aa1272b7 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/88983e6b5fe842318d2eb0f8eaa2f5d3 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/86d612a567b64e758731d544fad7f09e | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/86bb5a2bd9c741e59fda46db99540eb8 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/8458b23914524977aa0e0827d23bb84c | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/829e20e9ca3d4da6a86466988e01d8bd | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/8166d51ed9f140cd950b103bb2ec3aa5 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/80e44b32fd8446148535ffaa4756873a | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/8091ab8359c24da2947d9bcd41746ed6 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/801dffe4922449908f18a8b91d577ce4 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/7c0e3a9e0ddc42efad2aca0fd355389f | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/7a6ef500c1eb4419b3cd8717dc1aac70 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/7a120e1f61ab47108b8c323427f1e8f6 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/796e865a8c5748f6a1e347480bc01d88 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/790666d295de4d44b394e6aa9c0d35e9 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/78f275e1705645f7ab8d247cdf880605 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/78975f9ae73d4143ab946bdd021978fb | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/78926e51c3a94a55956c8e9674b6036a | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/786c9afcf35e4868ae158dd1a6e51f32 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/785d51d7c7a644f8a61ff3fd9f8e2364 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/783ad1feb580497eb99c427bd6442270 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/77b4bde59f1f4a69b7efc6386b46c7c8 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/76e99024b92f482086374de6d2a4f0bf | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/76ca1fdb97b4443db21a7d77604c83e0 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/75477d3364114053936befec104423b8 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/744845681ada4e409d9305e98db4d96d | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/721aef0985e1413ba7b44e6b49ef9284 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/7204ad7555974019bc72ffd74b460f41 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/719dff57ce94455c8928a61dd2011cf3 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/7128d49d94a249eea46b91d02de992a4 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/707c0967be8f4ce3bc98e57c5c323230 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/701fe7fa34e44b28911fdb85a816091f | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/6fcf6a18542c4108aa01565001b358d4 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/6f584fc48b814a83a341b1066d6043a9 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/6ebe42dab90c4cb9bcffa0ecf025554e | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/6e3c6a38a5c34a36bd2e48c5081d2871 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/6e134aae22604e328ae5d6c21eb9d6fa | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/6ddd73b7034d400895b863bb58f43dbd | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/6d6cf1f2e9b242bbab047a63bb8e23da | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/6cc99ed12c884008adfd016a4db98bde | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/6c7c286df54a4305b6efbc82c4d12317 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/6ba89155feca42408f2adefab3dc214c | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/6ac0e43540a4444fbc65ad034445b0ad | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/6a39aa3ed98346ec96a08da6f6d5295f | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/66d6f26d7bc742aab667adb7caf3de62 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/664b5cb0ac5e4c6b9648dd9e6cc67ecf | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/65c69663aacc4401ae5fdb9e69dd0f24 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/65aeec68ae9240648d0a9c73a2deeb13 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/64d3003ccc4446c7a9ec6c8ab3eee474 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/63b2d86be73b40eda8beea7d47fd5a39 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/61bdd45051244706b84f276cc2599e79 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/6057a8f341574832b4ff024b14a3b441 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/5d82a109bc7f4574a0f2369234b76bc5 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/5cb5338edd7b4da686c225c130166480 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/5ca5ce4b210a460eab137cd97a9ded7b | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/5ae22fd3e2824a7090a68ef09a73cfe9 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/59c297c5727149d09a86eac6a29a8bfb | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/581ffb616e044da5872c54612d47db2d | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/57c451b4ff324754a2483a05f4e06697 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/57af1802e541414d8897f93c7effdd34 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/57618132bc9b4780b063d97f436adc18 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/575bbeec3967455c90737ee52da4c898 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/55627f07393442a9a99c22f92b6bcd7f | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/53e51a5a538b416591327c63334c4abd | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/5370c6650de64ea4bb8b0e020f1b0087 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/52b5fde7363b4433a0a8f3570aeb1b16 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/526fd14fc1ca411aa27cd6aa1ee36eac | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/514d1c069f1b45e99ad86982201a9476 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/50882627de5a4b809e11635d87f4cb1b | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/505ab8d37888413fa85f5c60aa74cb0a | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/5041af2055d14fcba9d4d00fc9424af9 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/4f11034f06e541829aff70c2249a434d | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/4d67bbc66ff24a10af7d41faddbfa17a | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/4d4b924e64964ac68ac7c684240effe8 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/4cf03addbe424e5fa97ca5e998455ab7 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/4bc7a40a1e1f427185044f6b38fff099 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/4acbe7d3f67249e3878d20ff4467a628 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/4a604e5e29d0465bb84df94e87cb0a9c | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/48b6cdc3f6a34950ac10d6024d184278 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/482a67767c2644c4a0437eb469f198da | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/47a311d81d6d4c6f8d45b82b98306672 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/473d93cd1e794800a88af769e9ae96e4 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/46c9babbec8d4efc828df5e923009bb9 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/46c889f7767d411f926698aa80b3d56c | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/458ad42bd542460894a1e3710497d0d5 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/44ebf295e8cb4c85a5ca999eeff64eb0 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/44d89621d45e4694bfc62cd8e24601c6 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/447d273dfd1549289cdb6b72ac6a4238 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/420103a409bb491691cfcad2ea35a6b1 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/40ca591685a242019064f8daf13ea4db | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/3dc0db2646af475996812665232ca8dc | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/3d813d8f240944ee9fb1d5ca2bdcb163 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/3d55b12abe744b27b2ce230183474640 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/3833431cc0ef49f1aef9710e45d3838a | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/37f09cae364e49928ff9c8d5a0074484 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/37d5ff178cd84c549a5a3e591509d86c | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/36150e95bb524ba983e8037e2be6c0cf | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/3610f5c4334846ba930a3ef7e6926062 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/35e68f8b73a846a282b16902c8ca760e | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/3527ae55415942ff87486240b0cdbe1f | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/347e899e9eba456ea816c3a7f487ac6a | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/333b43d591f14b6ba6d672875ded87d9 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/3211bdae890c41e692636c0864e52884 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/31eb51af4556450d99cb672f902e7c95 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/31d8bd7a56074b4a961877442f71a6a5 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/31bb68230f42437bb9429366aa6fdb4b | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/3045c2ee7db24603a5692a049ff03e93 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/2dba901f475d4772b25058dd782b90f5 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/2d343a99b5d54eba93e388f3234f5243 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/2cf3ced3ce6b49ea84d8990172524914 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/2be15d116e0e48d9bf630716a2fd3b77 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/2a5610ced2bc49d7b1c80af5d3942de0 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/2a3d047b1f8344d1b9bed05a481a1348 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/29be1ecc768641d9bf2b20db46ea9050 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/295bc9d4770e4dc1887b503a3a889ab0 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/27178c95b81743daa45e98765300f551 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/2716d2926a1c4b97a69c063e1ec68bec | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/254b7a3c7d29422dbd55fc3fafd33bb3 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/2539c40391f940988cc46020b5988f3a | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/249d009032e244b1b9b31a8b16f8996b | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/1f75e577a0b44850982aace821ff3020 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/1e35fa3476544d41a00777ff08af34da | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/1ddf3137e09c453682c9d458e17d310b | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/1ddbb0d2b4a24b1ba76563f61f8c423b | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/1da7279e32bf480d8cd0e96aa5dc40d4 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/1d1bf29edff74ffaa952cc099c219d79 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/1c2fc4598f6d4e5691fe64c20652fc7b | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/1c19c3c13fef496b9b27b366203f9aa8 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/18412fe9c88344bba1a68da57ae01d52 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/17260bcaa4fa46ef8af26951606d6fbd | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/15f3c8af9df943bca480c559a27c511f | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/155b00bdda6049ed95b0746467b57779 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/1535e47058524c718dea9d85c4b02614 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/14e9ec1aaa584da9b849048edf4f1a61 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/1367e54f77014de091771555eb5d2505 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/126fd5342b8d4769b82b9b3c473468cd | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/10c26ce08040440aa50a407396e5e24e | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/0fa1182675a34151b1f3322f7f8eeefb | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/0f875bdd3c594e1697d3818e782aa58f | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/0ea0eb0cbc9c47c482d26641abe8b14f | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/0d31ff0bd8874ee8b95bdee7308ea24d | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/0d2959f4380047259dccf44c68b2aef8 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/0cff9e551f004742a1eba5ddbca288ec | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/0cc87cad1abb47a48cb00f190853a5bf | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/0bb716dd43dd4e079dd5d8c03b606ac1 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/0b0a3fe6cfd94a4fb9010a6b3ec3b8cd | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/0a97499807644ea4ab67f84bd1651f5d | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/0a85631f2cf94d799a3e90c8220f7fbd | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/0a51656c6b9947728099af972fe8dce1 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/0a06b80f30ad400ebb2587b820e1e15b | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/09aa2611a09d45ecba20602dbf23924c | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/097d0820ef6240b98ffb5f8e37396947 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/07d661f4d3144c89a9ce2f7677c414f2 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/06686564578a4437b6601aab0726f182 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/0491579d37734b06a3e2252343ca4b8a | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/03ab956cd7ea482bb1898503146762d2 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/02692d6647644e96802b7d3489788478 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/0141cef52e59482e80be02d14006a8dd | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/server-checks/00da38f2ae824119ad267d576b046625 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/run-checks | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/run-checks/da15b372183e44a4b6a7044c50e02b4e | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/run-checks/addcea8bb5b147bda70fd97849a6ea86 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/run-checks/9dfd8da68e0a4289ace95f292cc905b0 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/run-checks/868cd2e5217f42e0b38a81f4e68e26fe | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/run-checks/4e9a27e0920c44b097e36db598dbe057 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/reference-pack | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/reference-pack/ffxiv_codex_reference | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/original-client-runs | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/owner-test-1796713760 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/owner-test-1796683807 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e9d | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e9c | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e9b | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e8d | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e8c | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e8b | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e8a | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e7f | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e7e | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e7d | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e7c | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e7b | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e7a | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e6e | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e6d | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e6c | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e6b | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e6a | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e5e | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e5d | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e5c | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e5b2 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e5b | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e5a | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e25-mob153-1796786805 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e25-dsasname-1796787626 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e25-dsasdir4-1796794658 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e25-dsasdir3-1796793317 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e25-dsasdir2-1796791608 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e25-dsasdir-1796789809 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e25-dsasall-1796787479 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e25-dsas25-1796787002 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e25-dret3-1796789673 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e25-dret2-1796789537 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e25-dret1-1796789400 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e24-q1-1796764312 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e24-pkthm50-1796773062 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e24-pkthm50-1796766093 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e24-pkthm50-1796762502 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e24-pkthm40-1796765459 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e24-pkthm40-1796759966 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e24-pkthm30-1796767249 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e24-pkthm30-1796765142 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e24-pkthm30-1796759649 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e24-pkthm20-1796764826 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e24-pkthm20-1796759333 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e24-pkthm10-1796765776 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e24-pkthm10-1796762185 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e24-pkrog30-1796764765 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e24-pkrog20-1796764448 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e24-pkgla50-1796763768 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e24-pkgla40-1796767566 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e24-pkgla40-1796761868 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e24-pkgla30-1796761550 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e24-pkgla20-1796761233 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e24-pkgla10-1796763452 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e24-pkcnj50-1796763135 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e24-pkcnj40-1796760917 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e24-pkcnj30-1796760600 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e24-pkcnj20-1796760283 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e24-pkcnj10-1796762819 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e24-orbs35-1796774266 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e24-orbon50-1796770419 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e24-orboff50-1796770252 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e24-oathpld40-1796770586 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e24-dsasnointro-1796773879 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e24-dsasexit-1796775212 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e24-dsasexit-1796774097 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e24-dsas6-1796775483 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e24-dsas6-1796774713 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e24-dsas6-1796773381 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e24-dsas-1796769756 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e24-dsas-1796767883 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e24-dsas-1796766410 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e24-dsas-1796764771 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e23-pkthm40-1796751989 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e23-pkthm30-1796751673 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e23-pkthm20-1796751356 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e23-pklnc20-1796754209 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e23-pkgla40-1796753890 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e23-pkgla30-1796753573 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e23-pkgla20-1796753256 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e23-pkcnj40-1796752939 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e23-pkcnj30-1796752623 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e23-pkcnj20-1796752306 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e23-eraise2-1796754526 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e22-pthm2-1796741001 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e22-pthm2-1796739608 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e22-pthm1-1796740834 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e22-pthm1-1796739440 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e22-prog2-1796744309 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e22-prog1-1796744143 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e22-ppgl2-1796742655 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e22-ppgl1-1796742488 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e22-pmrd2-1796742242 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e22-pmrd1-1796742075 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e22-plthm50-1796745771 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e22-plthm40-1796745635 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e22-plthm30-1796745499 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e22-plthm20-1796745362 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e22-plthm10-1796745226 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e22-plnc2-1796743896 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e22-plnc1-1796743729 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e22-plgla50-1796747136 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e22-plgla40-1796746999 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e22-plgla30-1796746863 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e22-plgla20-1796746727 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e22-plgla10-1796746590 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e22-plcnj50-1796746454 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e22-plcnj40-1796746317 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e22-plcnj30-1796746181 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e22-plcnj20-1796746044 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e22-plcnj10-1796745908 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e22-pgla2-1796741828 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e22-pgla2-1796740434 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e22-pgla1-1796741661 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e22-pgla1-1796740267 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e22-pcnj2-1796741414 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e22-pcnj2-1796740021 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e22-pcnj1-1796741248 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e22-pcnj1-1796739854 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e22-parc2-1796743068 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e22-parc1-1796742902 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e22-pacn2-1796743482 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e22-pacn1-1796743315 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e22-eraise-1796745059 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e21-xthm-1796728137 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e21-xthm-1796727254 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e21-xthm-1796725913 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e21-xcnj-1796726170 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e21-xcnj-1796724177 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e21-store-web-1796731002 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e21-store-page-1796729088 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e21-estore2-1796730925 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e21-estore2-1796730669 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e21-estore2-1796728731 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e21-est2-1796727787 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e21-est-1796727128 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e21-est-1796726815 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e21-eq4-1796727863 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e21-eq4-1796725504 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e21-eq3-1796723888 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e21-eop-1796725356 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e21-emact-1796730450 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e21-ekit-1796734624 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e21-edr-1796725777 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e21-edr-1796724040 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e21-ecc-1796730302 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e21-ecc-1796729174 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e21-ecc-1796728807 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e21-ecc-1796727990 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e21-ecc-1796726981 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e21-ecc-1796725631 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e21-eat-1796725362 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e20c-edh-1796718281 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e20b-edr-1796717981 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e20b-edh-1796718129 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e20-xthm-1796719096 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e20-xmrd-1796719609 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e20-xcnj-1796719353 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e20-xarc-1796719836 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e20-q1-1796720062 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e20-est-1796717205 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e20-erz-1796717635 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e20-erg-1796717332 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e20-eq2-1796720323 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e20-eq1-1796717058 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e20-efp-1796717802 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e20-edr-1796717499 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e20-ebb-1796718980 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e19d-xq1-1796698021 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e19d-xdirq-1796697913 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e19d-xdir3-1796697786 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e19d-xdir-1796697588 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e19d-thm-1796698190 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e19d-own-1796698387 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e19c-xwea-1796695755 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e19c-xthm-1796693311 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e19c-xs152-1796694512 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e19c-xq1-1796695587 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e19c-xpre-1796695011 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e19c-xpgl-1796693053 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e19c-xmrd-1796693828 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e19c-xmnt-1796695862 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e19c-xgla-1796692794 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e19c-xduty-1796695329 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e19c-xcnj-1796693570 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e19c-xarc-1796694284 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e19c-xacn-1796694056 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e19c-own-1796695980 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e19c-f6-1796696178 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e19b-own-1796683318 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e19-thm-1796682529 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e19-own-1796683045 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e19-gla-1796682727 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e18-w2-1796676570 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e18-w1-1796676484 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e18-v2-1796676897 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e18-v1-1796676646 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e18-s152c-1796677010 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e18-s152b-1796676167 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e18-s152a-1796675850 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e18-gla-1796675594 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e18-cnj-1796675338 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e18-a4-1796675151 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e16-s152b-1796673019 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e16-s152a-1796672703 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e16-q1-1796673462 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e16-p1-1796672000 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e16-m1-1796673336 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e16-gla-1796672447 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e16-f7-1796674068 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e16-f6-1796673901 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e16-f4-1796673735 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e16-f1-1796673599 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e16-cnj-1796672166 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e16-a4-1796671814 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e16-a4-1796671716 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e15-p1 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e15-a4 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e15-a3 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e15-a2 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e15-a1 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e14-z2 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e14-z1 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e14-t4 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e14-t3 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e14-t2 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e14-t1 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e14-s152 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e14-r1 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e14-n2 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e14-n1 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e14-b2 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e14-b1 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e13-s152 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e13-r2 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e13-r1 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e13-q1 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e13-l1 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e13-i2 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e13-i1 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e12-s2 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e12-s1 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e12-r4 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e12-r3 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e12-r2 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e12-r1 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e12-l1 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e12-g1 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e12-f2 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e12-f1 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e12-b3 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e12-b2 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e12-b1 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e12-a7 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e12-a6 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e12-a5 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e12-a4 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e12-a3 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e12-a2 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e12-a1 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e11-p1 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e11-mv1 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e11-cm3 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e11-cm2 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e11-cm1 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e11-c5 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e11-c4 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e11-c3 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e11-c2 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e11-c1 | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e10g | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e10f | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e10e | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e10d | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e10c | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client-runs/e10b | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/original-client | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/local-runtime | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/local-runtime/server | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/job-quest-check | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/job-quest-check/server | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/job-quest-check/engine-profile | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/intermission-final | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/intermission-final/server | D/C/E | 執行或檢查存檔／進度與紀錄混合；受保護兩處僅數量大小，禁止內容判定 | OPEN：未唯一定位 |
| state/encounter-ai-pack | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/encounter-ai-pack/ffxiv_encounter_ai_pack | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
| state/conversion-cache | B/C/E | 轉換／工具快取混合；副檔名可見素材、二進位與工具輸出，不假設刪除後自動完整重建 | OPEN：未唯一定位 |
| state/conversion-cache/vfx | B/C/E | 轉換／工具快取混合；副檔名可見素材、二進位與工具輸出，不假設刪除後自動完整重建 | OPEN：未唯一定位 |
| state/conversion-cache/ui | B/C/E | 轉換／工具快取混合；副檔名可見素材、二進位與工具輸出，不假設刪除後自動完整重建 | OPEN：未唯一定位 |
| state/conversion-cache/towns | B/C/E | 轉換／工具快取混合；副檔名可見素材、二進位與工具輸出，不假設刪除後自動完整重建 | tools/engine_route/prepare_town_district.py:333（已追蹤） |
| state/conversion-cache/town-npcs | B/C/E | 轉換／工具快取混合；副檔名可見素材、二進位與工具輸出，不假設刪除後自動完整重建 | OPEN：未唯一定位 |
| state/conversion-cache/totorak-gimmicks | B/C/E | 轉換／工具快取混合；副檔名可見素材、二進位與工具輸出，不假設刪除後自動完整重建 | OPEN：未唯一定位 |
| state/conversion-cache/totorak | B/C/E | 轉換／工具快取混合；副檔名可見素材、二進位與工具輸出，不假設刪除後自動完整重建 | OPEN：未唯一定位 |
| state/conversion-cache/territory-monsters | B/C/E | 轉換／工具快取混合；副檔名可見素材、二進位與工具輸出，不假設刪除後自動完整重建 | OPEN：未唯一定位 |
| state/conversion-cache/territories | B/C/E | 轉換／工具快取混合；副檔名可見素材、二進位與工具輸出，不假設刪除後自動完整重建 | tools/territory/build_scene.py:1（已追蹤） |
| state/conversion-cache/story-battles | B/C/E | 轉換／工具快取混合；副檔名可見素材、二進位與工具輸出，不假設刪除後自動完整重建 | OPEN：未唯一定位 |
| state/conversion-cache/story | B/C/E | 轉換／工具快取混合；副檔名可見素材、二進位與工具輸出，不假設刪除後自動完整重建 | OPEN：未唯一定位 |
| state/conversion-cache/shared | B/C/E | 轉換／工具快取混合；副檔名可見素材、二進位與工具輸出，不假設刪除後自動完整重建 | OPEN：未唯一定位 |
| state/conversion-cache/sastasha | B/C/E | 轉換／工具快取混合；副檔名可見素材、二進位與工具輸出，不假設刪除後自動完整重建 | OPEN：未唯一定位 |
| state/conversion-cache/runlogs | B/C/E | 轉換／工具快取混合；副檔名可見素材、二進位與工具輸出，不假設刪除後自動完整重建 | OPEN：未唯一定位 |
| state/conversion-cache/quest-gear | B/C/E | 轉換／工具快取混合；副檔名可見素材、二進位與工具輸出，不假設刪除後自動完整重建 | OPEN：未唯一定位 |
| state/conversion-cache/mounts | B/C/E | 轉換／工具快取混合；副檔名可見素材、二進位與工具輸出，不假設刪除後自動完整重建 | OPEN：未唯一定位 |
| state/conversion-cache/m0001 | B/C/E | 轉換／工具快取混合；副檔名可見素材、二進位與工具輸出，不假設刪除後自動完整重建 | OPEN：未唯一定位 |
| state/conversion-cache/job-trials | B/C/E | 轉換／工具快取混合；副檔名可見素材、二進位與工具輸出，不假設刪除後自動完整重建 | OPEN：未唯一定位 |
| state/conversion-cache/field-sources | B/C/E | 轉換／工具快取混合；副檔名可見素材、二進位與工具輸出，不假設刪除後自動完整重建 | OPEN：未唯一定位 |
| state/conversion-cache/field-hunts | B/C/E | 轉換／工具快取混合；副檔名可見素材、二進位與工具輸出，不假設刪除後自動完整重建 | tools/engine_route/prepare_field_hunts.py:136（已追蹤） |
| state/conversion-cache/enemies | B/C/E | 轉換／工具快取混合；副檔名可見素材、二進位與工具輸出，不假設刪除後自動完整重建 | OPEN：未唯一定位 |
| state/conversion-cache/creation | B/C/E | 轉換／工具快取混合；副檔名可見素材、二進位與工具輸出，不假設刪除後自動完整重建 | OPEN：未唯一定位 |
| state/conversion-cache/copperbell | B/C/E | 轉換／工具快取混合；副檔名可見素材、二進位與工具輸出，不假設刪除後自動完整重建 | OPEN：未唯一定位 |
| state/conversion-cache/c0101 | B/C/E | 轉換／工具快取混合；副檔名可見素材、二進位與工具輸出，不假設刪除後自動完整重建 | OPEN：未唯一定位 |
| state/conversion-cache/bg-test | B/C/E | 轉換／工具快取混合；副檔名可見素材、二進位與工具輸出，不假設刪除後自動完整重建 | OPEN：未唯一定位 |
| state/conversion-cache/audio-alex01 | B/C/E | 轉換／工具快取混合；副檔名可見素材、二進位與工具輸出，不假設刪除後自動完整重建 | OPEN：未唯一定位 |
| state/conversion-cache/audio | B/C/E | 轉換／工具快取混合；副檔名可見素材、二進位與工具輸出，不假設刪除後自動完整重建 | OPEN：未唯一定位 |
| state/cache | B/C/E | 轉換／工具快取混合；副檔名可見素材、二進位與工具輸出，不假設刪除後自動完整重建 | OPEN：未唯一定位 |
| state/cache/f9 | B/C/E | 轉換／工具快取混合；副檔名可見素材、二進位與工具輸出，不假設刪除後自動完整重建 | OPEN：未唯一定位 |
| state/cache/f6 | B/C/E | 轉換／工具快取混合；副檔名可見素材、二進位與工具輸出，不假設刪除後自動完整重建 | OPEN：未唯一定位 |
| state/cache/f5 | B/C/E | 轉換／工具快取混合；副檔名可見素材、二進位與工具輸出，不假設刪除後自動完整重建 | OPEN：未唯一定位 |
| state/cache/f2 | B/C/E | 轉換／工具快取混合；副檔名可見素材、二進位與工具輸出，不假設刪除後自動完整重建 | OPEN：未唯一定位 |
| state/cache/f1 | B/C/E | 轉換／工具快取混合；副檔名可見素材、二進位與工具輸出，不假設刪除後自動完整重建 | OPEN：未唯一定位 |
| state/cache/ed | B/C/E | 轉換／工具快取混合；副檔名可見素材、二進位與工具輸出，不假設刪除後自動完整重建 | OPEN：未唯一定位 |
| state/cache/eb | B/C/E | 轉換／工具快取混合；副檔名可見素材、二進位與工具輸出，不假設刪除後自動完整重建 | OPEN：未唯一定位 |
| state/cache/e9 | B/C/E | 轉換／工具快取混合；副檔名可見素材、二進位與工具輸出，不假設刪除後自動完整重建 | OPEN：未唯一定位 |
| state/cache/e7 | B/C/E | 轉換／工具快取混合；副檔名可見素材、二進位與工具輸出，不假設刪除後自動完整重建 | OPEN：未唯一定位 |
| state/cache/e2 | B/C/E | 轉換／工具快取混合；副檔名可見素材、二進位與工具輸出，不假設刪除後自動完整重建 | OPEN：未唯一定位 |
| state/cache/de | B/C/E | 轉換／工具快取混合；副檔名可見素材、二進位與工具輸出，不假設刪除後自動完整重建 | OPEN：未唯一定位 |
| state/cache/da | B/C/E | 轉換／工具快取混合；副檔名可見素材、二進位與工具輸出，不假設刪除後自動完整重建 | OPEN：未唯一定位 |
| state/cache/d9 | B/C/E | 轉換／工具快取混合；副檔名可見素材、二進位與工具輸出，不假設刪除後自動完整重建 | OPEN：未唯一定位 |
| state/cache/d8 | B/C/E | 轉換／工具快取混合；副檔名可見素材、二進位與工具輸出，不假設刪除後自動完整重建 | OPEN：未唯一定位 |
| state/cache/c9 | B/C/E | 轉換／工具快取混合；副檔名可見素材、二進位與工具輸出，不假設刪除後自動完整重建 | OPEN：未唯一定位 |
| state/cache/c8 | B/C/E | 轉換／工具快取混合；副檔名可見素材、二進位與工具輸出，不假設刪除後自動完整重建 | OPEN：未唯一定位 |
| state/cache/c7 | B/C/E | 轉換／工具快取混合；副檔名可見素材、二進位與工具輸出，不假設刪除後自動完整重建 | OPEN：未唯一定位 |
| state/cache/c4 | B/C/E | 轉換／工具快取混合；副檔名可見素材、二進位與工具輸出，不假設刪除後自動完整重建 | OPEN：未唯一定位 |
| state/cache/c1 | B/C/E | 轉換／工具快取混合；副檔名可見素材、二進位與工具輸出，不假設刪除後自動完整重建 | OPEN：未唯一定位 |
| state/cache/be | B/C/E | 轉換／工具快取混合；副檔名可見素材、二進位與工具輸出，不假設刪除後自動完整重建 | OPEN：未唯一定位 |
| state/cache/bd | B/C/E | 轉換／工具快取混合；副檔名可見素材、二進位與工具輸出，不假設刪除後自動完整重建 | OPEN：未唯一定位 |
| state/cache/bb | B/C/E | 轉換／工具快取混合；副檔名可見素材、二進位與工具輸出，不假設刪除後自動完整重建 | OPEN：未唯一定位 |
| state/cache/b7 | B/C/E | 轉換／工具快取混合；副檔名可見素材、二進位與工具輸出，不假設刪除後自動完整重建 | OPEN：未唯一定位 |
| state/cache/b3 | B/C/E | 轉換／工具快取混合；副檔名可見素材、二進位與工具輸出，不假設刪除後自動完整重建 | OPEN：未唯一定位 |
| state/cache/ad | B/C/E | 轉換／工具快取混合；副檔名可見素材、二進位與工具輸出，不假設刪除後自動完整重建 | OPEN：未唯一定位 |
| state/cache/ac | B/C/E | 轉換／工具快取混合；副檔名可見素材、二進位與工具輸出，不假設刪除後自動完整重建 | OPEN：未唯一定位 |
| state/cache/aa | B/C/E | 轉換／工具快取混合；副檔名可見素材、二進位與工具輸出，不假設刪除後自動完整重建 | OPEN：未唯一定位 |
| state/cache/a9 | B/C/E | 轉換／工具快取混合；副檔名可見素材、二進位與工具輸出，不假設刪除後自動完整重建 | OPEN：未唯一定位 |
| state/cache/a8 | B/C/E | 轉換／工具快取混合；副檔名可見素材、二進位與工具輸出，不假設刪除後自動完整重建 | OPEN：未唯一定位 |
| state/cache/a7 | B/C/E | 轉換／工具快取混合；副檔名可見素材、二進位與工具輸出，不假設刪除後自動完整重建 | OPEN：未唯一定位 |
| state/cache/a6 | B/C/E | 轉換／工具快取混合；副檔名可見素材、二進位與工具輸出，不假設刪除後自動完整重建 | OPEN：未唯一定位 |
| state/cache/a5 | B/C/E | 轉換／工具快取混合；副檔名可見素材、二進位與工具輸出，不假設刪除後自動完整重建 | OPEN：未唯一定位 |
| state/cache/a3 | B/C/E | 轉換／工具快取混合；副檔名可見素材、二進位與工具輸出，不假設刪除後自動完整重建 | OPEN：未唯一定位 |
| state/cache/a1 | B/C/E | 轉換／工具快取混合；副檔名可見素材、二進位與工具輸出，不假設刪除後自動完整重建 | OPEN：未唯一定位 |
| state/cache/a0 | B/C/E | 轉換／工具快取混合；副檔名可見素材、二進位與工具輸出，不假設刪除後自動完整重建 | OPEN：未唯一定位 |
| state/cache/9f | B/C/E | 轉換／工具快取混合；副檔名可見素材、二進位與工具輸出，不假設刪除後自動完整重建 | OPEN：未唯一定位 |
| state/cache/97 | B/C/E | 轉換／工具快取混合；副檔名可見素材、二進位與工具輸出，不假設刪除後自動完整重建 | OPEN：未唯一定位 |
| state/cache/91 | B/C/E | 轉換／工具快取混合；副檔名可見素材、二進位與工具輸出，不假設刪除後自動完整重建 | OPEN：未唯一定位 |
| state/cache/8f | B/C/E | 轉換／工具快取混合；副檔名可見素材、二進位與工具輸出，不假設刪除後自動完整重建 | OPEN：未唯一定位 |
| state/cache/8d | B/C/E | 轉換／工具快取混合；副檔名可見素材、二進位與工具輸出，不假設刪除後自動完整重建 | OPEN：未唯一定位 |
| state/cache/88 | B/C/E | 轉換／工具快取混合；副檔名可見素材、二進位與工具輸出，不假設刪除後自動完整重建 | OPEN：未唯一定位 |
| state/cache/87 | B/C/E | 轉換／工具快取混合；副檔名可見素材、二進位與工具輸出，不假設刪除後自動完整重建 | OPEN：未唯一定位 |
| state/cache/82 | B/C/E | 轉換／工具快取混合；副檔名可見素材、二進位與工具輸出，不假設刪除後自動完整重建 | OPEN：未唯一定位 |
| state/cache/80 | B/C/E | 轉換／工具快取混合；副檔名可見素材、二進位與工具輸出，不假設刪除後自動完整重建 | OPEN：未唯一定位 |
| state/cache/7e | B/C/E | 轉換／工具快取混合；副檔名可見素材、二進位與工具輸出，不假設刪除後自動完整重建 | OPEN：未唯一定位 |
| state/cache/7c | B/C/E | 轉換／工具快取混合；副檔名可見素材、二進位與工具輸出，不假設刪除後自動完整重建 | OPEN：未唯一定位 |
| state/cache/7a | B/C/E | 轉換／工具快取混合；副檔名可見素材、二進位與工具輸出，不假設刪除後自動完整重建 | OPEN：未唯一定位 |
| state/cache/79 | B/C/E | 轉換／工具快取混合；副檔名可見素材、二進位與工具輸出，不假設刪除後自動完整重建 | OPEN：未唯一定位 |
| state/cache/73 | B/C/E | 轉換／工具快取混合；副檔名可見素材、二進位與工具輸出，不假設刪除後自動完整重建 | OPEN：未唯一定位 |
| state/cache/72 | B/C/E | 轉換／工具快取混合；副檔名可見素材、二進位與工具輸出，不假設刪除後自動完整重建 | OPEN：未唯一定位 |
| state/cache/70 | B/C/E | 轉換／工具快取混合；副檔名可見素材、二進位與工具輸出，不假設刪除後自動完整重建 | OPEN：未唯一定位 |
| state/cache/6f | B/C/E | 轉換／工具快取混合；副檔名可見素材、二進位與工具輸出，不假設刪除後自動完整重建 | OPEN：未唯一定位 |
| state/cache/69 | B/C/E | 轉換／工具快取混合；副檔名可見素材、二進位與工具輸出，不假設刪除後自動完整重建 | OPEN：未唯一定位 |
| state/cache/63 | B/C/E | 轉換／工具快取混合；副檔名可見素材、二進位與工具輸出，不假設刪除後自動完整重建 | OPEN：未唯一定位 |
| state/cache/62 | B/C/E | 轉換／工具快取混合；副檔名可見素材、二進位與工具輸出，不假設刪除後自動完整重建 | OPEN：未唯一定位 |
| state/cache/60 | B/C/E | 轉換／工具快取混合；副檔名可見素材、二進位與工具輸出，不假設刪除後自動完整重建 | OPEN：未唯一定位 |
| state/cache/5a | B/C/E | 轉換／工具快取混合；副檔名可見素材、二進位與工具輸出，不假設刪除後自動完整重建 | OPEN：未唯一定位 |
| state/cache/54 | B/C/E | 轉換／工具快取混合；副檔名可見素材、二進位與工具輸出，不假設刪除後自動完整重建 | OPEN：未唯一定位 |
| state/cache/51 | B/C/E | 轉換／工具快取混合；副檔名可見素材、二進位與工具輸出，不假設刪除後自動完整重建 | OPEN：未唯一定位 |
| state/cache/4e | B/C/E | 轉換／工具快取混合；副檔名可見素材、二進位與工具輸出，不假設刪除後自動完整重建 | OPEN：未唯一定位 |
| state/cache/47 | B/C/E | 轉換／工具快取混合；副檔名可見素材、二進位與工具輸出，不假設刪除後自動完整重建 | OPEN：未唯一定位 |
| state/cache/46 | B/C/E | 轉換／工具快取混合；副檔名可見素材、二進位與工具輸出，不假設刪除後自動完整重建 | OPEN：未唯一定位 |
| state/cache/42 | B/C/E | 轉換／工具快取混合；副檔名可見素材、二進位與工具輸出，不假設刪除後自動完整重建 | OPEN：未唯一定位 |
| state/cache/3e | B/C/E | 轉換／工具快取混合；副檔名可見素材、二進位與工具輸出，不假設刪除後自動完整重建 | OPEN：未唯一定位 |
| state/cache/3c | B/C/E | 轉換／工具快取混合；副檔名可見素材、二進位與工具輸出，不假設刪除後自動完整重建 | OPEN：未唯一定位 |
| state/cache/34 | B/C/E | 轉換／工具快取混合；副檔名可見素材、二進位與工具輸出，不假設刪除後自動完整重建 | OPEN：未唯一定位 |
| state/cache/32 | B/C/E | 轉換／工具快取混合；副檔名可見素材、二進位與工具輸出，不假設刪除後自動完整重建 | OPEN：未唯一定位 |
| state/cache/30 | B/C/E | 轉換／工具快取混合；副檔名可見素材、二進位與工具輸出，不假設刪除後自動完整重建 | OPEN：未唯一定位 |
| state/cache/2e | B/C/E | 轉換／工具快取混合；副檔名可見素材、二進位與工具輸出，不假設刪除後自動完整重建 | OPEN：未唯一定位 |
| state/cache/29 | B/C/E | 轉換／工具快取混合；副檔名可見素材、二進位與工具輸出，不假設刪除後自動完整重建 | OPEN：未唯一定位 |
| state/cache/1f | B/C/E | 轉換／工具快取混合；副檔名可見素材、二進位與工具輸出，不假設刪除後自動完整重建 | OPEN：未唯一定位 |
| state/cache/1e | B/C/E | 轉換／工具快取混合；副檔名可見素材、二進位與工具輸出，不假設刪除後自動完整重建 | OPEN：未唯一定位 |
| state/cache/1b | B/C/E | 轉換／工具快取混合；副檔名可見素材、二進位與工具輸出，不假設刪除後自動完整重建 | OPEN：未唯一定位 |
| state/cache/19 | B/C/E | 轉換／工具快取混合；副檔名可見素材、二進位與工具輸出，不假設刪除後自動完整重建 | OPEN：未唯一定位 |
| state/cache/14 | B/C/E | 轉換／工具快取混合；副檔名可見素材、二進位與工具輸出，不假設刪除後自動完整重建 | OPEN：未唯一定位 |
| state/cache/0c | B/C/E | 轉換／工具快取混合；副檔名可見素材、二進位與工具輸出，不假設刪除後自動完整重建 | OPEN：未唯一定位 |
| state/cache/0b | B/C/E | 轉換／工具快取混合；副檔名可見素材、二進位與工具輸出，不假設刪除後自動完整重建 | OPEN：未唯一定位 |
| state/cache/07 | B/C/E | 轉換／工具快取混合；副檔名可見素材、二進位與工具輸出，不假設刪除後自動完整重建 | OPEN：未唯一定位 |
| state/cache/05 | B/C/E | 轉換／工具快取混合；副檔名可見素材、二進位與工具輸出，不假設刪除後自動完整重建 | OPEN：未唯一定位 |
| state/cache/04 | B/C/E | 轉換／工具快取混合；副檔名可見素材、二進位與工具輸出，不假設刪除後自動完整重建 | OPEN：未唯一定位 |
| state/cache/03 | B/C/E | 轉換／工具快取混合；副檔名可見素材、二進位與工具輸出，不假設刪除後自動完整重建 | OPEN：未唯一定位 |
| state/asset-audit | C/E 或 OPEN | 工具／測試產出、原始擷取與參考，不能僅從目錄名推定可重建 | OPEN：未唯一定位 |
