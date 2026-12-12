# xdef-ew-3 STATUS (engineering data; nothing seen in the client, no game/server/listener run)
Slice: 曉月 positions 79-117, 69971..70070 (39 quests; split 39/39/39/38 as x-ew-3; chain = data/story/msq/chain.json, 155 quests). Known slice problems 67150, 67181, 68498 are Heavensward/Stormblood ids not in this chain: none falls in this slice (register.slice.knownProblems). No Dawntrail (金曦, 125 quests) content here.
Builder: build_xdef_ew_3.py (adapted from siblings xdef-ew-2/-4: side-north pipeline build_quest_steps + build_scenes + Lua hook cross-check; run with the blk-npcs-ew patch applied in scratch as NPC overlay). One local fix: a pipeline step with seq=None (the QUESTBATTLE placeholder of 70000) is no longer used as a step key; the QB stays in instances.questBattles with an open item.
## MEASURED (files / sheets)
- 39 definitions: level, previous chain, issuer/receiver, step targets; 239/239 ENpc step targets resolve to blk-npcs-ew rows (status ok, base+instance matched) for 23 territories; 156 and 351 are in the repo already.
- Scene dispatch over 1069 interactions: join 599, structure 78, order-exact 39 (all pinned, INFERRED from client Lua static structure, never played); order-dp 353 (candidates only, listed in scenes/<id>.json).
- Closed capabilities (quests): eobj-interact 21, event-enemies 9, instance-duty 4, quest-battle 2. 70 zone-not-served gates (23 of 25 territories absent from served-index). Duties/QB by id only: CFC 787 (69973), 786+790 (69985), 792+796 (70000), 70065 duty; QB 5049 (69975), 5047 (70000).
## OPEN (exact datum in each definition's definition.open[]; 386 items)
- scene-pin-open 371: interactions that are order-dp only; needs client observation or a stronger script pin.
- kill-name-open 8: BNpcName for BNpcBase 13983 (69979, Level row 8950446), 13982/13981/13980 (69983, rows 8950544/8950546/8950548), 14002 (69990, row 8954003, candidate-unique-text-name only, not bound), 14000/14001/13999 (69995, rows 8954035/8954036/8954037). Searched: enemy-bindings.json, spawns, quest-battles, sheets; world-evidence-pack bounded grep: no hit. Not bound from ToDo text or models.
- kill-target-open 2 (69984 seq 6, 69999 seq 4: todo has no BNpcBase listener row), step-completion-open 3 (69974 seq 2, 69976 seq 2, 69988 seq 3: special zone-arrival listener, completion rule unmeasured), quest-battle-data 2 (QB 5049, 5047: no data file, no QuestBattle sheet row).
- Definition-complete (0 open): 70062, 70064, 70070.
- 70062 requires 70000 (duty 終結之戰 + QB 5047) so it is unreachable until those exist.
## INFERRED / not done
- Event-copy territories (1027 1029 1030 1056) hold few NPCs by nature; placements there are whatever blk-npcs-ew attributes.
- Web search not used (every datum came from local sheets/scripts).
## RAN
builder (about 15 s), check.py 0 errors (with and without --npc-root), test_check.py all planted mistakes caught, git apply --check from repo root OK, applied in a fresh scratch repo (43 files at top level incl. scenes/). Not run: game, server, dotnet, run-suites.
