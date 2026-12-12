# blk-npcs-hw READY (2026-12-12)

## Verdict
ready-data-only. 19 NPC placement tables, 26 zone lines, 21 aetherytes, a register and an unblock report, as 27 NEW files (0001-e27-blk-npcs-hw.patch; `git apply --check` OK at the working tree; absent at HEAD). Inert until merged; no code hook, no switch. Never seen in the client.

## Merge (integrator)
1. `git apply work/e27/lanes/blk-npcs-hw/0001-e27-blk-npcs-hw.patch` (adds data/original-client/npcs/{397,398,399,400,401,402,419,428,433,455,456,460,462,463,478,507,513,569,636}.json, data/original-client/e27-blk-npcs-hw/*, tools/original-client/e27_blk_npcs_hw/*).
2. Do not also merge work/lane-world-data/out/npcs/419.json (this lane's 419 is a superset, see STATUS "Relation").
3. Wire the supplements only if wanted: the front reads zone lines/aetherytes from data/original-client/travel/*.json (ARR only); the supplements have the same record shape and must be appended or loaded as a second source (not done here).
4. Run `python -I -B -X utf8 tools/original-client/e27_blk_npcs_hw/check.py` (0 problems expected) and test_check.py <repo root>.

## What it unblocks (MEASURED by check.py from data/story/quests projections vs the tables; placement of NPC actors only)
- Heavensward (expansion 1) quests with Level-row NPC actors: 740. All their actors present in an npcs table: 110 at HEAD -> 713 with this patch (603 newly complete).
- The seven the x-hw lanes name as blocked only by NPC data: 67118 (418, 433), 67125 (397, 433), 67132 (401, 433, 419), 67184 (401), 67185 (401, 419), 67186 (419, 418, 428), 67190 (132, 398, 418): every issuer/target/step actor is now a standing row or a quest-gated row naming that quest. unblocks.json lists actor ids per quest.
- x-hw-1 top item (419, 433, 397, 401 tables): done. x-hw-3 territories 398, 399, 401, 402, 419, 428, 433, 463, 478 (+455/456/460/462/507/513/569): done for the NPC-data part. x-hw-2 400/401/419/428/433/458-462: 400, 401, 419, 428, 433, 462 done; 458/459/461 have nothing to place from the sheet.
- Still not enough for a playable quest: scene dispatch, unserved capabilities (event-enemies, eobj-interact, quest-battle, instance-duty), a field/served-index entry for 398/399/400/402, and the client behaviour are other lanes' work.

## Not covered (reported, see STATUS)
No marker cache (layout lgb in the nj4h96 index only; converting = scene bridge on sqpack, outside the rules): 432 436 437 457 559 633 1064-1066 1109-1114 (and the quest-battle ids 456 460 462 507 513 569 only have Level-sheet tables). 458 459 461 479 485 533 592 293: nothing to place from the sheet (their markers are in the canonical file). Offer: an adapter from the reduced nj4h96 scene JSON (EventNPC baseId/pos) if a later lane needs 456/462/507/513/633/duty NPCs.

## Shortest live measurement
Merge, start the front with `--test-career-level 51` on a character that has quest 67117 done, enter 伊修加爾德下層 (418) and walk to 福爾唐家的管家 (Level 5853039): confirms the unchanged 418 path; then zone to 419 (exit 5866230 in zone-lines.json) and check that NPCs of 419 appear and that 67118's 阿爾菲諾 at 福爾唐伯爵府 (433, Level 5852953) spawns after accepting 67118.
