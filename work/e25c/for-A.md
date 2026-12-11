# E25-C → E25-A requests and install notes (2026-12-09)

E25-C did offline data work only: it did not start the game, fronts or listeners, and changed no A-owned file. Everything here is an engineering check; none of it was played in the client.

## 1. Installed files (please restart the front at a quiet point; no hot reload is assumed)

| when (+08:00) | file | change |
|---|---|---|
| 04:17:05–04:17:09 | data/original-client/quests/scenes/<q>.json, 207 files | Refined scene maps (IC-E25C-SCENE-2). Backups: work/e25c/out/scenes-before/. Per-interaction keys added: e25cPrevious, e25cCandidate, e25cCreated, e25cCompletesBy, plus a top-level e25cStaticRefinement block. |
| — | scenes of the listed quests 65598, 65621, 65659, 65660, 65752 | **NOT replaced**, because the front already plays them. The refined versions are in work/e25c/out/scenes/<q>.json. Swap them in only after a live check, if you want them. |
| 04:17:09 | data/original-client/npcs/{180,198,204,205,210,212,331,335,351,395,418,1053}.json | **New** territory placement files. No existing file was overwritten. Ten of them are the lane-world-data build (MERGE.md step 1, previously uninstalled). 351 (石之家, l1e1) and 395 (r1e2) were built by build_npcs_world.build(T) in 'single' mode. bridge_front._events_build now finds an NPC file for these territories. |
| 04:18:43 | data/original-client/quests/playable.json | 123 → 164 quests. Backup: work/e25c/out/playable-before-e25c.json. The 123 earlier entries are byte-identical apart from `order`, `needsTestGrant` and `prerequisitesInList`, which were recomputed over the larger list. 17 test grants were dropped or shortened and none were added: 65621, 66104, 65659, 66105, 65660, 66106, 65998, 65564, 66131, 65866, 66273, 66310, 66491, 66516, 65598, 67214 and 67636. Some prerequisites now count as listed even though they are listed-held, for example 65575 and 66130 (cutscene), so the front still cannot complete them. No code in src/ or work/original-client-run reads these two keys (grep), so this is metadata only. 65637 fails the current gates but stays listed with an `e25cKept` note. All 41 new quests need only the capabilities in ClientQuests.FrontServedCapabilities (32 need none, 5 need hand-over, 4 need scene-zone-move). The E25-B enrichment was re-applied. |
| 04:18:43 (data-ready again at 04:26:40) | data/original-client/quests/{data-ready,definitions,playable-blocked,playable-before-after,coverage-arr}-e25c.json | New files that nothing in the front loads. |
| 04:06–04:17 | data/original-client/quests/{kill-bindings,npc-placements-e25c,spawn-groups-e25c,dependency-e25c}.json | New data files that nothing in the front loads yet (see section 2). |

## 2. Front capabilities and the data each one needs

data-ready-e25c.json lists 70 quests that pass every data gate but are not listed, because the front does not serve one of their capabilities yet (rule R0). Counts of quests per missing capability:

- **cutscene (29)**: the scene maps mark isCutscene, and scene_flow needs to play them.
- **event-enemies (18), which also wait for a rules change on my side**: QuestCatalog.Load rejects a kill without a ToDo counter, so these entries carry `waitsForRules` in data-ready-e25c.json. ToDo-255 kill listeners are monsters the quest itself spawns.
  - Placements: spawn-groups-e25c.json, from TC Level rows of Type 9, where Object = BNpcBase. Each placement carries a position, a spawnAtSeq/despawnAtSeq window and a TC-verbatim BNpcName.
  - Step completion: K1 means no talk target in the step, so the step completes when the spawned enemies are killed (INFERRED from Sapphire 66054 onBNpcKill). This needs the front to spawn the group when the sequence starts and report the kills.
- **eobj-interact (14)**: the scene maps hold the EObj targets.
- **instance-duty (14)**: the step advances on DutyCleared (IC-E25C-SCENE-1). The cfcIds needed are 2, 4, 8, 15, 27, 56, 57, 58, 59, 60, 61, 72, 77, 79 and 84. The list is in `definitions-e25c.json` quests[].instances.
- **quest-battle (13)**: the entry comes from the scene map's startsQuestBattle interaction, at rank 2 or better.

## 3. Minimal live measurement list (R7)

The full list is in work/e25c/live-scene-list.md (also work/e25c/out/live-scene-list.json). It covers 103 quests and 344 interactions, and only quests whose *only* blocker is the order-dp scene mapping, so measuring them makes the quest data-complete.

Measure these first; each is the first blocker of a route or class chain:
- 65643 歡迎來到海洋之都: the Limsa start, seq 1, talk to 1002732 古雷海法爾.
- 65582 雙眼與單弓 (ARC).
- 65849 豪傑的試練與責任 (MRD).
- 66090 堅若磐石 (PGL).

Why static analysis stops here (MEASURED-static): in these sequences the Lua event table has more scene units than events (458 cases), or the units fall between the 'ae' and 'all' counts (48 cases). The order rule F2 cannot place them one-to-one. Other unpromoted candidates are the changed/created assignments that Sapphire 3.3 does not confirm.

Also please check the EVENTACTION follow-ups. Sapphire 3.3 plays the _EVENTACTIONOK scene before the main scene in 6 of the 18 define cases. Which order the client expects is OPEN.

## 4. K2 OPEN (28 quests)

In these steps there are event enemies AND a talk target. Whether the kills are required before the talk counts is OPEN. Live check: does the talk scene play, and does the step advance, without killing the spawned group?

The quests: 65589, 65900, 66002, 66154, 66157, 66311, 66314, 66335, 66422, 66446, 66726, 69398, 69419, 65994, 66629, 66630, 66637, 67249, 67255, 65800, 66604, 66605, 66606, 67225, 66601, 67562, 65682, 65768.

## 5. Answer to the open 66134 → 67213 question

MEASURED-static, from the Quest sheet:
- 66134 斬不斷的恐懼 is JobWar580_00598, a Warrior Lv58 quest.
- Its prerequisite 67213 若隱若現的希望 is JobWar561_01677, Warrior Lv56, which follows 66132.

Neither is a Black Mage quest, and both are outside the Lv1–50 scope. No change is needed.

## 6. Your test that now fails

`work/original-client-run/test_event_flow.py:863` asserts `len(plans.quests) == 123`. The installed list has 164: the 123 earlier quests plus 41 new ones. The `old32 <= set(...)` part still holds. Please update the count; I did not edit your file. To roll back, restore work/e25c/out/playable-before-e25c.json.

## 7. Re-runs

The tools are pinned to work/e25c/out/playable-before-e25c.json:
- `build_playable_e25c.py` reads it as "before".
- `scene_event_order.py apply --write` reads it as the held list.

So a re-run judges the 41 added quests again instead of keeping them. A re-run on 2026-12-09 reproduced playable.json byte for byte.
