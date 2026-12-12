# REVIEW rotation-LNC (2026-12-12, HEAD cd242cec)

There was no earlier REVIEW.md, so this review was done for the integration pass.

- **Applies cleanly.** `git apply --check` of 01, 02 and both passes from the repo root at HEAD cd242cec. The touched JSON files are CRLF in the index and in the working tree (`git ls-files --eol`). The check passes against them.
- **New files only: no.** 01 edits 5 existing files:
  - data/jobs/lancer-starter.json;
  - data/jobs/curated/lnc.json and curated/drg.json;
  - data/jobs/spec-rotations/lnc.json and spec-rotations/drg.json, which are generated.

  02 is new files only (a test project).
- **Inert / default-off: no.** Once 01 is applied, 龍劍 is live wherever spec rotations are on (`OF_SPEC_ROTATION`, default on). There is no switch; reverting the patch turns it off. This is the same shape as rotation-ACN 0002, whose review marked it integrate. It adds a missing original Lv6 action rather than changing a design choice.
- **Generated files are real generator output.** I reran tools/job_audit/spec_rotations.py in scratch:
  - On HEAD data it reproduced every HEAD spec file.
  - On the patched catalog, lnc.json and drg.json are byte-identical to the patch.
  - In the combined tree with GLA, MRD and PGL, every spec file still reproduces.
- **Names verbatim.** 17 rows match the TC sheets:
  - Action 75 精準刺, 78 貫通刺, 83 龍劍, 90 貫穿尖, 87 開膛槍, 84 直刺, 85 猛槍, 92 跳躍, 86 死天槍, 88 櫻花怒放, 96 龍炎衝;
  - Status 116 龍劍, 2175 龍劍, 2720 龍槍;
  - Quest 65591 實力的證明, 65975 勇氣的證明, 66603 龍眼, 66605 無法抹消的爪痕.
- **Nothing invented.**
  - `sourceStatusId 116` is INFERRED. Status 116 and 2175 share the name and icon, and the lane says so.
  - Crit and heal are not modelled, and no multiplier was guessed.
  - The rear positional potency 140 is from the Action 88 text.
- **Tests assert something.** 15 checks. Against HEAD data, 7 of them fail, which are the intended changes. One INFO line documents that the Lv18-25 gap is a generator drop.

## Must-fix
None.

## Integrate-after-fix / notes
- **Scope beyond Lv50.** The generated change adds 龍劍 entries in the brackets Lv6-17, 26-63 and 80-100, but the tests stop at Lv50.
  - The `charges:lnc.life_surge>=2` entries (Lv88+) are inert: the catalog ability has no charges.
  - Lv18-25 and Lv64-79 have no 龍劍 because the generator drops `combo.step.hit2` on an oGCD. The fix belongs in the shared generator tool (STATUS OPEN).
- **After applying,** rerun spec_rotations.py so that evidence/jobs/spec-rotation-coverage.json is refreshed (it is not in the patch). `data/original-client/progression/LNC.json` `rulesImplemented` for 83 will still say false until work/lane-jobs/gen_progression.py is rerun.
