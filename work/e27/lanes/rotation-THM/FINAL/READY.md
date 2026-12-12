# rotation-THM FINAL (2026-12-12, against HEAD 26eea7f6)

## Verdict
**ready**. Apply 0001 and 0003. 0002 stays on **hold**: it changes BLM damage, stops 魔泉 from being cast at Lv42+, and skips the PlanElemental overkill/Swiftcast guard. It has had no party measurement. It is kept as `HELD-0002-spec-target-for-element-transitions.patch.txt`, outside the apply set.

Everything here is engine-only evidence from a scratch harness: an inert dummy, no client, no party.

## Version chosen
No Codex version exists (`work/codex/takeover2/rotation-THM` is absent), so this is the lane's own version. No WAVE*-SUMMARY.md file has a row for this lane. Its REVIEW items are applied:
- 0001 and 0003 integrate together.
- 0002 is held.
- The BLM overlay hash is still current: the generated `data/jobs/spec-rotations/blm.json` at HEAD has sha256 33ea808a…c799, the same value as in overlays/blm.json's note, so `make_overlays.py` does not need a rerun.

Three changes in this pass, all decided by me:
1. **Default-off switch.** The 0003 hook now runs only when `OF_THM_SPEC_OVERLAY=1`. Spec rotations are on by default on the front (`OF_SPEC_ROTATION` != "0", Program.cs:297). Without the switch the overlay would therefore be live the moment the hook landed. The sibling lanes GLA and MRD gate their hooks the same way.
2. **Job restriction.** `SpecOverlay` now serves only THM and BLM (`SpecOverlay.Jobs`). rotation-ARC places `overlays/arc.json` and `overlays/brd.json` in the same folder with its own `ArcherSpecOverlay` loader. The generic loader would otherwise apply those files a second time.
3. **New check.** `hook_is_default_off_behind_OF_THM_SPEC_OVERLAY_and_serves_only_thm_blm` covers both changes.

## Files the patch adds or changes
`FINAL/0001-thm-spec-overlay-and-checks.patch` (sha256 a8ab1ea0…b835) adds new files only:
- `src/Reimagined.Runs/SpecOverlay.cs`
- `data/jobs/spec-rotations/overlays/thm.json`
- `data/jobs/spec-rotations/overlays/blm.json`
- `tests/Reimagined.ThmRotation.Checks/`: csproj, Program.cs, Checks.cs, Harness.cs, Probe.cs, Variants.cs

`FINAL/0003-jobdata-overlay-hook-OF_THM_SPEC_OVERLAY.patch` (sha256 645947ba…7b20) adds one line in `src/Reimagined.Runs/JobData.cs` after `kit.Spec = StrategyConditions.ReadSpec(specPath);`. That line must come before `ValidateSpec`.

`git apply --check` passes from the repo root for each patch, and for 0001 followed by 0003 in a scratch apply.

## Hooks the integrator must add
0003 is the hook. If you add it by hand, use:
`if (Environment.GetEnvironmentVariable("OF_THM_SPEC_OVERLAY") == "1") jobErrors.AddRange(SpecOverlay.Apply(kit.Spec, jobsDirectory, abbr));`
Put it right after the ReadSpec line in `JobData.LoadManifest` and before `ValidateSpec`.

## Switch
`OF_THM_SPEC_OVERLAY=1`, default off. It only has an effect while `OF_SPEC_ROTATION` is not `0`, which is the default.

## What it would make playable
0 quests. The capability it adds, with the switch on:
- **THM Lv35-51 automatic rotation keeps casting.** Without the overlay the harness idles 66-69 s of 90 s; with it, 0 s. It returns to ice through 星靈移位 and 暴雪, uses 雷電 on 雷雲, and casts 醒夢.
- **BLM Lv40-49 AoE without 冰寒 (66611) leaves ice.** The harness measured 31662 → about 50442-51111 damage per 300 s on three targets.
- With 66611 owned, BLM behaviour is unchanged.

Live measurements still needed (STATUS questions 1-2):
- A THM Lv35+ in the original client: does the Umbral Ice gauge show stage 1 and the 雲砧 status after the server-driven 星靈移位 → 暴雪?
- Is Fire III from Umbral Ice at ≥ 9600 MP accepted without a refusal?
- Is 崩潰 accepted while walking?

Without 0002, the overlay's Fire III entries stay dead. Fire III then comes from the PlanElemental fallback, as today.

## Checks run
Scratch tree from `git archive HEAD` (src, tests, data/jobs, data/original-client/progression), built with work/engine_route/dotnet and a private `--artifacts-path`.

| Setup | Result |
|---|---|
| 0001 only (no hook), `OF_THM_SPEC_OVERLAY=1` | 7 PASS + 1 SKIP. Info: hook not applied, THM Lv35 source stays generated (`derived-rotations.json#BLM.L35`), so 0001 alone is inert |
| 0001 + 0003, switch unset | 7 PASS + 1 SKIP (0002 check). Info: hook path THM Lv35 idles 69.0 s, as expected with the switch off |
| 0001 + 0003 + rotation-ARC 01 overlays present, `OF_THM_SPEC_OVERLAY=1` | 7 PASS + 1 SKIP. Info: THM Lv35 idles 0.0 s; ARC/BRD unchanged by SpecOverlay |
| Compile with 0001 + 0003: Server.Checks, OriginalFront, Combat.Checks, Runs.Checks | 0 warnings, 0 errors each |

Not run:
- Server.Checks PacingChecks. It reads `state/conversion-cache/field-hunts` (PacingChecks.cs:49, verified), which may not be copied to scratch. It was not needed: the switch is off by default, so PacingChecks paths are unchanged by construction. Run it with `OF_THM_SPEC_OVERLAY=1` when turning the switch on; its THM Lv40 check asserts class-usable actions.
- Combat.Checks execution (earlier lane run: 115/1, identical before and after).
- JobSim golden traces, run-suites.sh, the client.

## Conflicts with other lanes
**JobData.cs, same lines 53-57.** Each pair below was tested in scratch:

| Lane patch | Mechanism | With THM 0003 |
|---|---|---|
| rotation-GLA FINAL/0002 | replaces the ReadSpec line, `OF_GLA_SPEC_OVERLAY` | conflicts |
| rotation-ARC 02-ACTIVATE | replaces the ReadSpec line, ungated | conflicts |
| rotation-MRD FINAL/0002 | inserts before the `if`, `OF_MRD_CLASS_SPEC` | applies on top |
| rotation-CNJ 0002 | hooks OriginalFront/Program.cs instead | no conflict here |

The integrator should hand-merge one combined block in this order:
1. MRD path choice.
2. ReadSpec, wrapped by ARC/GLA's loaders.
3. The THM line.
4. ValidateSpec.

**Overlay folder.** rotation-ARC writes `overlays/arc.json` and `overlays/brd.json`; rotation-THM writes `overlays/thm.json` and `overlays/blm.json`. No file collides, and each loader is now limited to its own jobs. GLA and CNJ use `data/jobs/spec-overlays/`, and MRD uses `data/jobs/spec-rotations-class/`, so neither collides.

**Quest lanes.** class-THM and job-BLM define the quests that gate 崩潰 65886, 魔法護盾 65889 and BLM 66609-66614. They do not touch rotation files. Their quests decide which gated actions a live character owns.
