# xdef-ew-2 STATUS (engineering data; nothing seen in the client, no server/game run)
Slice: 曉月 positions 40-78, 69932..69970 (39 quests; same split 39/39/39/38 as x-ew-2; chain from data/story/msq/chain.json). Known problems 67150, 67181, 68498 are Heavensward/Stormblood ids not in this chain: none falls in this slice (register.slice.knownProblems).
Builder: build_xdef_ew_2.py (adapted from sibling xdef-ew-1: side-north pipeline build_quest_steps/build_scenes + Lua hook cross-check; run with blk-npcs-ew patch applied in scratch as NPC overlay). Output patch: 0001-e28-xdef-ew-2.patch (81 new files: 39 definitions, 39 scene maps, register.json, check.py, test_check.py).
## MEASURED
- 39 definitions with steps, level, previous chain, issuer/receiver, step-target ENpc placements. All 240 ENpc step targets resolve to rows in the blk-npcs-ew tables (status ok, instanceId matched or INFERRED single row, labelled) for territories 813 819 844 957 958 959 961 962 963 987 1024 1031.
- Items/EventItems, rewards, cutscene ids, zone params, kill targets with BNpcName binding status; duties/QB referenced by id only (69934 CFC 802, 69945 CFC 789, 69968 QB 5046).
- Closed capabilities (counts of quests): eobj-interact 21, event-enemies 14, instance-duty 2, emote 2, quest-battle 1; served = cutscene, guild-join, hand-over, scene-zone-move.
- Scene dispatch confidence over 984 interactions: join 400, order-dp 475 (candidate only), structure 79, order-exact 30 (INFERRED from script, never played).
- 58 zone-not-served gates (served-index has none of the 16 territories; npc tables now exist for 12 of them).
## OPEN (exact datum is in each definition's definition.open[]; 543 items)
- scene-pin-open 501: interactions whose scene is only order-dp (candidate scene run listed); needs client observation or a stronger script pin.
- kill-name-open 23 (BNpcBase ambiguous/unresolved BNpcName, e.g. 14076 = 幻影 ids 7400/8370; candidates listed), kill-target-open 10 (todo text with no BNpcBase listener row), kill-placement-open 3 (69957 no Level row).
- step-completion-open 5 (69932 seq2, 69938 seq4, 69956 seq2/5, 69961 seq6: special listener, completion rule unmeasured).
- quest-battle-data 1: 69968 QB 5046 has no data/original-client/quest-battles/5046.json and no QuestBattle row.
- duty territories 992 970 1014 1028 have no NPC rows by nature (arenas).
- Only 69937 and 69965 are definitionComplete (0 open); still unplayed.
## RAN
builder (12 s), check.py 0 errors, test_check.py 16/16 mutations caught, git apply --check from repo root OK. Not run: game, server, dotnet, suites.
