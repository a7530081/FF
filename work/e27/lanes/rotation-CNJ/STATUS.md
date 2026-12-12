# E27 lane rotation-CNJ: CNJ 幻術士 / WHM 白魔道士 automatic damage rotation, Lv1-50

Date 2026-12-12. Patch lane: nothing in the main tree was modified; everything below is in this folder.
These are engineering checks of the server planner only. Nothing here was played or observed in the client.

## Deliverables

| file | what |
|---|---|
| `0001-cnj-whm-spec-overlay-and-checks.patch` | NEW files only: `data/jobs/spec-overlays/cnj.json`, `data/jobs/spec-overlays/whm.json`, `src/Reimagined.Runs/CnjSpecOverlay.cs`, `tests/Reimagined.CnjRotation.Checks/{Program.cs, Reimagined.CnjRotation.Checks.csproj}` |
| `0002-optional-originalfront-hook.patch` | one added line in `src/Reimagined.OriginalFront/Program.cs` after `JobData.LoadManifest` (Bridge.Load, HEAD line 136), switch `OF_CNJ_SPEC_OVERLAY=1`, default off |
| `gen_overlay.py` | regenerates the two overlay JSON files from `data/jobs/generated/{cnj,whm}/actions.json` (sheet potencies): `python gen_overlay.py <repo> <out-tree>` |
| `mkpatch.py` | builds the new-file patch from a scratch tree |

`git apply --check` from the repo root: PASS for 0001, for 0002, and for both together (HEAD 2843b51; the writer's uncommitted files do not overlap: 0002 touches OriginalFront/Program.cs, which was not modified in the working tree when checked).

## Switches (all inert until registered)

- 0001 alone changes nothing at runtime: `CnjSpecOverlay.Apply` is never called, and no loader reads `data/jobs/spec-overlays`.
- Registering = one line after `JobData.LoadManifest(...)` in any host. 0002 does it for the original-client front, gated by `OF_CNJ_SPEC_OVERLAY=1` (default off). Server `src/Reimagined.Server/Program.cs:27` would need the same line if wanted.
- The overlay only acts when `CombatRules.SpecRotations` is on (original route default `OF_SPEC_ROTATION != 0`).
- If the integrator prefers the generated files: the overlay brackets can instead be written into `data/jobs/spec-rotations/{cnj,whm}.json`, but `tools/job_audit/spec_rotations.py` overwrites those files ("do not edit by hand"), which is why this is a separate overlay.

## What the patch does

`CnjSpecOverlay.Apply(catalog, jobsDir)` replaces the generated spec brackets of CNJ in Lv1-50 and of WHM in Lv30-50 (`overlayRange`) with the overlay brackets. Generated brackets above Lv50 are kept; the 50-51 / 52-53 brackets are trimmed to start at 51. The merged file is validated with the existing `StrategyConditions.ValidateSpec`: ability usable by the job, questLock = RequiredQuestId, conditions parse with the existing vocabulary. No engine code changed: every condition (`target.ttk`, `moving`, `enemies.near.self(r)`, `status.target ... absent`) is already evaluated by `src/Reimagined.Combat/StrategyRunner.cs:73-163`.

Rotation after the overlay (first entry whose conditions hold and whose ability is owned wins; role duties come first, unchanged: RoleRotation healer-v1 handles raise, heals, Esuna, Lucid and Swiftcast-for-raise):

| band | job | GCD single target (party/boss) | solo vs non-boss | AoE list | oGCD |
|---|---|---|---|---|---|
| 1-3 | CNJ | 巨岩 | (same) | 巨岩 | - |
| 4-17 | CNJ | 勁風 if no DoT and ttk>=12 > 勁風 if moving > 巨岩 | 勁風 if no DoT, 12<=ttk<999 > 勁風 if moving > 巨岩 | = ST | - |
| 18-45 | CNJ | 勁風 if no DoT and ttk>=15 > 勁風 if moving > 中巨岩 | same with 15<=ttk<999 | = ST | - |
| 46-50 | CNJ | 中勁風 if no DoT and ttk>=9 > 中勁風 if moving > 中巨岩 | same with 9<=ttk<999 | = ST | - |
| 30-44 | WHM | as CNJ 18-45 | as CNJ 18-45 | = ST | 神速詠唱 if ttk>=10 (solo: and <999); questLock 66615 |
| 45 | WHM | as CNJ 18-45 | as CNJ 18-45 | aoeMinTargets 2: 神聖 if enemies.near.self(8)>=2 (questLock 66619) > ST | 神速詠唱 as above |
| 46-50 | WHM | as CNJ 46-50 | as CNJ 46-50 | 神聖 as above > ST | 神速詠唱 as above |

Gaps closed versus the generated spec (`data/jobs/spec-rotations/{cnj,whm}.json`, e22-spec-rotation-v1):
1. DoT had no time-to-kill gate (only "absent"); the solo list switched between Stone-only (Lv4-9, 18-44) and Aero-first (Lv10-17, 45-50), mismatch M1 in `work/e26/plan/class-CNJ.md` 5. Now one rule from sheet potencies: the DoT is cast only when the target lives long enough for its ticks to beat the filler; solo waits until the estimator knows the TTK (999 = unknown, `TimeToKill.cs`).
2. Moving: the generated lists had no instant entry, so a moving CNJ/WHM on the original route (hard casts refused while moving) started nothing; measured in the scratch run: 0 casts in 6 s of movement without the overlay, only 勁風 with it.
3. 神聖 was gated on `enemies.near.target(5)>=3`, but the action hits 8 m around the caster (Action 139 CastType 2, EffectRange 8). Now `enemies.near.self(8)>=2`: two enemies near a ranged WHM 20 m away no longer trigger it, two around the caster do.
4. 神速詠唱 fired unconditionally; now gated on ttk>=10 (kit threshold `presenceTtkMinSeconds`, already in `data/jobs/curated/cnj.kit.json`, RSR read).

Not changed, already present and correct by level (MEASURED `data/original-client/progression/CNJ.json` byLevel, `data/jobs/conjurer-starter.json`, `data/jobs/job-promotions.json`): all 21 actions of the Lv1-50 kit exist as rules except 營救 7571 and 乙太變移 37008 (`rulesImplemented false`, both manual movement tools, never auto-cast); 沉靜 / 沉穩詠唱 / 營救 are `manualIntervention`. Quest-gated actions (UnlockLink): 中療傷 135 / 65977, 神速詠唱 136 / 66615, 再生 137 / 66616, 大療傷 131 / 66617, 神聖 139 / 66619, 天賜祝福 140 / 66620: gate enforced by `RunService.PermanentlyEligible` and by the spec `questLock` check. No CNJ class quest in Lv1-15 grants an action (class-CNJ.md 1).

## Evidence labels

MEASURED (TC 7.3 sheets via `data/jobs/generated/{cnj,whm}/actions.json`, `data/original-client/progression/CNJ.json`):
- 巨岩 119: Lv1, cast 1.5 s, recast 2.5 s, MP 200, potency 140.
- 勁風 121: Lv4, instant, MP 200, potency 50, DoT 風屬性持續傷害 potency 30, 30 s.
- 中巨岩 127: Lv18, cast 1.5 s, MP 200, potency 190 (trait 179 巨岩精通 Lv18).
- 中勁風 132: Lv46, instant, MP 200, potency 50, DoT potency 50, 30 s (trait 180 勁風精通 Lv46).
- 神聖 139: Lv45, WHM, UnlockLink 66619, cast 1.5 s, MP 400, potency 140, CastType 2, EffectRange 8, stun 4 s.
- 神速詠唱 136: Lv30, WHM, UnlockLink 66615, recast 120 s, cast and recast -20 % for 15 s.
- Traits 23 技能效果提高 Lv20 and 26 技能效果提高II Lv40 multiply every action the same way (`cnj.kit.json` traits), so they do not move any break-even.
- Engine DoT model: first tick 3 s after application, then every 3 s, re-application overwrites (`src/Reimagined.Combat/Casting.cs:341`). One DoT per caster per enemy.

INFERRED (arithmetic on MEASURED values, engine tick model):
- DoT break-even = 3 s x (floor((filler - direct) / tick) + 1): 勁風 vs 巨岩 12 s (4 ticks: 50+120 > 140); 勁風 vs 中巨岩 15 s (5 ticks: 50+150 > 190); 中勁風 vs 中巨岩 9 s (3 ticks: 50+150 > 190). The checks recompute these from the catalog and fail if a value moves.
- 神聖 at 2 targets: 2 x 140 = 280 > 190 (中巨岩), 1 x 140 < 190. MP 400 versus 200 is not weighed. The kit areaBreakpoints of 3 (`cnj.kit.json`, RSR/BMR) were read at Lv90 potencies; they are still used by the old fallback planner `PlanHealerDamage`, not by the spec path.
- Moving: instant DoT while moving, because the original route refuses hard casts while moving (`OF_MOVING_HARDCAST != 1` -> OriginalCastMovement). If a host runs with moving hard casts allowed, this entry costs damage (50 instead of 140/190) while moving.

OPEN:
- The original game's DoT ticks run on a server-wide 3 s clock, not from application time. With that model the expected tick count is ttk/3, which gives about 9 s / 14 s / 8.4 s instead of 12 / 15 / 9. The engine model was kept. This was not measured in the client.
- Spreading the DoT to a second target (kit `maxDotTargets` 2) is not possible in the spec path (entries always target the current enemy). The old `TryDot` path handles it only when the spec yields nothing.
- TTK estimator constants (8 s window, 3 s minimum span, 999 unknown) are implementation_choice (`TimeToKill.cs` header).
- 營救 7571 / 乙太變移 37008 have no rules ability. They are manual, but no client hotbar use was traced.

## What was run (scratch only: C:/Users/a7530081/AppData/Local/Temp/claude/s/190163945200/scratchpad/cnj)

- `git archive HEAD src/Reimagined.{Runs,Combat,Geometry,Server,OriginalFront} data/jobs` into scratch. The patch files were added and built with work/engine_route/dotnet (DOTNET_CLI_HOME / NUGET_PACKAGES as instructed, MSBuildEnableWorkloadResolver=false, -m:1, private --artifacts-path, Release). Reimagined.Runs (TreatWarningsAsErrors): 0 warnings, 0 errors.
- `Reimagined.CnjRotation.Checks <scratch root>`: **15/15 PASS** (2 overlay checks; band 1-15: 4; band 16-30: 5; band 31-50: 4).
- Discrimination run with the overlay folder renamed, so the generated spec only: 8/15, with 7 failing as expected: overlay applied, thresholds, Lv10 solo Aero on a short mob, Lv20 solo never DoTs a long mob, 0 casts while moving, no 神聖 on 2 enemies, Lv50 solo 中勁風 opener with unknown TTK.
- Second scratch tree: plain `git apply` of 0001+0002 on the HEAD archive. The files are identical to the authored ones (modulo EOL). Reimagined.OriginalFront with the hook builds with 0 warnings and 0 errors. The checks rerun there: 15/15.
- `git apply --check` (repo root, writes nothing): 0001 OK, 0002 OK, both together OK.

Not run: the existing suites (Reimagined.Combat.Checks, JobEngine.Checks, JobSim). With 0001 alone they cannot change, because nothing calls Apply. They were not rerun with the overlay registered. work/e14/run-suites.sh was not run. No server, game or listener was started. The new test project is not in any .sln or suite script; the integrator decides whether to add it to the suite list.

## Questions only a live session can answer

1. Does the client accept 神速詠唱 (136) and 神聖 (139) from the server after quests 66615 / 66619? `progression/CNJ.json` clientGates says the client refuses UnlockLink actions until a quest-completed flag is set client-side, and that packet is UNKNOWN (play.md E5 gap 8). This is the top open item: the server will choose these actions, but the client may not show or permit them.
2. In 148 / 152 field chains, does a solo CNJ/WHM now open with 巨岩/中巨岩 and add 勁風 only on mobs that live past the gate? How does the pacing (s per mob) compare with the e18-e20 CNJ numbers (play.md ~2098)?
3. Does the DoT tick timing in the client (status 風屬性持續傷害 tick flytext) match the engine's application-relative 3 s ticks?
4. While the player or a companion CNJ walks, does the client show 勁風 casts without "cannot cast while moving" errors? Does the hotbar 勁風 → 中勁風 replacement at Lv46 follow the trait?
5. Is the 4 s stun of 神聖 visible on field mobs, and does the 8 m radius match what the client draws?
