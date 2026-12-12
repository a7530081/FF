# REVIEW rotation-GLA (2026-12-12, HEAD cd242cec)

There was no earlier REVIEW.md, so this review was done for the integration pass.

- **Applies cleanly.** `git apply --check` of 0001 and 0002 from the repo root at HEAD cd242cec passes, separately and together. No commit since the lane base 2843b51 touches data/jobs, tools/job_audit, src/Reimagined.Combat or JobData.cs. The main tree has no uncommitted edits under src, tests, data/jobs or tools/job_audit.
- **New files only.** 0001 is five new files. 0002 is the one-line JobData hook.
- **Inert / default-off.** With 0001 only, nothing calls `GlaSpecOverlay`. With 0002 the overlay acts only when `OF_GLA_SPEC_OVERLAY=1`. I measured this in scratch: the checker prints `loader hook active: no` at 0 and `yes` at 1. The hook returns the same spec instance for every job other than gla/pld.
- **Names verbatim.** 15 rows checked against `named_tables/exd` with tools/job_audit/local_excel.py, 15/15 match:
  - Action 9 先鋒劍, 20 戰逃反應, 15 暴亂劍, 7381 日全蝕, 24 投盾, 21 戰女神之怒, 29 深奧之靈, 16457 日珥斬, 23 厄運流轉, 3542 盾陣, 27 保護, 30 神聖領域;
  - Trait 317 防護精通, 209 忠義精通;
  - Quest 65798 箭雨中的勝機, 66591 自由騎士的誓約.
  - Quest 66593, cited by id only, is 失望、憤怒、責任 in the sheet.
- **Nothing invented.**
  - Thresholds are arithmetic on the generated sheet potencies, and the checker recomputes them for every level GLA 6-50 and PLD 30-50.
  - The 戰逃反應 melee gate reuses the engine's existing 3.5 m atom.
  - The OPEN items (保護, the 厄運流轉 DoT, 盾牌猛擊 as a GCD, 親疏自行 / 退避) are left open, not guessed.
- **Tests assert something.** 13 checks, using Require on planner sequences. They include negative controls: the generated spec must NOT use 日全蝕 at 2 targets, 投盾 must not appear without 65798, and 日珥斬 must not appear without 66593.

## Must-fix
None.

## Integrate-after-fix
None.

## Notes for the integrator
- The 0002 hook line is the same line that rotation-ARC 02 replaces. It is also the trailing context of rotation-MRD 0002 and the neighbour of the rotation-THM 0003 insert. Compose them by hand, as shown in FINAL/HOOKS.md.
