# REVIEW: kit-PLD (read-only review, 2026-12-13)

Verdict: **integrate** (data plus optional hooks; low risk). Two notes for the integrator, no blocking fix.

## Checks
- applies: `git apply --check FINAL/kit-PLD.patch` OK on current tree.
- new files only: 13 `new file mode` entries, no edits or deletions (6 data json, PaladinKit.cs, SupersededAbilities.cs, 3 test files, 2 tools/e28_kits scripts).
- inert: PaladinKit / SupersededAbilities are not referenced anywhere in src/ (grep empty); activation needs `--apply` plus `apply_pld_hooks.py` (HOOKS.md).
- absolute user paths: none in the patch (no drive-letter or C:/Users strings).
- sheet match: all 46 actions compared with data/jobs/generated/{pld,gla}/actions.json: id, name, unlock level, unlock quest id, cast, recast all equal (11 "quest" mismatches were only an extra `status` key in the sheet object; ids and names equal). Potency: every bracket start equals the sheet parsed potency, except 先鋒劍 Lv84/94 (200/220) and 暴亂劍 Lv84/94 (140/170), which come from sheet trait text in generated/pld/traits.json ("先鋒劍的威力：200", "暴亂劍的威力：140"), so they are legitimate. Spot-checked by eye: 先鋒劍 150, 日全蝕 120, 深奧之靈 270, 瀝血劍 700, 調停 2 charges/30 s, 榮耀之劍 Lv100 1000, 絕對統治 Lv96 60 s, 武裝戍衛 quest 68111, 聖靈 1.5 s cast (all consistent with the sheet).
- web-informed: STATUS.md labels rotation order and MP-restore amounts as web-informed with URLs; ids, potencies, recasts, unlocks are sheet-only. Inferred items are labelled (opener, AoE thresholds, manaPerThreeSeconds 200).
- nothing invented: gaps (保護, 武裝戍衛, tank AI, 盾牌猛擊 GCD) are listed as not modelled.
- tests: Program.cs has real assertions (about 20 check sites: sheet equality at each level, rule drives R1-R9, mutation test, hook-mode asserts). Not re-run here (read-only).
- STATUS honest: states headless rules engine only, no client evidence, no suites run.

## Notes for the integrator
1. `data/jobs/spec-rotations/pld.json` is generated ("do not edit by hand"); rerunning tools/job_audit/spec_rotations.py overwrites it. Re-apply after the generator or special-case PLD.
2. Conflicts with rotation-GLA overlay at Lv30-53 and with the other lane edits to gladiator-starter.json / pld.kit.json; apply this lane first and rerun the GLA checks. Level >50 not reachable through RunService until blk-level-cap lands.
