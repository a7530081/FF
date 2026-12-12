# Lane enc-arr-qb: encounter scripts for the 2.x solo quest battles

Date 2026-12-12/13. This is a patch lane. In the main tree, only `work/e27/lanes/enc-arr-qb/` was written. No game, server, listener or .NET build was run. Git was used read-only, apart from `git apply --check`. The trial apply was done in a scratch git repo outside the tree. No archive was rescanned or extracted.

## Deliverable
- `enc-arr-qb.patch`: 102 new files. `git apply --check` from the repo root at HEAD 182ae008 returned rc 0. sha256 6b3aa0010674f6daf26c88c32f136028ac5245ae09e86495d9df8e6cac058de3.
  - `data/original-client/encounters/e28-arr-qb/qb-<id>.json`: 99 battles. These are QB2..QB101 from the blk-qb-enemies binding rows, without QB1 and QB49, and including QB87 and QB88.
  - `data/original-client/encounters/e28-arr-qb/index.json`: the summary.
  - `tools/quest-battles/e28_arr_qb/build_e28_arr_qb.py`: the generator, a copy of `build_enc_arr_qb.py`. It writes only to `--out`.
  - `tools/quest-battles/e28_arr_qb/check_e28_arr_qb.py`: the checker. It has three modes: default (with TC sheets), `--no-sheets` and `--selftest`.
- `run-check.txt`: checker output from the scratch apply.

## Path and schema
- **Path.** The task names `data/original-client/encounters/`, which does not exist. The schema the task points at lives in `data/original-client/spawns/encounters/<territory>.json`. That folder is auto-loaded (`src/Reimagined.OriginalFront/Program.cs:288`), so the new files go to the named path `encounters/e28-arr-qb/`, where nothing reads them.
- **Schema.** The schema follows the questBattle-kind files there (for example 248.json):
  - `territory`
  - `ambient[]`, shaped for `FieldWorld.OriginalSpawns.cs:44-108`: `groupKey`, `bnpcBase.value`, `bnpcName.id/tcName.value`, and `points[]` with `instanceId`, `position`, `rotationRad`, `level` (int), `aggroRaw`, `popIntervalRaw` and `wanderingRangeRaw`.
  - `separate`: unbound rows, helpers, duplicate Level rows and allies.
  - An extension block `x_encounter`: `wavePlan`, `trashPacks`, `bosses[]` (HP, abilities, timeline, fallback), `adds`, `actionParams`, `winCondition`, `lootCoffers` and `counts`.

## What was run (MEASURED)
- The generator ran with the venv python and `-I -B -X utf8`, using `--bindings` = the blk-qb-enemies patch content extracted to scratch. Summary (`index.json`):
  - 99 battles, 412 ambient groups, 1200 ambient points, 17 unbound, 113 helpers, 1 duplicate Level row (QB30).
  - 46 bosses: 45 with a bound TC name, 1 unbound (QB87 死化奇美拉, candidate arena).
  - 3 battles have no ambient point: QB53 (params are not Level rows), and QB87/88 (candidate arena).
- `check_e28_arr_qb.py --root <scratch apply> --selftest`: 99 files, 0 issues, 15/15 mutations caught, rc 0 (`run-check.txt`). `--no-sheets --selftest`: 0 issues, 12 caught and the 3 sheet mutations skipped. The parsed JSON of the applied files equals the staged output for all 100 files. Raw bytes differ only by CRLF (autocrlf=true).
- What the checker verifies:
  - It re-reads TC BNpcName (name verbatim), Level (Object = bnpcBase, XYZ within 0.01 m, Territory = territoryType except QB87/88) and Action (Name, Cast100ms, CastType).
  - Every property the loader reads with GetProperty is present with the type the loader expects.
  - instanceIds are unique per file. Every ambient spawn is in exactly one wave; the only exception is QB30's duplicate Level row, which is allowed twice. Evidence labels are valid, and each wave's `triggerStructured` kind fits its evidence (REF: dutyStart, bossHpPercentAtOrBelow, allEnemiesDefeated; 改編: dutyStart, previousWaveDefeated, OPEN).
  - A boss fallback uses only hostile-targetable or area abilities (TC Action CanTargetHostile, or CastType ≠ 1 with EffectRange > 0).
  - OPEN HP carries no value, and each boss has a 改編 fallback.
- Not run: `tools/job_audit/check_enemy_names.py` (it writes a report into the tree and reads job-trial routes), any .NET build, and the client.

## Evidence per field
- **Positions and rotation.** MEASURED from TC Level rows. Names are MEASURED as TC BNpcName text, but the binding is REF-observation (blk-qb-enemies, AkuTrack). `nameplateCheck` is OPEN everywhere. Only `bound` rows are placed.
- **Level.** 980 points take it from REF Sapphire 3.3 `level_raw` (layout id = Level row). 220 points use 改編 QuestBattle.LevelSync.
- **Aggro, respawn, wander.** 980 points use the REF Sapphire raw values, kept unchanged. On 870 of them the loader reads passive (sense 1/2 rule). 220 points use 改編 vision 60 m.
- **Waves.**
  - 5 battles use REF Sapphire scripts, the only ones with logic among 139 (`.../Sapphire/src/scripts/instances/questbattles/`): QB11 ChasingShadows, QB15 SpiritholdBroken, QB19 UldahsMostWanted, QB35 LurkersintheGrotto and QB37 UnderneaththeSultantree. For these, the duty-start spawns and the boss HP-threshold add waves (QB11 at 75/50/25 %, QB35 at 75/25 %, QB37 at 70/40 %) are cited by file:line, and QB19's three waves are kill-triggered (`allEnemiesDefeated` after waves 1 and 2). Triggers are stored structured (`triggerStructured`), with the raw C++ condition kept in `triggerRaw`; director-var guards are dropped.
  - Every other battle uses 改編: waves in param-name order (`wave` key), triggered by the previous wave being defeated.
- **Bosses.** Detected by the param name containing BOSS or the wave being boss (INFERRED), the Sapphire INIT_POP_BOSS row (REF, QB19), or being the only non-helper enemy (INFERRED, e.g. QB15).
- **Boss HP.** OPEN for all 46. Mappy has no row for any boss (it has HP only for the field territories 137/138/141). Sapphire's HP literals carry "find real val" comments and are not used. The fallback is 改編: monster-hp-v3 `maxHpByLevel[level]` at rank x1, which is very low for a boss (for example 243 at Lv12).
- **Abilities.**
  - Shape, cast and range come from the TC Action sheet (MEASURED, shape by the build_mob_skills CastType rule).
  - 5 come from monster-skills.json (INFERRED community join).
  - 35 come from TC QuestBattle `DEF_ACTION_*` / `ACTION_*` params. The param itself is MEASURED, but its owner is OPEN, and the ability is attached as 改編 only when the battle has a single boss.
  - Excluded: ACTION_TIMELINE, LCUT/LOC/EVENT/PC, trigger symbols, player-class rows and rows with an empty name. They stay listed in `actionParams` with `excludedBecause`.
  - 23 bosses have at least one ability and 23 have none, so they run on the auto-attack fallback.
  - The fallback uses only hostile or area abilities. Buff, summon and self rows (for example 召喚妖異, 呼喚, 帶電/帶冰) are listed in `fallback.notUsed` with schedule OPEN.
  - 40 usable action params are attached to no enemy, because their battle has no boss or several bosses (for example QB88's `DEF_ACTION_HYDRA_*`). They remain in `x_encounter.actionParams`.
- **Timeline.** REF timelines exist for QB11, QB35 and QB37 (HP-threshold adds). QB15 has REF script comments only: "60% hp triggers use of True Grit", "30% … Plaincracker". No TC action id is resolved for these names (OPEN). A local grep of bossmod_all_enum_ids finds `Plaincracker` only in unrelated 7.x content (PilgrimsTraverse 41512, Pallmagia 50492/50493), so it was not adopted. cactbot_action_candidates has no hit. QB15's attached 445 沙塵噴射 (4 s cone) is a DEF_ACTION param; whether it is the script's "True Grit (cone)" is OPEN.
  - Nothing local covers the rest. The Btl Lua declarations (v3 quest_battle_completion) cover only QB152+. BossMod's ARR quest modules are 7.x InstanceContent. cactbot has nothing here.
  - Every boss carries `fallback` (改編): auto-attack plus the listed abilities on TC recast.
- **Win condition.** REF `instance.success()` when no enemy is left, for the 5 Sapphire battles (file:line). OPEN for the other 94. The adapted rule (改編) is that every ambient enemy is defeated. The objective text is copied from the project QB file.
- **Loot coffers.** `rows: []`, OPEN. The following were checked, with 0 rows for any QB territory: stats_instance_item_edges_community, stats_duty_chest_boss_reward_details_community, the TC QuestBattle row (it has no treasure column) and the project QB file.
- **Web (identification only).**
  - https://ffxiv.consolegameswiki.com/wiki/Spirithold_Broken names the enemy only ("Clay Golem", fought with Yda and Papalymo). It lists no abilities or thresholds, so nothing was adopted.
  - No other web lookups were made. Gamer Escape needs a browser and was not used, so boss HP and timelines were not searched on the web for the other 45 bosses.
- **Live.** MEASURED-live (work/e28/live3.md:77-84, 197, 224): the quest-battle prompt hangs on CT 9003, and no quest-battle instance is installed. Nothing here is client-verified.

## OPEN
- The original wave order and triggers for 94 battles, every boss HP, ability owners and schedules, the action ids for True Grit and Plaincracker, coffers, and every nameplate.
- QB53: the 18 params are not Level rows. QB87/88: the arena is INFERRED.
- QB57/58/90-92/22: the candidate and open rows from blk-qb-enemies.
