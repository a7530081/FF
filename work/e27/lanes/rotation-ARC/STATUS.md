# E27 lane rotation-ARC: STATUS

Scope: the automatic rotation of ARC 弓術士 (ClassJob 5) and BRD 吟遊詩人 (ClassJob 23, job quest 66621 詩與弓交織的旋律 at Lv30), Lv1-50.
Everything here is engineering: data, code and a headless CombatWorld simulation in a scratch build. Nothing was run in the
original client or on the host. No client behaviour is claimed.

## Deliverables (this folder)

| file | what |
|---|---|
| `01-arc-brd-spec-overlay.patch` | NEW files only (inert on its own): overlay data, the overlay class, the generator and a new test project |
| `02-jobdata-hook.patch` | the one-line hook H1 that activates the overlay (src/Reimagined.Runs/JobData.cs line 56) |
| `arc_spec_overlay.py` | generator (the same file is `tools/job_audit/arc_spec_overlay.py` in patch 01) |
| `mkpatch.py` | the script that wrote patch 01 from the staged files (not part of the product) |
| `checks-output.txt` | output of the final test run (17/17) |

`git apply --check 01-arc-brd-spec-overlay.patch 02-jobdata-hook.patch` passes from the repo root against the tree of 2026-12-12
(JobData.cs and data/jobs/spec-rotations had no uncommitted edits when checked; patch 01 only adds files).

Files added by patch 01:
- `data/jobs/spec-rotations/overlays/arc.json`, `.../overlays/brd.json`: 19 brackets each, Lv1-51 (the same bracket boundaries as the generated spec; the base bracket 50-51 is the last one that starts at or below Lv50). Every changed entry carries `basis: ...e27-arc:<edit>`; each bracket lists its edits in `e27Edits` (ignored by the loader).
- `src/Reimagined.Runs/ArcherSpecOverlay.cs`: `Apply(jobsDirectory, jobId, spec)` returns the spec with the overlay brackets in place of the base brackets they cover. Only ARC and BRD. It refuses to load when an overlay bracket's range does not match the base boundaries, for example after a regeneration with other brackets. Jobs without an overlay file are returned unchanged.
- `tools/job_audit/arc_spec_overlay.py`: rebuilds the overlay from `data/jobs/spec-rotations/{arc,brd}.json`. Run `python -I -B -X utf8 tools/job_audit/arc_spec_overlay.py <root> <root>/data/jobs/spec-rotations/overlays` after `spec_rotations.py` regenerates the base.
- `tests/Reimagined.ArcRotation.Checks/`: a new console check project: `dotnet run -- <project-root>`, exit 0 when everything passes.

## Switches
- Patch 01 alone changes nothing at runtime. No loader reads `overlays/`.
- H1 (patch 02) makes JobData.Apply merge the overlay. It then affects only ARC/BRD and only when `CombatRules.SpecRotations` is on (the host default, docs/original-client-play.md:2609-2620). BRD's live planner does not read the spec (see "BRD route"), so H1 changes the ARC live rotation only.
- H2 (described, not patched; shared code): `Planning.cs` `case "charged-arrow"` switches to the area arrow at `>= 3` enemies and fires before the spec weave on the outline path. The overlay's 死亡箭雨 entry at 2 targets (E4) only decides once that literal becomes 2 or the selector leaves arrows to the spec. Suggested one-line change: `>= 3` -> `>= 2` in that selector, a sheet-derived breakpoint (E4). Needs a decision because it also changes the legacy BRD strategy path.
- H3 (decision, not patched): BRD has no `autoRotation` block (`data/jobs/curated/brd.kit.json`; BRD is absent from `data/jobs/curated/auto-rotation-models.json`). The BRD spec, base and overlay alike, is dead at runtime. BRD plans through `data/jobs/strategies/brd.json` (legacy selectors). Moving BRD to the spec path needs an `autoRotation` block in brd.kit.json plus a `"BRD": "outline-v1"` row in the shared models file. The checks run BRD through that path with a test-only injection to show what the overlay would do.

## What the original grants vs what the server does (Lv1-50)

Sheet = `data/original-client/progression/ARC.json` `actions` (TC 7.3 Action/ClassJob/Trait read by gen_progression.py) and
`data/jobs/generated/{arc,brd}/actions.json` (Action text brackets). All MEASURED from those files.

| action (id, Lv, gate) | sheet values used | server before | after overlay |
|---|---|---|---|
| 強力射擊 97 L1 | potency 160, GCD 2.5 s, 20% 鷹眼 30 s from L2 (trait 17) | filler | same |
| 直線射擊 98 L2 | 200, needs 鷹眼 (L38: or 紛亂箭) | st list yes; **solo lists at 2-3, 6-11, 18-23, 35-37 skip it** | E3: on 鷹眼 in every solo list |
| 猛者強擊 101 L4 | +15% 20 s, recast 120 s | on cooldown; **soloOgcd `[]` at 6-7 and 10-11 (never alone), `[失血箭]` only at 12-14/18-23** | E13: solo uses the party oGCD list; E14: `target.ttk>=20` (data/jobs/rotations/arc.json:151, S2/S3) |
| 毒咬箭 100 L6 | 100 + DoT 15, 45 s | absent-check only, no TTK gate before 30 | E12: `target.ttk>=15` (rotations/arc.json:222, breakeven 100+15n>160) |
| 失血箭 110 L12 | 130, 2 charges, 15 s | yes (charged-arrow selector + spec) | same |
| 後躍射擊 112 L15, quest 65604 | no potency in the 7.3 text (射擊目標，同時後跳10米距離) | not in the catalog | unchanged: owned-but-unused utility (OPEN, below) |
| 連珠箭 106 L18 | 110 per target (12 m cone; engine 12 m circle, adaptation in curated/arc.json) | AoE at 3 | E7: AoE at 2 (220 > 160) |
| 廣域群射 36974 L25 | 140 per target, needs 鷹眼; under 紛亂箭 220 | AoE at 3 | E7: at 2 (280 > 200) |
| 風蝕箭 113 L30, quest 65612 | 60 + DoT 20, 45 s | **no status condition at 30-37 and 40-51: recast every GCD** | E1: `status.target:arc.windbite\|風屬性持續傷害 remaining<=3` (+ `target.ttk>=18` where missing) |
| 紛亂箭 107 L38 | 10 s; 直線射擊 ×3 hits, 廣域群射 220 | **missing at 38-39**; its 直線射擊 entry sat below both DoTs | E2: added at 38-39; E10: 紛亂箭 spender first (aoe: 廣域群射 at >=3, else 直線射擊) |
| 賢者的敘事謠 114 L30, quest 66621 (BRD) | 45 s, recast 120 s | spec: cooldown.ready | E5 with 軍神 |
| 光陰神的禮讚凱歌 3561 L35, quest 66622 (BRD) | cleanse/ward, 45 s | role path (Planning.cs PlanCleanse / RoleRotation cleanse) | unchanged |
| 軍神的讚美歌 116 L40, quest 66623 (BRD) | 45 s, recast 120 s | **spec casts it right after 敘事謠 and cuts it** | E5: each song waits until the other song's recast is <= 75 s (120-45) |
| 死亡箭雨 117 L45, quest 66624 (BRD) | 100 per target in 8 m, shares 失血箭 charges | **not in the BRD spec** | E4: before 失血箭 at >=2 targets in 8 m (H2 pending) |
| 戰鬥之聲 118 L50, quest 66626 (BRD) | 20 s, recast 120 s | on cooldown | same |
| 傷腿 7554 L6, 傷足 7553 L10, 速行 7557 L20 | utility, no potency | not implemented | unchanged (utility, not damage) |
| 內丹 7541, 傷頭 7551, 親疏自行 7548 | role | role duties in front | unchanged |

Traits: 強力射擊效果提高 17 (L2, value 0 in the extract; it is the 鷹眼 proc), 技能傷害提高 18 (L20, 10%) / 20 (L40, 20%) are in the kit;
連珠箭效果提高 283 (L25: 連珠箭 gains the 鷹眼 proc) is in the catalog as `hawksEyeFromLevel 25`. No trait change in this patch.

## Edits and evidence labels
- E1 風蝕箭 refresh guard: MEASURED defect (spec file has only `target.ttk>=18` at 30-37/40-51, and the scratch simulation cast 風蝕箭 48 times in 120 s at Lv30 vs a boss). The 3 s window is INFERRED: it is the kit's `dotRefreshSeconds` 3 (project-data) and the existing 52-53 entry uses the same form.
- E2 紛亂箭 at 38-39: MEASURED (Action 107 ClassJobLevel 38; absent from both specs at 38-39).
- E3 solo 直線射擊 on 鷹眼: INFERRED from potencies (200 > 160, no cost; Action 97/98). The derived oracle's solo lists have `basis: null`, so they give no reason to skip it.
- E4 死亡箭雨: breakpoint 2 INFERRED from potencies (2×100 > 130; Action 117/110 text; shared recast per Action 117 text 與失血箭共用複唱時間).
- E5 song exclusivity: MEASURED values (Action 114/116 Recast100ms 1200, 45 s in their text). The rule that a new song replaces the current one is the engine's (Casting.cs:426-430). INFERRED to match the original.
- E7 area breakpoint 2: INFERRED from potencies (連珠箭 110, 廣域群射 140 per target, no falloff written in the 7.3 text). 連珠箭's cone is checked as a 5 m count around the target (existing proxy).
- E10 紛亂箭 order: INFERRED from Action 107 text (3 hits of 200 = 600 > every other GCD; 廣域群射 220×n wins at n>=3).
- E12/E14 TTK gates: taken from data/jobs/rotations/arc.json (sourced S2/S3 in that file). The thresholds are INFERRED, not sheet values.
- E13 solo oGCD = party list: INFERRED. Raging Strikes is pure gain, and the derived soloOgcd lists were inconsistent across brackets.

## What was run (scratch copy outside the repo)
Scratch: `%TEMP%/claude/s/190163945200/scratchpad/arcw`, with copies of src/Reimagined.{Runs,Combat,Geometry} and data/jobs, the working-tree state of 2026-12-12. Built with work/engine_route/dotnet, private `--artifacts-path`, `-m:1`, the given env. 0 warnings, 0 errors (Runs has TreatWarningsAsErrors).
- `Reimagined.ArcRotation.Checks` without H1: 17 passed, 0 failed (checks-output.txt). The overlay is applied inside the test.
- The same with H1 applied to the scratch JobData.cs: 17 passed, 0 failed. The test detects the hook and keeps a base-spec catalog for comparison.
- Bands: Lv1-15 (5 checks: 1, 6, 6 solo, 7/11 solo, 15 with and without quests), Lv16-30 (4: 18 pair, 25 pack, 30 boss, 30 without 65612), Lv31-50 (5: 38, 40/45/50 ARC, BRD songs, BRD arrows and quest gates, BRD live path unchanged), data (3).
- Measured in the simulation (120 s, attack-free 50M-HP boss dummy, solo actor, engineering only):

  | ARC level | damage after | damage before | 風蝕箭 casts after / before |
  |---|---|---|---|
  | 30 | 10996 | 4458 | 3 / 48 |
  | 40 | 12429 | 4919 | 3 / 48 |
  | 45 | 12429 | 4919 | 3 / 48 |
  | 50 | 12361 | 5666 | 3 / 45 |

  BRD on the forced spec path: the base spec cut 賢者的敘事謠 with 軍神的讚美歌 2-3 s after it started (Lv40 and Lv50); the overlay never cut a song in 240 s.
- Python: the generator ran with work/original-client-study/venv (-I -B -X utf8), reading the repo specs read-only and writing only to the scratch dir.

Not run: the repo's existing suites (Reimagined.Server.Checks PacingChecks E22 spec checks, Combat.Checks, JobSim). Server.Checks needs host data and state outside this lane. With H1, the PacingChecks ARC traces may change and need a rerun by the integrator. Also not run: work/e14/run-suites.sh (forbidden), any server or client, tools/job_audit/check_enemy_names.py (no encounter change).

## Integrator steps
1. `git apply 01-arc-brd-spec-overlay.patch`. Optionally add the test project to whatever suite list runs check projects. `dotnet run --project tests/Reimagined.ArcRotation.Checks -- .` should print `17 passed, 0 failed`.
2. To activate: `git apply 02-jobdata-hook.patch` (line 56 of JobData.cs: `kit.Spec = ArcherSpecOverlay.Apply(jobsDirectory, job.Id, StrategyConditions.ReadSpec(specPath));`). Rerun the Server.Checks pacing/E22 checks.
3. Decide H2 (charged-arrow 3 -> 2) and H3 (BRD onto the spec path).
4. After any `spec_rotations.py` regeneration, rerun `tools/job_audit/arc_spec_overlay.py`. The loader refuses to start if the bracket boundaries moved.

## OPEN
- 後躍射擊 (112, quest 65604 西爾瓦爾的弓術訓練): the 7.3 text has no potency. It stays out of the rotation as owned-but-unused utility. Its quest gate is not enforced anywhere because no catalog ability exists (class-ARC.md M4).
- The engine's 紛亂箭 status multiplies any weaponskill ×3 and is consumed by any weaponskill (archer-starter.json `appliesTo: weaponskill`). The sheet limits it to 直線射擊 (3 hits) and 廣域群射 (220). The overlay orders the spender first so the buff lands on 直線射擊; 廣域群射 under 紛亂箭 is 420 per target in the engine vs 220 in the sheet. Not fixed (engine semantics, shared).
- 軍神的讚美歌 / 戰鬥之聲 are direct-hit effects in the sheet but damage multipliers in the catalog (adaptation, not MEASURED).
- 鷹眼 status id: the engine uses 3861; the generated text candidate is 123. Not verified (rotations/arc.json openQuestions).
- Breakpoints (E3/E4/E7) and TTK gates are potency arithmetic, not measured play.

## Questions only a live session can answer
1. With H1 on, does an ARC companion or player at Lv30+ show 風蝕箭 about every 42-45 s on a long target instead of every GCD, and does the client accept the cadence (cast bar, status icon 風屬性持續傷害)?
2. At Lv38+, after 紛亂箭, does the next 直線射擊 show three hits in the client's flytext for the server's single ×3 result? The wire shape of a 3-hit action is unknown.
3. Live kill time of ARC Lv5-15 on field monsters (class-ARC.md: only Lv1 is measured): does E3/E13 change the Lv1-15 pacing (10 s target)?
4. Once BRD is a companion on the spec path (H3): does the client show a song replacement (status 賢者的敘事謠 -> 軍神的讚美歌) only after 45 s, as the overlay plans?
