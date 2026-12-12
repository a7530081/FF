# xdef-dt-3 STATUS (2026-12-13)

Engineering data only. Nothing was played in the client; no game, server, listener, dotnet build or git write; main tree untouched except this folder. Build ran in scratch outside the repo (overlay = blk-npcs-dt patch applied in scratch).

## Result (MEASURED, register.json / check.py output)
- 41 definitions for slice 3 of 3 of the 125-quest 金曦 chain (positions 85-125, 70480 前進永護塔頂層 .. 70909 迎向明日的路標; builder asserts first/last/count from data/story/msq/chain.json), as NEW files `data/original-client/quests/e28-xdef-dt-3/<id>.json` + `scenes/<id>.json` + `register.json` + `check.py` + `test_check.py`. Patch `0001-e28-xdef-dt-3.patch`, 85 files, sha256 2c69617890acafbfc6bc5f3006dd36c557bd128ff08e69b789f036adbac31578; `git apply --check` OK on live tree HEAD f9c044d8; applied copy in scratch: check.py 0 problems, test_check.py 0 failures (all in-memory mutations caught).
- Same pipeline and file schema as xdef-dt-1/xdef-dt-2 (side-north pipeline build_record/build_one: steps, ENpc/EObj placement with Level row + NPC-table presence, scene dispatch per step, items, event objects, kill slots, duties/QB by id, capability tokens, level, previous).
- Definition status: complete (no open datum) 8: 70480 70482 70484 70780 70784 70838 70839 70841. The other 33 carry 187 open items: scene-pin-open 142 (scene dispatch is order-dp candidate only), eobj-not-placed 33 (Level row of the EObj matches no instance in the territory table), kill-name-open 5, todo-trigger-open 5, quest-battle-row-missing 1, npc-not-placed 1.
- Scene confidence (all 41 quests): join 730, order-dp 354, structure 82, order-exact 66.
- Capabilities: closed (not served) eobj-interact 19 quests, instance-duty 5, event-enemies 4, quest-battle 1, emote 1; 16 quests have none. Served set read at build time: cutscene, guild-join, hand-over, scene-zone-move.
- Duties by id (not authored): 70481 IC 93 + 20096, 70495 IC 95 + 20095, 70782 IC 100, 70840 IC 101 + 20100, 70907 IC 102 + 20104; QB 70785 = 5081.
- Slice problems: 67150, 67181 (Heavensward) and 68498 (Stormblood) are not in this expansion/slice; recorded in register.json knownProblems. No join/branch inside the slice; only external prerequisite 70289.

## Exact missing data (MEASURED, each also in the quest file's definition.open)
- 70785: QuestBattle 5081 has no row in the installed QuestBattle sheet (rows 1-200 only).
- 70486 (BNpcBase 17704), 70487 (17705): BNpcName not determinable (no text macro, listener, enemy-binding, spawn capture). 70842 (18476): ambiguous, candidates 艾倫維爾 12489 and another; 70902 (18915): candidate-unique-text-name only. Kept unbound per the enemy-name rule.
- 70837 todo 3, 70900 todo 2 (and 3 more): generic target 5000000 with no Level/BNpcBase listener row and no area row; completion condition only in the client script.
- 70908: area-target ENpc 1054612 古魯加 has no Level row (blk-npcs-dt STATUS: withheld ids 1210-1213, 1221, 1244, 1312 have no Level attribution; those territories hold the eobj-not-placed items where applicable).
- eobj-not-placed (33): e.g. 70486 EObj 2013773 老化的控制裝置 Level rows [10396025, 10396029] not an instance in the territory table; interaction point unknown.
- Scene dispatch (which scene for which actor and sequence) is the large gap: 142 pins open; shortest measurement is playing the quest on the local server and recording the scene the client opens per (actor, sequence).

## Labels
MEASURED: names, levels, previous chains, Level-row placement, table presence, step types, scene-script structure, capability tokens, served set. INFERRED: order-dp scene candidates (never marked pinned), enter-area -> eobj-interact capability. OPEN: everything listed above; none of it is client-verified.
