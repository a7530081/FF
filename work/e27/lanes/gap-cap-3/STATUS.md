# E27 lane gap-cap-3 (waiting for a capability, slice 3 of 4)

Engineering data only. Nothing was played, no game, server or listener was started, no git write was made. Labels: MEASURED (file / sheet row read in this run), INFERRED, OPEN.
Base HEAD when built: 70a50a6 (HEAD moved to dfde7bd before the last check; the patch is NEW files only, so it is unaffected).

## Selection (exact predicate, so the integrator can reconcile with gap-cap-1/2/4)
`work/codex/arr-base/quest-status.json` (521 entries): `status == OPEN` and `reason` contains `等待前端能力` or `前端及規則能力清單缺` -> 84 entries, sorted by quest id, keep index % 4 == 2 -> 21 ids:
65591 65621 65659 65691 65850 65905 65923 65958 65995 66087 66106 66292 66346 66425 66588 66595 66620 66626 66635 69389 69410.
Other reason groups (order-dp, K2 kill, name gaps) are not in this lane.

## Covered by another lane (a patch in that lane holds a definition file for the id; nothing done here)
65591 class-LNC, 65850 class-MRD, 65995 job-SCH (and job-SMN), 66588 job-WAR, 66595 job-PLD, 66620 job-WHM, 66626 job-BRD, 66635 job-SCH.
(msq-a/b/c, msq2x-24-25, duty-3 and qb-4 only mention the others as blocked rows or battle data; none holds a definition for them. Re-checked at the end: no sibling patch contains `<id>.json` for my 13.)

## Patch
`gap-cap-3.patch`: 16 NEW files under `data/original-client/quests/e27-gap-cap-3/` (13 quest files, `register.json`, `check_gap_cap_3.py`, `build_gap_cap_3.py`). `git apply --check` from the repo root passes (MEASURED). Applied into an empty scratch folder, the checker ran with 0 errors, 0 warnings and its 7 self-test mutations all detected (`--selftest`).
Every quest file has `enabled:false, registered:false, live:false`; `register.json` has `enabled:false` and `registered: []`. No loader reads the folder. Shared lists untouched.

## What a quest file holds
Wrapper around the unchanged `definitions-e25d.json` entry (`definition`, byte-equal, checked), plus: Quest sheet row (name, id, level, previous, exp, gil), per-step NPC / EObj / event-enemy / kill data each with the sheet name and Level row re-read, raw Quest listener rows, event items, quest battle and CFC sheet rows, intro-tour cross-check, scene readiness, `capabilitiesRequired` (token -> reason), `closedTokens`, and `gates` (each with `shortestLiveMeasurement`).
**Tokens are derived from the steps, EObjs, scenes and battles, not copied.** definitions-e25d under-tags seven quests (`capabilitiesUnderTaggedInDefinition`): 65923, 66292, 66425 lack `eobj-interact` and `hand-over`; 65958, 66346, 69389, 69410 lack `eobj-interact`. Install any of them with `capabilities = capabilitiesRequired`, never with the old list. Served now (read from event_flow.py and ClientQuests.cs text): front `cutscene guild-join hand-over scene-zone-move`; host the same.

## Per-quest result (all 13: data verified, quest stays CLOSED)
| id | name | Lv | tokens required (closed now) | OPEN data gates (blocking) | already listed |
|---|---|---|---|---|---|
| 65621 / 65659 / 66106 | 冒險者入門 (Gridania LNC / ARC, Ul'dah) | 1 | attune | scene-order (guild, merchant scenes order-dp), scene-unmapped (attune step), attune-carrier | playable.json (attune) |
| 65691 | 觸手可及的勝利 | 30 | eobj-interact, quest-battle | qb-battle (QB 95, territory 409; enemy BNpcName OPEN) | playable.json |
| 65905 | 迎戰尊嚴王 | 50 | instance-duty (cutscene is served) | step-type (seq 2 typed instance-entry, suspect), duty-entry (CFC 84), scene-order seq 2-4, scene-unmapped | no |
| 65923 | 取回遺留的貨物 | 10 | eobj-interact, event-enemies, hand-over | eobj-placement (2001086/87/88, 2001845 no Level row), kill-count, name-binding, scene-order x2, scene-unmapped | no |
| 65958 | 大家都愛塔塔露 | 50 | eobj-interact, event-enemies | kill-count, name-binding (Garland pairing, INFERRED) | no |
| 66087 | 至寶的暗影 | 14 | eobj-interact, quest-battle (hand-over, cutscene served) | qb-battle (QB 38), scene-order, scene-unmapped (seq 3) | no |
| 66292 | 佯動的狼煙 | 25 | eobj-interact, event-enemies, hand-over | kill-count, name-binding, scene-order x2, scene-unmapped | no |
| 66346 | 泰蛋討伐勇武後傳 | 30 | eobj-interact, event-enemies | kill-count, name-binding, scene-order x2, scene-unmapped | no |
| 66425 | 回收遺失的貨物 | 36 | eobj-interact, event-enemies, hand-over | kill-count, name-binding x3, listener-rows (3 Level rows), scene-order, scene-unmapped | no |
| 69389 | 其名為屈伊伯龍男爵 | 10 | eobj-interact, event-enemies | kill-count, name-binding, scene-order, scene-unmapped | trial/69389.json |
| 69410 | 追星 | 50 | eobj-interact, event-enemies | kill-count, name-binding, scene-order, scene-unmapped | no |
`register.json`: `blocked` has the 13 with `requiredTokens`, `closedTokens`, `gateIds`; `alreadyListed` names 65621, 65659, 66106, 65691, 69389 (their existing capability lists / trial file are not changed here; the integrator must not add a second playable entry; the wrapper's `definition` equals the existing one).

## Evidence (labels)
- MEASURED (checker, every run): Quest sheet name / id / level / previous / exp / gil; ENpcResident names and Level rows (type 8, object, territory, position) of all issuers, receivers and step NPCs; EObjName names and the full Type 45 Level scan per EObj (placements listed; EObj ids with none are OPEN); event-enemy Level rows (type 9, object = BNpcBase) and BNpcName strings verbatim; reward Item and EventItem names; QuestBattle 95 and 38 rows and their TerritoryType (409 for 95); CFC 84 = 那布里亞勒斯討伐戰, TerritoryType 426, level 50; Aetheryte Level rows of the intro tour (type 12).
- MEASURED: listener rows from `msq-arr.json` / `class-ROG-NIN.json` (`listenerParamsRaw`). Event-enemy rows are the cond-3 rows whose listener < 1000000. The UInt8A role code is 5 in most quests but 9 in 66292; its meaning is OPEN (stored as `listenerUInt8A`). definitions-e25d / spawn groups collapse nothing here, but 66425 has three distinct rows (bases 724/725/726), kept separate.
- INFERRED: every BNpcBase -> BNpcName pairing (all nameEvidence are pack-reference or Garland pairing, none is a TC client row; the name strings themselves are exact); scene numbers where confidence is order-dp; the three scenes of the intro tour except Gridania (see intro-tour.json labels).
- OPEN: kill counts (ToDo qty 0, script counter), EObj placement for 2001086/87/88/2001845, quest battle enemy names (QB 95, 38), the 65905 seq 2 type, all client behaviour.
- Side facts: 65691 QB 95: `data/original-client/quest-battles/95.json` is tracked at HEAD; lane qb-4's patch also carries qb-95.json. 65905: `duties/cfc-84.json` and result-contracts are untracked at HEAD (round-2 files) and owned by duty-3; this lane only checks the CFC row.

## What I ran
Builder (reads repo, writes scratch only) -> `check_gap_cap_3.py --repo <repo> --lane-data <scratch> --selftest` (0 errors, 0 warnings, 7/7 mutations detected) -> `git apply --check` in the repo root -> `git apply` into an empty scratch folder and the checker again (same result). Python = venv `-I -B -X utf8`. Nothing else.

## Shortest live measurements (per open item; details in each file's `gates[].shortestLiveMeasurement`)
- attune (65621/65659/66106): with `OF_QUEST_INTRO=1` accept, touch the aetheryte, talk the guild NPC, trade at the merchant; log handler ids, the NpcTrade return and the screen after the last FadeOut scene (work/e26/live/intro.md).
- event enemies (65923, 65958, 66292, 66346, 66425, 69389, 69410): at the named seq use the EObj / enter the Level row, log what spawns (Level row ids), read the displayed enemy name, and count kills until the ToDo advances.
- EObj without a Level row (65923): at seq 1 log the ObjectSpawn lines for 2001086/87/88 and 2001845.
- hand-over (65923, 66292, 66425, 66087): the report / seq 1 trade scene return value (carrier OPEN, only 66104 measured).
- quest battle (65691 QB 95, 66087 QB 38): Yes at the prompt, log zone-in, fight, return and step advance.
- 65905: at seq 2 note whether the objective is a walk or a duty entry; then enter CFC 84 from seq 3 and log the step advance.
- scene-order: click each listed actor once and log the EventPlay scene id.

## Top open item
The capabilities (`event-enemies`, `eobj-interact`, `quest-battle`, `instance-duty`, `attune`) are not served, and every enemy pairing and kill count is OPEN, so none of the 13 can be opened by data alone.
