# READY: kit-NIN (2026-12-13, HEAD 021a8c61)

## Verdict
**Ready, together with the hooks.** The patch alone is inert: 15 new files, measured to change nothing. It goes live with HOOKS.md:
- C1-C3: three one-line engine hooks.
- D1-D7: seven file copies.
- E1: a golden regeneration.

There is no runtime switch. Revert the C and D steps to turn it off.

## Patch
- **File:** `work/e27/lanes/kit-NIN/kit-NIN.patch` (sha256 3088a2e5d5ff80ba8ae23e3718a9388fd22d928bdac2798f66e91549bb16211b).
- **Apply check:** `git apply --check` passes at HEAD 021a8c61.

## What it unblocks
- **ROG 雙劍士 1-50 and NIN 忍者 30-100 automatic combat** on the rules host path (spec rotations), with every TC action the job owns at each level, quest-gated as in the sheet.
- **AI companions use the same path.** Companions are exempt from quest gates in RunService, but owning a skill still follows the level rule.
- **Gauges** 忍氣, 風纏 and 月影雷獸預備 in the rules snapshot (`resources`).
- **Data for the wire side** (gauge_wire.py has no NIN table yet).
- **Lv51-100 brackets** can be exercised as soon as the front cap (blk-level-cap A1-A8) is raised. The rules engine already levels to 100.

## Results
Scratch run, tree i = patch + C + D:
- JobSim:
  - validate ok (192 level tables);
  - roles 26/0;
  - rotation 12/0.
  - starters 27 scenarios / 1 failure: only NIN L50 dummy/pack change (Trait 584), handled by HOOKS E1.
- route_rotation: 45/45 in both the p and i trees.
- Combat.Checks: 115/1 in both trees. The failure is the same environmental Totorak collision pack, missing from scratch.
- NinKit.Checks on the final tree: 38/0.

## Conflicts with other lanes
- **D1-D7 files.** These overwrite `rogue-starter.json`, `curated/{rog,nin}{,.kit}.json` and `spec-rotations/{rog,nin}.json`. c5-shb-jobs FINAL lists `curated/nin.kit.json`, `curated/nin.json` and `spec-rotations/nin.json` as touched files, so merge with it by hand or apply D after it.
- **`spec_rotations.py`.** `tools/job_audit/spec_rotations.py` regenerates spec-rotations/nin.json and rog.json (HOOKS E2). kit-PLD has the same conflict.
- **Gameplay key names** are unique among the kit-* lanes. `statusPotency` was renamed to `potencyInStatus`, because kit-PLD uses `statusPotency` with an array value.
- **C# method names** carry a `Ninja` prefix and do not collide with PugilistGauges.cs (`gaugePotencyBonus`) or the other kit lanes' files.
- **Hook sites.** Casting.cs (after the positional line) and Kit.cs GaugeTransactions are also hook sites of rotation-PGL and kit-PLD. Each lane's hook is its own separate line, so the order between lanes does not matter.
