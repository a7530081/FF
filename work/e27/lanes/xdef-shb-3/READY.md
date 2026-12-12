# xdef-shb-3 READY (2026-12-13)

## Verdict
ready-data-only. 39 full definitions (all of 69157 .. 69298, chain positions 80-118) plus 39 pipeline scene maps, register.json, a checker and tests, as 81 NEW files (`0001-e28-xdef-shb-3.patch`, `git apply --check` OK at the working tree). Inert until merged: no code hook, no switch. Never seen in the client.

## Switch
None. `OF_SCENES_NEW=1` is the existing switch that makes the front read `scenes/<id>.json`; nothing here is wired to it.

## What it unblocks
- Every quest of the slice now has an exact definition (steps, issuer/receiver/step NPCs bound to Level rows and NPC tables, event objects, kill targets, QuestBattle / instance ids, cutscenes, rewards, capability tokens, journal text, scene pins with confidence). x-shb-3 defined none (territory data missing); with blk-npcs-ew + blk-npcs-shb merged 191/192 step-target NPCs and all 39 issuers and 39 receivers are placed.
- 5 quests have `definition.open == []`: 69158 69171 69175 69210 69298. 92 open items remain in the other 34: 89 scene pins (order-dp candidates), 69185 seq 4 EObj without Level row, 69187 seq 8 enemy group without listener row, 69214 seq 1 area-target NPC 哈森貝特 without Level row.
- New reusable rules (other Shadowbringers/Endwalker lanes can copy from `build_xdef_shb_3.py`): EObj placement through any ToDo Level row or through the single-row-inside-area rule (`ok-area-contained`, INFERRED; requires the table row to sit on the quest's own layer QST_<nativeId prefix>, which holds for all 26 matched rows); community BNpcBase -> BNpcName pair names for kills without a text macro (`pair-unique-community`, from the local xivstats BnpcPairsSimple.json, MIT; check.py needs that file); receiver placement from the script actors when the Quest sheet has none (69213); `area-step-trigger` play gate (no capability token covers entering a type-51 area; range_flow.py exists behind OF_QUEST_RANGE=1, default off, effect OPEN; served-ness not verified); `duty-result` step kind for the pseudo listener 5010000.

## Conflicts with other lanes
- NPC tables must be merged FIRST (the checker compares npcTable claims with the tables): either ew then shb with 7 excluded files (recommended by blk-npcs-shb READY.md) or blk-npcs-shb.patch alone; both measured 0 problems. Applying blk-npcs-shb's full patch over ew fails on those 7 files.
- x-shb-3: superseded (inventory only). It counted area-only steps as closed eobj-interact (29 quests); this lane counts EObj targets only (12 quests) and gates area steps separately (18 steps, 13 quests; zone-arrival and duty-result steps excluded): do not mix the two counts.
- xdef-shb-2 (slice 1): older copy of the builder (no EObj area rule, no pair names, groups label `msq:heavensward` is wrong there). Different folder and quest ids; no file overlap.
- Known slice problems 67150 / 68498 / 67181: not in the Shadowbringers chain, nothing to resolve in this slice (asserted in builder, register `knownProblems`, checker).
- Switch-gated `quest-var-sync` token added by the writer lane to event_flow.py / ClientQuests.cs is ignored here.

## Not playable yet (play gates, per quest in `playGates`)
Closed capabilities: eobj-interact 12 quests, instance-duty 4, event-enemies 5, quest-battle 3, emote 1. Territories not served: 621 813 814 815 818 819 820 822 836 838 844 846 847 863 864 880 881 884 893. QuestBattle data missing: 191 (69167), 192 (69174), 5035 (69218, no QuestBattle sheet row). 18 area-trigger steps (13 quests; served-ness of entering a type-51 area is not verified: range_flow.py is an OF_QUEST_RANGE=1 engineering trial, range-triggers.json has no row for this slice). See STATUS.md.
