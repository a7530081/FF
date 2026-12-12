# Lane blk-level-cap: what raising the level cap from 50 to 100 needs (blocker lane)

Patch lane. The only folder written was `work/e27/lanes/blk-level-cap/`. Scratch work went to the session scratchpad. No game, server, listener, .NET build or test, `run-suites.sh` or Codex script was run, and nothing here claims client behaviour. Labels used: MEASURED (sheet row, file:line or command output), REFERENCE (T3 web), INFERRED and OPEN. HEAD while building: 10037f07, plus the live dirty tree.

## Result
- `blk-level-cap.patch`: **12 NEW files, modifies nothing**, all under `data/original-client/e27-level-cap/`.
  - `git apply --check` from the repo root passes.
  - A real `git -c core.autocrlf=false apply` into an empty scratch repo gives an empty `diff -r` against `stage/`, and the checker passes on the applied tree.
  - No other lane patch uses this directory (grep over `work/e27/lanes/*/*.patch` and `*/FINAL/*.patch`).
- **Checker** `check_level_cap.py`:
  - Rebuilds into a temp dir and requires equal JSON.
  - Checks independent anchors (listed in its docstring).
  - Re-finds the cap-50 sites by content.
  - `--negative` runs 12 mutations. All are caught; 11 are also caught by the anchors alone, and "trait dropped" is caught only by the rebuild.
- **Main blocker (OPEN):** for 45 of the 50 new levels (51-59, 61-69, 71-79, 81-89, 91-99), MAIN(L), LevelHP(L), HP-per-VIT K(L) and the fATK slope have **no source**. They are not in the sheets, and the only web table has six levels. They are not interpolated. Each stage can open at its cap level, where the T3 anchor exists, but a character levelling through the stage has no stat row.

## Files (all new, inert)
| File | Content | Tier |
|---|---|---|
| `paramgrow.json` | ParamGrow rows 1-100, all 15 columns, plus the cap derivation | values MEASURED; column names INFERRED (EXDSchema order = offset order, the same mapping `level_packets.py` uses) |
| `quest-exp-1-100.json` | `quest-exp.json` shape extended to 100 (ParamGrow cols 0/6/14) | MEASURED; rows 1-60 equal the current file (checker) |
| `level-mods.json` | SUB/DIV 1-100 (ParamGrow). MAIN/HP/K 1-50 from `level-health.json`. MAIN/HP/K/atk slope at 50/60/70/80/90/100 from xiv-gear-planner `xivconstants.ts` LEVEL_STATS (fetched 2026-12-12, licence OPEN). Every other level is null/OPEN | SUB/DIV MEASURED; anchors REFERENCE. The T3 SUB/DIV equal ParamGrow at all six anchors (checker) |
| `classjob.json` | 31 combat jobs: 8 modifiers, StartingLevel, parent, ClassJobCategory, ExpArrayIndex, UnlockQuest | modifiers MEASURED (PLD/BLM anchors, and the 19 HP/VIT values equal `level-health.json`); parent@96 and UnlockQuest@24 named by value check (INFERRED) |
| `traits.json` | 313 Trait rows at Lv51-100 of the 31 jobs (own ClassJob). Damage-up family (`技能效果提高`, `技能效果提高II`, the names `trait-damage.json` uses) for every job | rows MEASURED; damage rule for new jobs INFERRED |
| `abilities-index.json` | per job: sheet action rows per band, lane table path and sha256, plus missing, outOfBand and overlap | MEASURED (Action sheet, five FINAL lane patches applied in scratch) |
| `gauges.json` | per gauge class: the fields, the traits and actions the client filler reads (level, stage, sheet agreement), and named resources from `resources.json` with their first level in text | gates MEASURED-STATIC (gauge-wire.json, not client-verified); expansion attribution INFERRED from the 7.3 level |
| `duty-sync.json` | 536 ContentFinderCondition rows (ARR 144, hw 72, sb 95, shb 83, ew 86, dt 56 by sync level) with ClassJobLevelSync > 0 (required level, sync, item level, ContentType, stage) | MEASURED; equals all 23 `duties/cfc-*.json` levelSync values (checker) |
| `inventory.json` | the cap-50 sites (file, pattern, current lines), 50-row data tables, kit/strategy/rotation coverage | MEASURED (grep and JSON lengths) |
| `stages.json` | 60/70/80/90/100: ParamGrow rows, EXP sum, stat levels with a source and OPEN levels, action and trait rows, synced duties, gauge classes touched, owning ability lane, jobs that start at the previous cap | derived |
| `build_level_cap.py`, `check_level_cap.py` | builder and checker | |

Lane-folder extras (not in the patch): `HOOKS.md` (integration plan: shared items A1-A9, per-stage order B, lane findings C), `make_patch.py` (copy of c5-hw-jobs'), `stage/`, this file, `READY.md`.

## Findings
- **The cap of 100 is derived, not read.** The maximum Action ClassJobLevel (player, non-PvP) is 100, and so is the maximum Trait Level. ParamGrow has rows up to 201, and ExpToNext at 100 is 29023000 (non-zero), so the sheet does not mark the cap. Rows 101-201 have no established meaning: OPEN.
- **src/Reimagined.Combat has no literal Lv50 cap.** Its caps are implicit. `MonsterLevelScale.cs:14` clamps to the 50 rows of `monster-hp-v3.json`. Kits, strategies and spec rotations exist only for the 19 ARR classes and jobs, so 11 combat jobs have no curated kit (AST DNC DRK GNB MCH PCT RDM RPR SAM SGE VPR). `JobResources.cs:19` (BLM element fallback 20/35) only applies without kit data.
- **Literal 50s:**
  - `Program.cs:2957`, `:2959`, `:3039`, `:3064` (stat level clamp)
  - `PlayerStatPipeline.cs:196` (fATK slope: Lv50 values used for every level)
  - `level_packets.py:75`, `:193`, `:216`, `:248`, `:275`
  - `build_playable_e25d.py:80`
- **Tables that stop below 100:**
  - `quest-exp.json` has 60 rows and clamps (`ClientQuests.cs:275`, `RunService.cs:237`).
  - `level-health.json` levelHp/levelMain/levelSub/hpPerVit/k/weaponDamage: 50 each.
  - `thm-progression.json` covers 1-50 and 19 ClassJobs.
  - `progression/*.json` levelRange is [1,50].
  - `trait-damage.json` covers 7 jobs.
  - Recommended gear goes to Lv50.
- **Already 100:** the rules career (`RunService.cs:842`), `monster-hp-v2.json` (100 rows), and the duty level-sync mechanism (generic).
- **SUB and DIV split from Lv51** (342/366 at 51, 420/2780 at 100). The client's cast time uses both (`level_packets.py` notes), so the 1-50 shortcut SUB == DIV does not hold above 50.
- **Abilities:**
  - 335 sheet rows at Lv51-100 (job or base class, role actions not counted).
  - 21 are in no lane: the RPR start kit (9) and the SGE start kit (12).
  - 11 are listed by both c5-ew-jobs and c5-dt-jobs (VPR 7, PCT 4).
  - Start kits of later jobs sit in the lane of their first expansion, so they show as outOfBand (SAM 4, RDM 5, GNB 7, DNC 6, VPR 9, PCT 6). That is consistent.
  - Values are the TC 7.3 sheet per band, not each expansion's kit.
- **Gauges:** every gauge gate in `gauge-wire.json` agrees with the Trait and Action sheets on name and level (checker). The gates above 50 per job are in `gauges.json`; for example BLM has gates at 70/80/90/98/100 and PCT has five gates at 60.

## Codex / other lanes
- `work/codex/takeover2` (wave2, wave3, waves45) has no `blk-level-cap` folder. A grep of every `STATUS.md` under `work/codex` for level cap, 等級上限 or MAX_LEVEL finds only `expansion-handoff/full-named-experience/STATUS.md:16,21,22`, which is about quest EXP with a per-quest LevelMax, not the player cap. There is nothing to reconcile; this lane is the only version.
- Read as inputs: the c5-hw/sb/shb/ew/dt-jobs FINAL patches (shb: `c5-shb-jobs-final.patch`), and c5-sb-jobs STATUS for the `level-above-list-cap` and `quest-exp-table` blockers that this lane addresses.

## Ran
- `build_level_cap.py . <stage> --abilities <scratch tree with the five FINAL patches applied>` takes about 2 s.
- `check_level_cap.py --root . --abilities <same> --negative --strict-inventory`: OK, rc 0, 12/12 mutations caught.
- `check_level_cap.py --root .` (no lane tables): OK.
- `make_patch.py stage blk-level-cap.patch`, then `git apply --check` (OK), then a real apply into an empty scratch repo, `diff -r` (empty) and the checker on the applied data (OK).
- One WebFetch of xiv-gear-planner `xivconstants.ts` (the LEVEL_STATS values only). The LICENSE fetch returned 404, so the licence is OPEN.
- Python: `work/original-client-study/venv/Scripts/python.exe -I -B -X utf8`.
- Not run: any .NET build or test, any client or server, `tools/job_audit/check_enemy_names.py` (no monsters involved), `run-suites.sh`.

## OPEN
1. MAIN, LevelHP, K and the fATK slope for the 45 intermediate levels. Next source to try: the akhmorning levelmods page, which the main session read for 1-50 through the browser; its 51-100 rows were not copied. Until then a stage can only be entered at its cap.
2. Weapon damage and reference k for 51-100, plus recommended gear above 50 (gear lane).
3. `monster-hp-v3.json` for 51-100 (monster-HP lane).
4. Ownership of the RPR/SGE start kits and of the VPR/PCT duplicate rows (HOOKS.md C).
5. ParamGrow rows 101-201, and the meaning of the `HpModifier`/`ProperDungeon`/`CraftingLevel` columns (names INFERRED).
6. Item level sync is not modelled.
