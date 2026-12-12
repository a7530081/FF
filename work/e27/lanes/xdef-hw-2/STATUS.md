# STATUS xdef-hw-2 (Heavensward main story slice 2 of 4, stations 36-70, 35 quests 67151..67181 incl. 67529-67532)

Nothing here was played in the original client; scene order is derived from the decoded Lua only.

## MEASURED (re-read by the checker from the sheets and decoded scripts on every run)
- Slice: ScenarioTree order (Column6, Column0, id), divmod(138,4) sizes 35/35/34/34, slice 2 = ordered[35:70]. Neighbours are 67150 (x-hw-1 last) and 67182 (x-hw-3 first). 67181 is defined here (it was "uncovered"). 67150 is not in this slice (x-hw-1). 68498 is Quest sheet row 68498 (冒險邀請), Expansion 2 (not 1), not Heavensward: it is not here either. The 35:70 bounds deliberately replace x-hw-2's own 34:69 (that is the 67150 / 67181 fix).
- Neighbour ids: work/e27/lanes/x-hw-1 FINAL ids end at 67150; x-hw-3 FINAL ids start at 67182 (previousSliceLast 67181).
- Names, level, previous quests + join, issuer/receiver, Level rows, gil/expFactor, NPC names (ENpcResident), EObj names (EObjName), ToDo levels: all re-read from the TC sheets (checker).
- 125 NPC targets: 122 have an npcs-table row (103 quest-gated, 19 standing); 3 do not (see OPEN). 28 EObj targets all have Level rows. 27 kill slots (enemy-bindings.json): Level type 9 with Object == BNpcBase checked.
- Territory tables: all of 131 133 140 212 351 398 400 401 418 419 428 433 462 present (398 400 401 419 428 433 462 only via blk-npcs-hw, sha256 b45b64bb...); 432 458 461 1064 1065 1066 are instance/battle territories without an npcs table (not expected).
- Duties by id: CFC 86 (67152), 37 (67153), 39 (67170), 34 (67176); quest battles 109 (67175), 107 (67180). Duty state from c5-hw-duties: 37/39/34 registered-inert, 86 held.
- Scene maps: 35 files; 372 interactions structure/order-exact, 140 order-dp. Every scene of every script is assigned or listed in unusedScenes; no scene twice (checker).
- Capability tokens used (all e25d vocabulary): cutscene 22 quests, eobj-interact 16, event-enemies 6, hand-over 5, instance-duty 4, quest-battle 2, scene-zone-move 4.

## INFERRED (never client-observed)
- Scene N <-> N-th IsAcceptEvent true branch (script order); hand-over scenes pinned by GetNpcTradeItems (seq, ACTOR) + the only scene calling NpcTrade; speaker keys matched to NPC names; DP alignment otherwise. `confidence` structure/order-exact/order-dp is per interaction; order-dp must be confirmed live.
- Kill BNpcName candidates (BNpcName strings contained in the ToDo text) are recorded as `nameTextCandidates` only, never as a binding.

## OPEN (exact missing datum, per kind; per-quest rows are in each definition's `missing`)
- bnpc-name (27 kill slots in 67151, 67157, 67161, 67162, 67164): BNpcName id of the quest-layer BNpc instance. Not in the local sheets, LGB or captures; the Level row only gives BNpcBase.
- enemy-slots (1, 67152 seq with an enemy-group pseudo listener and no ENEMY layout slot): which enemies appear.
- npc-row (3, 67166): npcs/140.json rows for 琪琪普 (ENpc 1002014, Level 3924793), 丹尼爾 (1002030, Level 2826876), 斯珀提得・梅德烏 (1002047, Level 2828019).
- duty-data (1): no duty file for CFC 86. quest-battle-data (2): quest-battles/109.json and 107.json (enemies sit in blk-qb-enemies, not applied).
- scene-dispatch (30 quests) / scene-trigger (20 quests): EventStart / trigger ids for order-dp pairs and unreferenced scenes are not in any local table.

## Ran
- builder (`build_xdef_hw_2.py --repo-root . --exd <exd> --out <scratch> --npcs-extra <blk-npcs-hw applied in scratch>`), checker 0 errors on the patch applied in a fresh scratch git repo, selftest 14/14 mutations detected, `git apply --check` from the repo root OK, patch has LF only and no __pycache__.
- Never run: game, listeners, run-suites, suite/run.py. Nothing outside work/e27/lanes/xdef-hw-2 was touched.
- Patch: 0001-e28-xdef-hw-2.patch (74 new files: 35 definitions, 35 scene maps, register.json, 3 tools). Duty states: work/e27/lanes/c5-hw-duties/register.json. Selftest: 14/14 mutations detected (check_xdef_hw_2.py --selftest is the test; no separate wrapper).
- make_patch.py in this folder rebuilds the patch from the scratch trees (not part of the patch).
