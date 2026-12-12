# Lane class-LNC (槍術士) Lv5-30 class quests — STATUS

Base: HEAD 8c857ec (read-only git only). Nothing was run in the client or against a server. Everything below is static reading of local data and the TC sheets.

## Result in one line
All seven LNC class quests in Lv5-30 (65583, 65571, 65679, 65591, 65592, 65974, 65975) need at least one capability the front does not serve (`event_flow.SUPPORTED_CAPABILITIES` = cutscene, guild-join, hand-over, scene-zone-move). So the register has **0 registered, 7 blocked**, each with exact blockers. No quest was force-registered.

## Patches (apply with plain `git apply`; `git apply --check` passes for both together against HEAD, writes nothing)
1. `01-class-lnc-tools.patch` — NEW `tools/e27-class-lnc/class_lnc.py` (builder + checker) and `tools/e27-class-lnc/test_class_lnc.py` (13 tests).
2. `02-class-lnc-data.patch` — NEW `data/original-client/quests/e27-class-LNC/{65583,65571,65679,65591,65592,65974,65975}.json` and `register.json`.
No shared file is edited. Other files in this folder: `codex_compare.py` (my one-off comparison of Codex's LNC entries; not in the patch).

## Switches
Everything is inert: each definition has `enabled:false, registered:false, live:false`; the front does not read the new folder; `register.json` has `enabled:false`. A writer would only move a quest into `registered` when its file shows `missingCapabilities: []`, `gates: []` and `class_lnc.py check` passes.

## What each definition file holds (all quest/NPC/monster names verbatim from local TC data)
Per step: NPCs (id, TC name, territory, Level row, position), event objects with their Level-sheet rows, kill targets (BNpcName id + sheet name + qty/counter + ambient spawn groups), event-enemy Level rows from the Quest listener, scenes; plus quest-battle rows, event items, rewards (EXP factor, items, action), `capabilitiesNeeded`, `missingCapabilities`, `gates`, and a `blockers` list.

## Exact blockers (MEASURED = sheet row / data key; INFERRED; OPEN)
- 65583 無懼的尖槍 Lv5 (prev 65559 or 65754): event-enemies + eobj-interact. seq1 kill 河堤盲頭蟹 (BNpcName 603, base 42): 8 listener Level rows 3776272-3776279 (territory 148, MEASURED); four nest eobj 2000908-911 at Level 3777620/22/23/24 (148; MEASURED, definitions-e25d left them unplaced), item 惡臭的誘餌 2000230; journal says 2 nests: how many count is OPEN. seq3 kill: Level rows 3777647 (飛蠅群, base 41), 3777652 (飛蠅群), 3777654 (base 26 -> 鈍蟾蜍 592, binding INFERRED); stone-tower eobj 2000914/15/16 at Level 3777631/33/35. Gates: steps 2 and 4 have no scene mapping (cutscene 13 = clslnc00110 not placed).
- 65571 / 65679 勇氣之卵石 Lv10 (prev 65583 + 65559 / + 65668): event-enemies + eobj-interact only (no gates). seq1 安樂蜥 (BNpcName 120, base 142) Level rows 3785539 + 3785540, 148, pebble eobj 2000966/2001847 (65679: 2000967/2001849) at Level 3785247/4205431 (4205449 / 3785248); seq2 小頑童 (21, base 21) rows 3785703 + 3785704, eobj 2000917/2001848 (65679: 2000918/2001850). ToDo qty 0 (script counter), so one vs two kills per step is OPEN. Both territories have ambient groups of these names in `spawns/148.json` (reference tier). 65571 gives systemReward 6 (妖怪大辭典), 65679 none (sheet; OPEN whether real).
- 65591 實力的證明 Lv15 (prev 65571 or 65679): event-enemies (seq2 狂怒樹妖 607, base 24, Level row 3790598, territory 152; root eobj 2000919 Level 3790571), **wait-at-location** (seq4 eobj 2000920 = Level 3792999, territory 148, (267.584,-0.583,-253.827); definitions-e25d lists it as unplaced), **quest-battle 7** (territory 237, entry scene 98 via order-dp INFERRED; 12 enemy placements with no BNpcName bound, OPEN). Reward action 貫穿尖 (90).
- 65592 命運的長槍 Lv20 (prev 65591): wait-at-location (seq1 eobj 2000977 Level 3793424, territory 133; seq5 eobj 2000978 Level 3793244 + 2002613 Level 4333226, 152), eobj-interact (seq4 荒亂的庭院 2000089, Level 2263090, 152), quest-battle 8 (territory 238, entry scene 3, dispatch order-dp INFERRED) and 55 (territory 290, no aligned entry; class file says scene 10, INFERRED); scene-zone-move listed. seq3 kill 狂野疣豬 x10 (BNpcName 16, ambient group 152, base 15, Lv20-21) is the only plain kill. Gates: steps 2, 4 order-dp; QB 8 entry order-dp; QB 55 no entry.
- 65974 功勳卓越之人 Lv25 (prev 65592): event-enemies + eobj-interact. seq2 黑蝙蝠 (38) listener row 3783324 repeated 3x (listenerRowCount 3), eobj 2000963 Level 3783340 (152); seq5 interact 米斯塔爾之槍 2000921 Level 3781604 (153); seq8 氣球怪 x6 (ambient 154 group, base 17) with eobj 2001081 that has **no Level row** (OPEN); seq9 紅氣球怪 (613, base 566) Level 3781827 (154), eobj 2000922 Level 3781816; seq10 eobj 2000923 Level 3781817 (same position). Gates: steps 1,3,5,7,10 order-dp.
- 65975 勇氣的證明 Lv30 (prev 65974): eobj-interact (seq1 傷痕累累的長槍 2000924 Level 3818787 + 2001842 Level 4189804, 148; seq2 2001843 Level 4189838, 154) and quest-battle 9 (territory 239, entry scene 3, order-dp) and 10 (territory 240, no aligned entry; class file scene 7, INFERRED). Reward action 猛槍 (85). Gates: QB 9/10 entries, step 2 has no scene mapping, step 1 order-dp.
- Emote: none of the seven quests has an emote step or emote reward (step types present: accept, talk, kill, report, wait-at-location, interact-eobj, quest-battle).
- Quest-battle enemy names: OPEN for QB 7, 8, 55, 9, 10 (the pack gives Level rows and BNpcBase only, no bound BNpcName).

## Codex round2-fixes corrections (work/codex/arr-base/round2-fixes/jobs; stored in register.json `codexNotes`)
- Starter LNC (65716/65668/65559/65754): all checked fields agree with definitions-e25d / playable.json. No correction.
- advance 65583 seq1: Codex target [3776272] vs 8 listener rows 3776272-3776279. seq3: Codex [3777647, 3777654] is **missing 3777652**.
- advance 65571/65679 seq1/2: one row each vs two listener rows per step (3785539+3785540, 3785703+3785704); Count 1 may under-count (OPEN).
- advance 65571 SystemRewards [6] / 65679 [] equals the sheet (asymmetry itself OPEN). 65591 (skill 90, QB 7, entry 98, target 2000920) agrees; 2000920 now has a Level row.
- Data enrichment: `register.eobjLevelRowsMissingInDefinitionsE25d` lists event objects that definitions-e25d marks "unknown" but the Level sheet places (Type 45, Object = eobj id). Only 2001081 stays unplaced.
- spawn-groups-e25d collapses repeated Level rows (65583 seq1 shows 3776272 eight times; 65974 seq2 3783324 three times); the checker reports the uncovered rows as INFO "dataset gap".

## What I ran
- `class_lnc.py build` against the real repo data and TC sheets (read-only) -> the data patch (rebuild reproduces it; compared as JSON).
- `class_lnc.py check` on the applied tree in a scratch copy: with sheets 0 failures, 14 INFO; `--no-sheets` 0 failures, 15 INFO. It verifies quest names/levels/prereqs vs class-LNC-DRG.json, ENpcResident names, BNpcName names of kill targets (603, 41, 592, 120, 21, 607, 613, 16, 17, 38), event-enemy Level rows are Type 9 with Object = BNpcBase, eobj rows are Type 45, ambient spawn groups exist, served-capability set equals `event_flow.py`, register/eligible consistency.
- `test_class_lnc.py`: 13 tests, OK (synthetic offline fixtures; the real-file test passes after apply, skips outside the repo).
- `git apply --check` of both patches against HEAD: passes. Applied to a scratch copy outside the repo only.
- Not run: any repo test suite, the front, any server, `check_enemy_names.py` (nothing registered), the client.

## Needs a live session
Which of 8 crab rows / 2 nests count in 65583; one vs two kills per step in 65571/65679; whether eobj 2001081 exists at runtime; 65592/65975 quest-battle entry scenes and which scene each wait-at-location fires; QB enemy BNpcNames; whether 65679 really omits 妖怪大辭典; actual display names on nameplates (placement->name bindings stay INFERRED).
