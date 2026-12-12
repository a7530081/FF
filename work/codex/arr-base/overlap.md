# 八份規格的工作邊界

基準 c7c326c。下列路徑及開關逐份從規格文字擷取，包含範例、測試與唯讀證據。規格描述的實機行為仍待驗。第二輪修補避開這些實作位置，遇到同檔整合需求時另列交接。

## adventurer-intro

相關層為 05 attune、06 場景選擇。

規格所列開關：OF_OPENING、OF_QUEST_TRIAL_CAPS、OF_SCENES_NEW

規格所列檔案（短檔名依規格所在模組解讀）：

- `/Download/remake/data/original-client/quests/intro-tour.json`
- `/Download/remake/src/Reimagined.OriginalFront/Program.cs`
- `/Download/remake/src/Reimagined.OriginalFront/QuestHost.cs`
- `/Download/remake/src/Reimagined.Runs/IntroTour.cs`
- `/Download/remake/src/Reimagined.Runs/RunService.IntroTour.cs`
- `/Download/remake/tests/Reimagined.IntroTour.Checks/Program.cs`
- `/Download/remake/work/e26/tools/check_intro_tour_table.py`
- `/Download/remake/work/original-client-run/event_flow.py`
- `/Download/remake/work/original-client-run/intro_tour.py`
- `/Download/remake/work/original-client-run/test_intro_tour.py`
- `apply-order.md`
- `bridge_front.py`
- `ClientQuests.cs`
- `data/original-client/npcs/*.json`
- `data/original-client/npcs/<T>.json`
- `data/original-client/quests/intro-tour.json`
- `data/original-client/quests/playable.json`
- `data/original-client/quests/scenes/66104.json`
- `data/story/scenes/<id>.json`
- `data/story/scenes/65645.json`
- `definitions-e25d.json`
- `docs/claude/now.md`
- `docs/original-client-play.md`
- `event_flow.py`
- `intro-tour.json`
- `OpeningData.cs`
- `playable.json`
- `Program.cs`
- `quest-exp.json`
- `QuestHost.cs`
- `Quests.Checks/Program.cs`
- `RunService.Quests.cs`
- `SaveStore.cs`
- `scene_flow.py`
- `src/Reimagined.OriginalFront/Program.cs`
- `src/Reimagined.OriginalFront/QuestHost.cs`
- `src/Reimagined.Runs/ClientQuests.cs`
- `src/Reimagined.Runs/IntroTour.cs`
- `src/Reimagined.Runs/RunService.IntroTour.cs`
- `test_event_flow.py`
- `test_scene_flow.py`
- `tests/Reimagined.IntroTour.Checks/Program.cs`
- `tools/claude/check_capabilities.py`
- `work/codex/apply-notes/clones/takeover-*/work/original-client-run/event_flow.py`
- `work/e26/tools/check_intro_tour_table.py`
- `work/original-client-run/event_flow.py`
- `work/original-client-run/intro_tour.py`
- `work/original-client-run/test_intro_tour.py`

## combat-timing

相關層為 10 擊殺、11 與 15 副本。

規格所列開關：OF_HIT_DELAY_S、OF_HIT_RESULT、OF_HIT_TMB、OF_HIT_TMB_CAP_S、OF_HIT_TMB_MIN_S、OF_MOB_CASTBAR、OF_MOB_CASTBAR_CUT_S

規格所列檔案（短檔名依規格所在模組解讀）：

- `/Download/remake/data/original-client/action-hit-frames.json`
- `/Download/remake/src/Reimagined.OriginalFront/Program.cs`
- `/Download/remake/tools/original-client/build_action_hit_frames.py`
- `/Download/remake/work/e26/tools/hit_timing_gate2.py`
- `/Download/remake/work/original-client-run/bridge_front.py`
- `/Download/remake/work/original-client-run/golden/hit-timing-off.json`
- `/Download/remake/work/original-client-run/hit_timing.py`
- `/Download/remake/work/original-client-run/test_hit_timing.py`
- `bridge_front.py`
- `build_action_hit_frames.py`
- `ClientQuests.cs`
- `combat-timing.md`
- `data/original-client/action-hit-frames.json`
- `data/original-client/opcodes-tc-7.3.json`
- `docs/claude/now.md`
- `docs/original-client-play.md`
- `e3_exp.py`
- `golden/hit-timing-off.json`
- `ht.py`
- `monsters.md`
- `MonsterSkills.cs`
- `opcodes-tc-7.3.json`
- `presentation.json`
- `Program.cs`
- `Quests.Checks/Program.cs`
- `scene_flow.py`
- `src/Reimagined.OriginalFront/Program.cs`
- `state/conversion-cache/vfx/actions/presentation.json`
- `test_e24_timing.py`
- `test_event_flow.py`
- `test_hit_timing.py`
- `test_scene_flow.py`
- `tools/engine_route/evidence/vfx/tmb-pap-clock-check.json`
- `tools/engine_route/prepare_action_library.py`
- `tools/original-client/build_action_hit_frames.py`
- `work/e24/tools/hit_timing_gate.py`
- `work/e26/ref/combat-timing.md`
- `work/e26/ref/monsters.md`
- `work/e26/ref/tools/combat-timing_tmb_local.py`
- `work/e26/tools/hit_timing_gate2.py`
- `work/original-client-run/bridge_front.py`
- `work/original-client-run/golden/hit-timing-off.json`
- `work/original-client-run/hit_timing.py`
- `work/original-client-run/test_e24_timing.py`
- `work/original-client-run/test_hit_timing.py`
- `zone_c.py`

## cutscene-flags-arrival

相關層為 06 場景、開場到達點。

規格所列開關：OF_OPENING、OF_OPENING_EXIT、OF_QUEST_CUTSCENE_FLAGS、OF_QUEST_SCENE_FLAGS、OF_SCENES_NEW

規格所列檔案（短檔名依規格所在模組解讀）：

- `_peek2.py`
- `/Download/remake/data/original-client/opening/exits.json`
- `/Download/remake/data/original-client/quests/scene-flags.json`
- `/Download/remake/src/Reimagined.OriginalFront/OpeningExit.cs`
- `/Download/remake/src/Reimagined.OriginalFront/OpeningExitChecks.cs`
- `/Download/remake/src/Reimagined.OriginalFront/Program.cs`
- `/Download/remake/tools/original-client/opening/build_opening_exits.py`
- `/Download/remake/tools/original-client/quests/build_scene_flags.py`
- `/Download/remake/work/original-client-run/bridge_front.py`
- `/Download/remake/work/original-client-run/event_flow.py`
- `/Download/remake/work/original-client-run/opening_exit.py`
- `/Download/remake/work/original-client-run/scene_flag_table.py`
- `/Download/remake/work/original-client-run/test_opening_exit.py`
- `/Download/remake/work/original-client-run/test_scene_flag_table.py`
- `apply-order.md`
- `bridge_front.py`
- `build_opening_exits.py`
- `ClientQuests.cs`
- `cutscene.md`
- `data/original-client/opening/exits.json`
- `data/original-client/quests/scene-flags.json`
- `data/original-client/quests/scenes/<quest>.json`
- `data/original-client/territories-supplement.json`
- `data/story/scenes/<quest>.json`
- `data/story/scenes/65644.json`
- `data/story/scenes/66104.json`
- `docs/gap-ledger.md`
- `event_flow.py`
- `exits.json`
- `markers.json`
- `opening.md`
- `OpeningData.cs`
- `OpeningExit.cs`
- `OriginalFront/Program.cs`
- `playable.json`
- `Program.cs`
- `scene_flow.py`
- `scenes/65644.json`
- `src/Reimagined.OriginalFront/OpeningExit.cs`
- `src/Reimagined.OriginalFront/OpeningExitChecks.cs`
- `src/Reimagined.OriginalFront/Program.cs`
- `src/Reimagined.Server/Territories.cs`
- `state/conversion-cache/territories/<bg>/scene/markers.json`
- `Territories.cs`
- `test_codex_cutscene.py`
- `test_event_flow.py`
- `test_scene_flow.py`
- `tools/original-client/opening/build_opening_exits.py`
- `tools/original-client/quests/build_scene_flags.py`
- `tools/story/build_opening_flow.py`
- `travel_flow.py`
- `work/codex/arr-base/apply-order.md`
- `work/e25c/tools/scene_event_order.py`
- `work/e26/opening-live-steps.md`
- `work/e26/ref/cutscene.md`
- `work/e26/ref/tools/cutscene_sceneflags_peek.py`
- `work/lane-scenes/build_scenes.py`
- `work/original-client-run/event_flow.py`
- `work/original-client-run/event_packets.py`
- `work/original-client-run/opening_exit.py`
- `work/original-client-run/scene_flag_table.py`
- `work/original-client-run/test_codex_cutscene.py`
- `work/original-client-run/test_opening_exit.py`
- `work/original-client-run/test_scene_flag_table.py`
- `work/world-evidence-pack/v2/research_completion/rewards_scripts/normalized/sapphire_quest_methods_all.jsonl`

## duty-packets

相關層為 11、15 與第二輪副本通關。

規格所列開關：OF_DUTY、OF_DUTY_FINDER_STATES、OF_DUTY_WIRE、OF_OPENING、OF_OPENING_TESTAID_EXIT

規格所列檔案（短檔名依規格所在模組解讀）：

- `/Download/remake/src/Reimagined.OriginalFront/DutyHost.cs`
- `/Download/remake/src/Reimagined.OriginalFront/Program.cs`
- `/Download/remake/tests/Reimagined.Duty.Checks/OpeningRefusalChecks.cs`
- `/Download/remake/work/original-client-run/bridge_front.py`
- `/Download/remake/work/original-client-run/duty_director.py`
- `/Download/remake/work/original-client-run/duty_finder.py`
- `/Download/remake/work/original-client-run/duty_wire.py`
- `/Download/remake/work/original-client-run/test_duty_finder.py`
- `/Download/remake/work/original-client-run/test_duty_wire.py`
- `/Download/remake/work/original-client-run/zone_c.py`
- `apply-order.md`
- `bridge_front.py`
- `ClientDuties.cs`
- `docs/original-client-play.md`
- `duty_director.py`
- `duty_flow.py`
- `Duty.Checks/Program.cs`
- `duty.md`
- `DutyHost.cs`
- `e3_exp.py`
- `findings.md`
- `opening-live-steps.md`
- `OriginalFront/Program.cs`
- `play.md`
- `Program.cs`
- `protocol-map.md`
- `Territories.cs`
- `test_*.py`
- `test_duty_director.py`
- `test_duty_flow.py`
- `tests/Reimagined.Duty.Checks/OpeningRefusalChecks.cs`
- `TravelHost.cs`
- `work/e26/ref/duty.md`
- `work/e26/ref/protocol-map.md`
- `work/lane-instance-wire/findings.md`
- `work/original-client-run/duty_finder.py`
- `work/original-client-run/duty_wire.py`
- `work/original-client-run/test_duty_finder.py`
- `work/original-client-run/test_duty_wire.py`
- `zone_c.py`

## limsa-65643-testplay

相關層為 06、場景觀察清單。

規格所列開關：OF_DUTY、OF_OPENING、OF_OWNER_TEST、OF_QUEST_TEST_AID、OF_QUEST_TRIAL、OF_SCENE_PROBE、OF_SCENES_NEW、OF_TRAVEL

規格所列檔案（短檔名依規格所在模組解讀）：

- `/Download/remake/data/original-client/quests/trial/65643.json`
- `/Download/remake/data/original-client/quests/trial/scenes/65643.json`
- `/Download/remake/src/Reimagined.OriginalFront/Program.cs`
- `/Download/remake/src/Reimagined.OriginalFront/QuestTrial.cs`
- `/Download/remake/tests/Reimagined.QuestTrial.Checks/Program.cs`
- `/Download/remake/work/original-client-run/bridge_front.py`
- `/Download/remake/work/original-client-run/quest_trial.py`
- `/Download/remake/work/original-client-run/scene_probe.py`
- `/Download/remake/work/original-client-run/test_quest_trial.py`
- `/Download/remake/work/original-client-run/test_scene_probe.py`
- `<temp>/of-quest-trial/playable.json`
- `bridge_front.py`
- `build_playable_e25d.py`
- `build_scenes.py`
- `ClientQuests.cs`
- `data/original-client/npcs/181.json`
- `data/original-client/quests/playable.json`
- `data/original-client/quests/scenes/65643.json`
- `data/original-client/quests/trial/65643.json`
- `data/original-client/quests/trial/scenes/65643.json`
- `data/story/scenes/65643.json`
- `definitions-e25d.json`
- `dir>/scene-probe.jsonl`
- `e3_exp.py`
- `event_flow.py`
- `markers.json`
- `npcs/181.json`
- `opening-live-steps.md`
- `OriginalFront/Program.cs`
- `Play-Original.ps1`
- `playable-blocked-e25d.json`
- `playable.json`
- `Program.cs`
- `quest-exp.json`
- `QuestHost.cs`
- `scene_flow.py`
- `scene-probe.jsonl`
- `scenes/65643.json`
- `src/Reimagined.OriginalFront/Program.cs`
- `src/Reimagined.OriginalFront/QuestTrial.cs`
- `state/conversion-cache/territories/s1t1/scene/markers.json`
- `test_event_flow.py`
- `test_opening.py`
- `tests/Reimagined.Quests.Checks/Program.cs`
- `tests/Reimagined.QuestTrial.Checks/Program.cs`
- `trial/scenes/<id>.json`
- `work/e25d/tools/build_playable_e25d.py`
- `work/e26/opening-live-steps.md`
- `work/lane-scenes/build_scenes.py`
- `work/original-client-run/quest_trial.py`
- `work/original-client-run/scene_probe.py`
- `work/original-client-run/test_quest_trial.py`
- `work/original-client-run/test_scene_probe.py`

## range-packets-rooms

相關層為 08 物件、14 事件 NPC。

規格所列開關：OF_DUTY_EOBJ_BYTE2、OF_NPC_EOBJ、OF_OPENING、OF_QUEST_RANGE、OF_QUEST_RANGE_FALLBACK、OF_ROOM_WARP、OF_ROOM_WARP_COND、OF_ROOM_WARP_NPC、OF_ROOM_WARP_SPAWN

規格所列檔案（短檔名依規格所在模組解讀）：

- `/Download/remake/data/original-client/quests/range-triggers.json`
- `/Download/remake/data/original-client/travel/room-warps.json`
- `/Download/remake/src/Reimagined.OriginalFront/Program.cs`
- `/Download/remake/src/Reimagined.OriginalFront/QuestHost.cs`
- `/Download/remake/src/Reimagined.OriginalFront/RoomWarpHost.cs`
- `/Download/remake/src/Reimagined.Runs/RunService.QuestRange.cs`
- `/Download/remake/tests/Reimagined.QuestRange.Checks/Program.cs`
- `/Download/remake/tests/Reimagined.RoomWarp.Checks/Program.cs`
- `/Download/remake/tools/original-client/quests/build_range_triggers.py`
- `/Download/remake/tools/original-client/travel/build_room_warps.py`
- `/Download/remake/work/original-client-run/bridge_front.py`
- `/Download/remake/work/original-client-run/range_flow.py`
- `/Download/remake/work/original-client-run/room_warp.py`
- `/Download/remake/work/original-client-run/test_range_flow.py`
- `/Download/remake/work/original-client-run/test_room_warp.py`
- `/Download/remake/work/original-client-run/zone_c.py`
- `395.json`
- `bridge_front.py`
- `class-*.json`
- `ClientQuests.cs`
- `data/original-client/quests/range-triggers.json`
- `data/original-client/travel/room-warps.json`
- `data/territories/served-index.json`
- `definitions-e25d.json`
- `docs/original-client-play.md`
- `duty_flow.py`
- `event_flow.py`
- `event_packets.py`
- `FieldWorld.cs`
- `local_excel.py`
- `msq-arr.json`
- `npcs/<id>.json`
- `npcs/140/156/212/351.json`
- `playable.json`
- `Program.cs`
- `QuestHost.cs`
- `range-triggers.json`
- `room-warps.json`
- `RunService.cs`
- `RunService.Quests.cs`
- `scene_flow.py`
- `served-index.json`
- `src/Reimagined.OriginalFront/RoomWarpHost.cs`
- `src/Reimagined.Runs/RunService.QuestRange.cs`
- `state/conversion-cache/territories/<bg>/scene/markers.json`
- `Territories.cs`
- `territories.json`
- `test_range_flow.py`
- `tools/job_audit/local_excel.py`
- `tools/original-client/quests/build_range_triggers.py`
- `tools/original-client/travel/build_room_warps.py`
- `TravelHost.cs`
- `warps.json`
- `work/e26/ref/eobj-area.md`
- `work/e26/ref/protocol-map.md`
- `work/original-client-run/range_flow.py`
- `work/original-client-run/room_warp.py`
- `work/original-client-run/test_range_flow.py`
- `work/original-client-run/test_room_warp.py`
- `zone_c.py`

## stations-5-16

相關層為 05 至 16、三城站序。

規格所列開關：OF_NPC_EOBJ、OF_NPC_SPAWN、OF_OWNER_TEST、OF_QUEST_ALLOW_HANDOVER、OF_QUEST_TEST_AID、OF_QUEST_TRIAL、OF_QUEST_TRIAL_EOBJ_BYTE2、OF_QUEST_TRIAL_EOBJ_EVENT、OF_QUEST_TRIAL_QUESTS、OF_SCENES_NEW

規格所列檔案（短檔名依規格所在模組解讀）：

- `/Download/remake/data/original-client/quests/trial-overlay.json`
- `/Download/remake/src/Reimagined.OriginalFront/Program.cs`
- `/Download/remake/src/Reimagined.OriginalFront/QuestHost.cs`
- `/Download/remake/src/Reimagined.OriginalFront/QuestTrialHost.cs`
- `/Download/remake/tests/Reimagined.QuestTrial.Checks/Program.cs`
- `/Download/remake/work/e26/tools/build_trial_overlay.py`
- `/Download/remake/work/original-client-run/bridge_front.py`
- `/Download/remake/work/original-client-run/event_flow.py`
- `/Download/remake/work/original-client-run/quest_trial.py`
- `/Download/remake/work/original-client-run/test_quest_trial.py`
- `07-quest-battle/live-checklist.md`
- `09-event-enemy/live-checklist.md`
- `AGENTS.md`
- `bridge_front.py`
- `ClientQuests.cs`
- `data/original-client/npcs/<territory>.json`
- `data/original-client/quests/definitions-e25d.json`
- `data/original-client/quests/playable.json`
- `data/original-client/quests/trial-overlay.json`
- `definitions-e25d.json`
- `docs/original-client-play.md`
- `duty_director.py/duty_flow.py`
- `event_flow.py`
- `event_packets.py`
- `FieldWorld.QuestSpawns.cs`
- `gate-inventory-5-16.md`
- `inventory_flow.py`
- `live-batch.md`
- `playable.json`
- `Program.cs`
- `quest-battles/<id>.json`
- `quest-status.json`
- `QuestBattles.cs`
- `QuestHost.cs`
- `roadmap.md`
- `RunService.cs`
- `RunService.Quests.cs`
- `scene_flow.py`
- `scenes/66086.json`
- `spawn-groups-e25d.json`
- `spawns/148.json`
- `src/Reimagined.OriginalFront/QuestTrialHost.cs`
- `src/Reimagined.Runs/ClientQuests.cs`
- `src/Reimagined.Server/FieldWorld.QuestBattle.cs`
- `test_event_flow.py`
- `test_quest_trial.py`
- `test_scene_flow.py`
- `tests/Reimagined.Quests.Checks/Program.cs`
- `tools/claude/check_capabilities.py`
- `tools/job_audit/check_enemy_names.py`
- `trial-overlay.json`
- `work/codex/arr-base/README.md`
- `work/e26/apply-stack-log.json`
- `work/e26/ref/duty.md`
- `work/e26/ref/eobj-area.md`
- `work/e26/ref/quest-battle-enemies.md`
- `work/e26/tools/build_trial_overlay.py`
- `work/original-client-run/event_flow.py`
- `work/original-client-run/quest_trial.py`
- `work/original-client-run/test_quest_trial.py`

## trial-caps

相關層為 12 至 14、試開能力。

規格所列開關：OF_NPC_SPAWN、OF_OPENING、OF_QUEST_ALLOW_HANDOVER、OF_QUEST_TEST_AID、OF_QUEST_TRIAL_CAPS、OF_SCENES_NEW

規格所列檔案（短檔名依規格所在模組解讀）：

- `/Download/remake/src/Reimagined.OriginalFront/Program.cs`
- `/Download/remake/src/Reimagined.OriginalFront/QuestHost.cs`
- `/Download/remake/src/Reimagined.Runs/QuestTrialCapabilities.cs`
- `/Download/remake/tools/claude/check_trial_caps.py`
- `/Download/remake/work/original-client-run/bridge_front.py`
- `/Download/remake/work/original-client-run/quest_trial_caps.py`
- `/Download/remake/work/original-client-run/test_quest_trial_caps.py`
- `bridge_front.py`
- `build_playable_e25d.py`
- `check_capabilities.py`
- `check_trial_caps.py`
- `ClientQuests.cs`
- `definitions-e25d.json`
- `event_flow.py`
- `evidence/jobs/quest-lock-interim.json`
- `Play-Original.ps1`
- `playable.json`
- `Program.cs`
- `QuestHost.cs`
- `RunService.cs`
- `scene_flow.py`
- `src/Reimagined.OriginalFront/Program.cs`
- `src/Reimagined.OriginalFront/QuestHost.cs`
- `src/Reimagined.Runs/ClientQuests.cs`
- `src/Reimagined.Runs/QuestTrialCapabilities.cs`
- `test_event_flow.py`
- `test_opening.py`
- `test_scene_flow.py`
- `tests/Reimagined.Quests.Checks/Program.cs`
- `tools/claude/check_capabilities.py`
- `tools/claude/check_trial_caps.py`
- `tools/claude/tests/test_capabilities.py`
- `work/codex/arr-base/README.md`
- `work/e16/live-batch.ps1`
- `work/e24/quest-tools/build_playable_general.py`
- `work/e24/quest-tools/merge_install.py`
- `work/e25b/tools/quest_coverage_arr.py`
- `work/e25c/tools/build_playable_e25c.py`
- `work/e25c/tools/quest_coverage_e25c.py`
- `work/e25d/tools/build_playable_e25d.py`
- `work/e26/opening-live-steps.md`
- `work/original-client-run/bridge_front.py`
- `work/original-client-run/event_flow.py`
- `work/original-client-run/quest_trial_caps.py`
- `work/original-client-run/test_event_flow.py`
- `work/original-client-run/test_opening.py`
- `work/original-client-run/test_quest_trial_caps.py`
- `zone_c.py`
