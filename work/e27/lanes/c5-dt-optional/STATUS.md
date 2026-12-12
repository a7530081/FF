# c5-dt-optional STATUS (Dawntrail / 金曦 named non-main quests)

Engineering data only. Nothing was run in the client, no server or game started, no .NET used, no git write. Labels: MEASURED (sheet row / file / command output), INFERRED, OPEN.

## Result

- Patch: `c5-dt-optional.patch` (376 NEW files, 0 deletions, all under `data/original-client/quests/e27-dt-optional/`). `git apply --check` from the repo root at HEAD 71cdfea5: OK (MEASURED, wrote nothing).
- Optional set (MEASURED, Quest.exh sha asserted via tools/story/tc-layout.json): Quest.Expansion == 5 and Name non-empty = 496 rows; minus the 125 main-story rows (ScenarioTree row and JournalGenre 13/14, the same set x-dt-1/2/3 own) = **371 optional quests**, 371 per-quest files in `definitions/<id>.json`.
- Decisions: **接 0, 要改 3, 先留 368**. register.json `quests` = [] (nothing registrable).
  - 要改 (3: 70358 人與人之間, 70363 面對毒素，忍耐者與祛除者, 70384 自稱毒蛇劍士的男人): only served capabilities (talk/cutscene), only served territories (418 / 129,138,139 / 130,131,145), no QB/duty. Sole blocker: no entry in `data/story/msq/scene-map.json` (scene dispatch not determined). Their definition files carry the script scene/speaker tables.
  - 先留 368: every other quest has >= 1 of the blockers below.
- Categories (counts): side 176, daily 56, crafter-gatherer-guild 37, role 35, raid-unlock-arcadion 12, tourism-company-chain 12, new-job 12, feature-occult-crescent 10, alliance-echoes-of-vanadiel 8, feature-phantom-weapon 5, hildibrand 3, other:(no genre) 5. 32 quests carry a feature reward (emote / unlock / system reward; `register.json featureUnlockQuests`).
- Blocker histogram: scene-dispatch-open (all 371; scene-map.json has no entry for any of them); territory-not-served 360 (56 of the 73 touched TerritoryType rows have no `data/original-client/npcs/<id>.json`; the 17 served ones are all ARR/old, 129..155, 418); unserved capability 235 (closed capability counts: eobj-interact 220, event-enemies 64, emote 16, instance-duty 12, quest-battle 10; served set = {guild-join, scene-zone-move, hand-over, cutscene}, ClientQuests.cs FrontServedCapabilities asserted); instance-duty 12 (all Arcadion / Echoes of Vana'diel / dungeon CFC rows, bossBNpcBase 0); quest-battle 10 (role quests 70359 70365 70371 70377 70383 and job quests 70385 70389 70391 70395, plus 70727; QuestBattle ids 5071..5082, "no QuestBattle sheet row with this id" in the local quest projection = OPEN).
- Quests on served territories but with a closed capability (not blocked by territory): 70355, 70361, 70362, 70364, 70386, 70390, 70392, 70725 (eobj-interact, partly event-enemies).

## Requested groups

| group | state |
|---|---|
| feature unlocks | 32 quests with a reward unlock/emote (list in register.json). Occult Crescent (蜃景幻界新月島, 10 + 5 phantom-weapon): territory not served, system not present (no island zone, no phantom job). 先留 |
| raid / alliance unlock chains | Arcadion (阿卡狄亞登天鬥技場) 12 quests 70496..70830 and Echoes of Vana'diel 8 quests 70769..70865: chained by PreviousQuest, 12 need instance-duty, territories 1186/1223-1231/1248/1256-1265/1304 unserved. No quest carries `instanceContentUnlock` (0, MEASURED); the unlock is the duty step itself. 先留 |
| custom deliveries | OPEN: no Satisfaction* sheet in named_tables/exd (`ls | grep -i satisf` empty) and no Quest row is a delivery. Nothing defined, nothing invented |
| role quests | 35 (防護 6, 治療 6, 近戰 6, 遠程物理 6, 遠程魔法 6, 職能劇情 5) levels 90-100; 7 on served territories, 5+1 need quest-battle. 70358 and 70363 are the two 要改 ones. 先留 otherwise |
| important side chains | tourism company (旅行公司, 12), Hildibrand (3), guild/gatherer chains (37), 176 area side quests, 56 dailies. All on unserved territories. 先留 |

## One rule set (Codex vs ours)

Chosen: **our schema** (same as the c5-shb-optional lane: inventory + register + inert per-quest files, re-derived from the TC sheets by a checker). Codex `work/codex/dt-base/optional-quests` is a CLUE only: its set (359 = 371 minus 12) is identical to ours once the 12 quests Codex excludes as owned by `expansion-handoff/job-quests` (70384..70395, the 毒蛇劍士/繪靈法師 chains) are added back (`register.json codexClue.newEqualsOptionalMinusExcluded` = true, MEASURED). Those 12 are listed here with `ownedElsewhere` set; if a class/job lane takes them, drop them from the integration there, not twice. Codex's "0 quests confirmed through 7.3" statement is not used. No Codex value is used as a source: names, levels, previous quests and NPC names are re-read from Quest/ENpcResident/TerritoryType/PlaceName and asserted by the checker. No other e27 lane covers these ids (x-dt-1/2/3 cover only the 125 main quests; grep of lane STATUS files and data/original-client/quests/*.json for sample ids: none).

## Switches

Everything inert: `registered/enabled/live = false` in register.json and every definition file; nothing under src/ or work/original-client-run reads `e27-dt-optional` (checker walks the code). Not in playable.json / definitions lists; no HOOKS.md because no code hook is offered (data lane). If the owner later wants one of the 3 要改 quests: first add a scene-map entry, then add to playable via the usual register merge.

## Evidence

- MEASURED: sheet columns and names (Quest, ScenarioTree, JournalGenre, ENpcResident, TerritoryType, PlaceName) through tools/story/_msq_schema.py; per-quest scripts data/story/quests/quests/<id>.json and data/story/scenes/<id>.json (assert name/level/previous/NPC names equal the sheet); served territories = existence of data/original-client/npcs/<territory>.json; served capabilities = ClientQuests.cs line.
- INFERRED: capability classification from objective roles (kill -> event-enemies, EObj interact/area -> eobj-interact, itemsUsed/trade -> hand-over, 情感動作 text -> emote), same rule as c5-shb-optional; category names come from JournalGenre.
- OPEN: scene dispatch for every quest; QuestBattle 5071..5082 sheet rows; custom deliveries; first-release patch of any quest (no patch field in the local data); EXP/reward application; all client behaviour.

## Ran

- `build_dt_optional.py <repo> <scratch stage>` (read-only on the repo; outputs written only to a scratch dir outside the repo), then copied scripts into the stage.
- `check_e27_dt_optional.py <repo> <lane dir>`: FAIL 0. `test_e27_dt_optional.py`: passed 12 failed 0 (12 planted mistakes caught: renamed quest, wrong level, dropped quest, registered flag, unblocked registration, wrong place name, wrong npcData flag, active definition, wrong definition name, wrong capFree flag, missing definition file).
- `make_patch.py` then `git apply --check` (OK). Python = work/original-client-study/venv, `-I -B -X utf8`. No dotnet, no game, no run-suites.

## Shortest live measurement

For the 3 要改 quests: play 70358 (role quest chain, after 70357) on the real client with a scene capture and log which scene id the client requests per actor/sequence; or run tools/story/build_scene_map.py on the three scripts (offline, speaker-join) and compare with the observed scene ids. Everything else needs first a territory NPC dataset for the 56 unserved TerritoryType rows.

## Owner decisions (conservative defaults taken)

1. The 12 job-chain quests 70384..70395: kept here but flagged `ownedElsewhere`; default = a job lane owns them.
2. Custom deliveries stay undefined until a Satisfaction sheet exists locally.
3. Occult Crescent / phantom weapons / Arcadion / Echoes of Vana'diel stay closed (content closed, no invented zones or encounters).
4. Nothing is registered or enabled; integrating means applying this patch only (data, inert).
