# Lane rotation-MRD (E27): MRD 斧術士 / WAR 戰士 automatic rotation, Lv1-50

Patch lane. Nothing in the main tree was changed. No git writes. Everything here is an engineering check of the .NET combat rules. No client, server or game was started, and nothing here says how the client behaves.

## Deliverables

| File | What |
|---|---|
| `0001-mrd-war-class-spec-lv1-50.patch` | NEW files only (5): `tools/job_audit/class_spec_mrd.py`, `data/jobs/spec-rotations-class/mrd.json`, `data/jobs/spec-rotations-class/war.json`, `tests/Reimagined.RotationMRD.Checks/{Reimagined.RotationMRD.Checks.csproj,Program.cs}` |
| `0002-optional-jobdata-class-spec-hook.patch` | OPTIONAL one-line hook in `src/Reimagined.Runs/JobData.cs` (after line 53, `var specPath = ...`). This is the only change to an existing file. The integrator decides whether to apply it. |
| `run-class-spec.txt` | test output with the class spec: 16/16 PASS |
| `run-generated-spec-negative-control.txt` | the same test with the current generated spec in place of the class spec: 11/16. The 5 FAIL lines are exactly the behaviours this patch changes. |

`git apply --check` from the repo root passes for 0001 alone and for 0001 + 0002 together. It was run against HEAD 2843b51 plus the writer's working tree at the time. Patch sha256: 0001 `90db5e2a…804d`, 0002 `0e2d95b3…2233`.

## Switches / inertness

- 0001 is inert until registered. `JobData.LoadManifest` reads only `data/jobs/spec-rotations/<job>.json`, so the new `spec-rotations-class/` folder is not read by any loader. The new test project is not in any suite script.
- Registering it means applying 0002, the one-line hook:
  `if (File.Exists(Path.Combine(jobsDirectory, "spec-rotations-class", abbr + ".json"))) specPath = Path.Combine(jobsDirectory, "spec-rotations-class", abbr + ".json");`
  After the hook, MRD and WAR load the class spec. Every other job is unchanged. The engine still uses spec rotations only when `CombatRules.SpecRotations` is on (OF_SPEC_ROTATION, default on in the front). OF_SPEC_ROTATION=0 still returns to the E21 planner.
- The class spec files are generated: `python tools/job_audit/class_spec_mrd.py [root] [outdir]` reads the generated `data/jobs/spec-rotations/{mrd,war}.json`. Re-run it after `tools/job_audit/spec_rotations.py` regenerates those files. The test fails if the generated Lv4-5 solo list or the Lv45-47 AoE list changes underneath.

## Comparison: original grants vs implementation (Lv1-50)

Action rows MEASURED from `data/original-client/progression/MRD.json` (TC Action / Trait sheets) and `data/jobs/generated/war/actions.json` (TC 7.3 tooltips). Ability rules are in `data/jobs/marauder-starter.json` and `data/jobs/job-promotions.json`.

| Lv | Action (TC) | Gate | Rule ability | Values in rule vs sheet | Rotation before | Rotation after |
|---|---|---|---|---|---|---|
| 1 | 31 重劈 | - | mrd.heavy_swing | 150 = 150 | st | st |
| 4 | 37 凶殘裂 | - | mrd.maim | 100 / combo 250 = sheet | st; **solo Lv4-5 = 重劈 only** | solo list dropped, so the combo is used alone too |
| 6 | 38 狂暴 | - | mrd.berserk | recast 60, 15 s, 3 stacks = sheet; dmg x1.5 OPEN (see below) | ogcd | unchanged |
| 8 | 7531 鐵壁 | role | tank.rampart | role duty (RoleRotation) | - | unchanged |
| 10 | 41 超壓斧 | - | mrd.overpower | 110, 5 m around self = sheet | aoe at >= 3 | **aoe at >= 2 for Lv10-25** |
| 10 | 48 守護 | - | mrd.defiance | stance, auto-on (adaptation, plan doc item 5) | - | unchanged |
| 12 / 15 / 18 / 22 / 32 / 48 | 7540 下踢 / 7533 挑釁 / 7538 插言 / 7535 雪仇 / 7548 親疏自行 / 7537 退避 | role | tank.* | role duty | - | unchanged (雪仇: no MRD/WAR catalog ability, kit note) |
| 15 | 46 飛斧 | quest 65852 斧刃之聲 | mrd.tomahawk | 150, 20 m = sheet | ranged uptime (RoleRotation) | unchanged |
| 26 | 42 暴風斬 | - | war.storm_path | 100 / combo 380, heal 250 = sheet; +20 獸魂 from Lv35 | st | AoE list finishes 暴風斬 before 超壓斧 unless >= 4 enemies |
| 30 | 40 戰慄 | quest 65855 斬斷宿怨之日 | mrd.thrill_of_battle | 90 s, +20 % max HP, 10 s = sheet | mitigation duty | unchanged |
| 35 | 49 原初之魂 (WAR) | quest 66586 破壁 | war.inner_beast | 330, 50 獸魂 = sheet | st (gauge rules) | unchanged st; AoE keeps the overcap rule |
| 35 | trait 249 獸魂 (WAR) | quest 66586 | kit resource beastGauge unlock 35 | see OPEN | - | - |
| 38 / 42 | 44 復仇 / 43 死鬥 | - | mrd.vengeance / mrd.holmgang | 120 s 30 % 15 s / 240 s 10 s = sheet | mitigation duty | unchanged |
| 38-39 | - | - | - | - | aoe at >= 2 | **aoe at >= 3** (no 秘銀暴風 yet: 2 x 110 < 260) |
| 40 | 16462 秘銀暴風 (WAR) | quest 66587 原始熔岩 | war.mythril_tempest | 100 / combo 140, grants 戰場風暴 = sheet | aoe only at >= 3 | **WAR Lv40-49: 超壓斧 -> 秘銀暴風 at >= 2, only when 秘銀暴風 is owned**; without the quest a pair keeps the single-target chain |
| 45 | 51 鋼鐵旋風 (WAR) | quest 66589 較量 | war.steel_cyclone | 160 AoE, 50 獸魂 = sheet | **missing from the Lv45-49 AoE lists** (present only from Lv50) | added at the top of the Lv45-49 AoE lists (gauge >= 50, >= 3 enemies) |
| 50 | 45 暴風碎 | - | mrd.storm_eye | 100 / combo 380, 戰場風暴 30 s (+30, cap 60) = sheet | st (refresh at <= 15 s) | unchanged st; also in the MRD Lv50 AoE list |
| 50 | 52 戰嚎 (WAR) | quest 66590 頂級戰士 | war.infuriate | +50 獸魂, 2 charges, 60 s = sheet | ogcd (+ RoleRotation gauge generator) | unchanged |
| 50 | - | - | - | - | aoe at >= 2 | **aoe at >= 3** (single target keeps 戰場風暴: 286 > 275) |

Missing action rules: none. Every MRD/WAR action Lv1-50 has a rule ability (MEASURED: test "per-level original grants", 1291 job/level/action pairs, plus 6 quest gates). The defects were in the rotation choices listed in bold.

## Evidence labels

- MEASURED: potencies, combos, recasts, gauge costs, durations and quest gates. Sources are the TC Action rows 31, 37, 38, 40, 41, 42, 43, 44, 45, 46, 48, 49, 51, 52 and 16462 (`data/jobs/generated/war/actions.json` parsed.levelBrackets, sheet.unlockQuest) and `progression/MRD.json` byLevel / clientGates.questGated.
- INFERRED: every breakpoint (script header of `class_spec_mrd.py`). This is arithmetic per 2.5 s GCD on the sheet potencies. It assumes equal hit chance and ignores crit/DH variance and enmity. The 戰場風暴 refresh at <= 15 s is kept from the generated simulator. The beast gauge is assumed absent below Lv35 (kit `unlockLevel` 35, `GaugeMaximum` -> `MaximumAt`; read in code, not run separately).
- OPEN:
  1. `mrd.berserk` uses `damageDealtMultiplier 1.5` for "必定暴擊並且直擊". The real factor depends on the crit/DH stats. This is pre-existing and not changed.
  2. The beast gauge accrues from Lv35 even without quest 66586 (trait 249 is quest-gated in the sheet; the kit resource gates by level only). It is harmless now because 原初之魂 / 鋼鐵旋風 / 戰嚎 are quest-gated too. It is not changed because it is a shared resource rule.
  3. When to use 狂暴 (no TTK gate below Lv35 vs kit `burstTtkMinSeconds` 15) is kept from the generated spec. It is not settled by the sheets.
  4. 飛斧 ownership at Lv15 without 65852 under OF_QUEST_LOCK_INTERIM (plan class-MRD.md item 1) is not touched.

## What I ran

- Scratch build outside the repo (`%TEMP%/claude/.../scratchpad/mrd`). Sources came from `git archive HEAD` of src/Reimagined.{Runs,Combat,Geometry} plus the new files. Built with work/engine_route/dotnet using a private --artifacts-path: 0 warnings, 0 errors.
- `Reimagined.RotationMRD.Checks <repo root> <scratch class-spec dir>` (reads repo data read-only): 16/16 PASS. That is 2 data checks plus the per-band checks: 1-15 (5 checks), 16-30 (4), 31-50 (5).
- The same tests with the generated spec as the "class spec" (negative control): 11/16, failing exactly on Lv5 solo, Lv12 pair AoE, Lv28 combo finish, Lv42 秘銀暴風 pair and Lv46 鋼鐵旋風.
- The hook (0002) applied in the scratch copy, run against a scratch copy of data/jobs plus the class spec folder: 16/16 PASS (before the cosmetic UTF-8 console line was added).
- Applied 0001 with `git apply` in an empty scratch folder. The files are identical to the built ones (EOL aside), and re-running the script reproduces both JSON files.

Not run: tests/Reimagined.Server.Checks PacingChecks (MRD pacing with spec on; it may change once the hook is applied), Combat.Checks, JobEngine.Checks, tools/job_audit/check_enemy_names.py (no monster or placement change), and anything in the client.

## Questions only a live session can answer

1. Kill-time change at Lv10-25 and Lv40-49 in pairs of field mobs (AoE at 2 targets), e.g. two 碼頭溝鼠 in 134 at Lv10+. Does the client show 超壓斧 / 秘銀暴風 with the right animation and the 戰場風暴 status icon?
2. After 65852 / 66586-66590 become reachable: does the client accept the quest-gated actions only after the quest-complete flag (gate 0x8aac70, packet UNKNOWN per progression/MRD.json)?
3. Does the WAR gauge HUD show 獸魂 spending by 鋼鐵旋風 at Lv45 (the WAR gauge packet layout is UNKNOWN)?
