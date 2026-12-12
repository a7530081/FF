# READY: rotation-MRD (2026-12-12, HEAD cd242cec)

## Verdict
**ready**, after must-fix M1 (switch) and M2 (1-line context hook), both applied in this folder. See ../REVIEW.md.

## Codex version
**None.** There is no `work/codex/takeover2/rotation-MRD/`. There is no rotation row in takeover2 wave STATUS tables or in WAVE2-5 summaries.

## Files the patch adds
`FINAL/0001-mrd-war-class-spec-lv1-50.patch` has the same bytes as the lane's 0001 (sha256 90db5e2a…). It adds new files only:
- tools/job_audit/class_spec_mrd.py
- data/jobs/spec-rotations-class/mrd.json
- data/jobs/spec-rotations-class/war.json
- tests/Reimagined.RotationMRD.Checks/Program.cs
- tests/Reimagined.RotationMRD.Checks/Reimagined.RotationMRD.Checks.csproj

`FINAL/0002-jobdata-class-spec-hook-switch.patch` is NEW in FINAL and replaces the lane's 0002. It adds one line in src/Reimagined.Runs/JobData.cs after `var specPath = ...`:
```
if (Environment.GetEnvironmentVariable("OF_MRD_CLASS_SPEC") == "1" && File.Exists(Path.Combine(jobsDirectory, "spec-rotations-class", abbr + ".json"))) specPath = Path.Combine(jobsDirectory, "spec-rotations-class", abbr + ".json");
```

## Hooks the integrator must add
- The line above, from FINAL/0002. It commutes with rotation-GLA FINAL/0002.
- How it combines with rotation-ARC and rotation-THM: ../../rotation-GLA/FINAL/HOOKS.md.
- After any rerun of tools/job_audit/spec_rotations.py, rerun `python tools/job_audit/class_spec_mrd.py`. The checker fails if the generated base lists it rewrites have changed.
- No register.json: the lane defines no ids.

## Switch
`OF_MRD_CLASS_SPEC`, default off, on only at `1`. Spec rotations themselves still need `OF_SPEC_ROTATION`, which is on by default.

## What it would make playable
**No quests, duties or items: 0.** These are rotation changes for 斧術士 Lv1-50 and 戰士 Lv30-50. Each one still needs a live measurement:
1. **Lv4-5 solo:** the 重劈→凶殘裂 combo instead of 重劈 only. Needs live solo kill pacing.
2. **超壓斧 at 2 targets, Lv10-25.** Needs a live pull of two field mobs, for example 碼頭溝鼠 in territory 134. Check the client animation.
3. **WAR Lv40-49 超壓斧→秘銀暴風 at 2 targets, only with 66587 原始熔岩.** Needs the 戰場風暴 status icon checked in the client.
4. **鋼鐵旋風 in the Lv45-49 AoE lists, only with 66589 較量.** The WAR gauge packet layout is UNKNOWN, so the gauge HUD cannot be verified yet.

## Checks run
All in scratch from `git archive HEAD`. No game, no server, no run-suites.
- `git apply --check` from the repo root: FINAL/0001, FINAL/0002, both together, and together with rotation-GLA FINAL: OK.
- Real apply in scratch. `Reimagined.RotationMRD.Checks` built with 0 warnings and 0 errors:
  - 16/16 with `OF_MRD_CLASS_SPEC=0`;
  - 16/16 with `OF_MRD_CLASS_SPEC=1`.
- Probe through `JobData.LoadManifest` with the hook:
  - switch 0: MRD/WAR load `e22-spec-rotation-v1`;
  - switch 1: MRD/WAR load `e27-class-spec-mrd-v1`;
  - GLA is unchanged either way.
- `class_spec_mrd.py` regenerates mrd.json and war.json identically (EOL-normalised).
- Combined tree with the GLA, MRD, LNC and PGL 02 FINAL patches plus both hooks:
  - all four checkers pass at switch 0 and at 1;
  - JobSim validate ok;
  - starters 27/0.
- Names: 18/18 verbatim (REVIEW.md).
- Not run: Server.Checks PacingChecks, which needs config/state/spawn data. MRD pacing with the switch on is untested.

## Conflicts with other lanes
- **JobData.cs hook region.** Shared with rotation-GLA (commutes), rotation-ARC and rotation-THM (compose by hand, see the HOOKS.md above).
- **`data/jobs/spec-rotations-class/`.** No other lane uses this folder.
- **Ids.** No other lane defines `OF_MRD_CLASS_SPEC`, `class_spec_mrd.py` or `Reimagined.RotationMRD.Checks`. No register.json defines MRD/WAR ids.
