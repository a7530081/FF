# REVIEW rotation-ARC (read-only review, 2026-12-12; written by the FINAL pass, because the lane had none)

Verdict: integrate-after-fix (one fix, applied in FINAL).

## Patch shape
- `git apply --check` passes for 01, for 02 and for both, from the repo root at HEAD cd242cec.
- **01** adds 6 new files only:
  - `data/jobs/spec-rotations/overlays/arc.json` and `overlays/brd.json`
  - `src/Reimagined.Runs/ArcherSpecOverlay.cs`
  - `tools/job_audit/arc_spec_overlay.py`
  - `tests/Reimagined.ArcRotation.Checks/` (Program.cs and csproj)
- **02** is one line in `src/Reimagined.Runs/JobData.cs`.
- No network or process code, and no absolute user paths.

## Inert / default-off
- 01 alone is inert. Nothing reads `overlays/arc.json` or `overlays/brd.json` except ArcherSpecOverlay and the test. A probe in scratch shows the loaded ARC and BRD specs are identical to the generated files.
- Lane 02 was **not** default-off. Once the line landed it changed the live ARC rotation, because `OF_SPEC_ROTATION` is on by default.
- The sibling lanes (THM FINAL, GLA, MRD, CNJ) all gate their hooks behind an `OF_*` switch.
- **Fix:** FINAL 02 is gated behind `OF_ARC_SPEC_OVERLAY=1`, and it is now an inserted line rather than a replaced one.

## Cross-lane interaction found
- The original rotation-THM 0003 hook used a generic `SpecOverlay` that reads `spec-rotations/overlays/<abbr>.json` for every job.
- Measured in scratch: ARC 01 + THM 0001 + THM 0003 alone switched the ARC/BRD overlay on (17 brackets changed, the same hash as the ARC hook).
- rotation-THM FINAL now limits `SpecOverlay.Jobs` to THM and BLM and gates it with `OF_THM_SPEC_OVERLAY`. The issue is therefore closed, provided the THM FINAL version (not the lane original) is integrated.

## Names (verbatim, against the TC Action sheet via tools/job_audit/local_excel.py, read-only exd)
14 of 14 rows match the STATUS table in name, ClassJobLevel and UnlockLink:
- 97 強力射擊, 98 直線射擊, 100 毒咬箭, 101 猛者強擊, 106 連珠箭, 107 紛亂箭, 110 失血箭
- 112 後躍射擊 (UnlockLink 65604), 113 風蝕箭 (65612), 114 賢者的敘事謠 (66621), 116 軍神的讚美歌 (66623)
- 117 死亡箭雨 (66624), 118 戰鬥之聲 (66626), 36974 廣域群射

Other names:
- Quest names, from `data/original-client/catalogue/job-quests.json`: 65604 西爾瓦爾的弓術訓練 and 66621 詩與弓交織的旋律.
- The status name 風屬性持續傷害 occurs in `data/jobs/generated/arc/actions.json`.
- Recast values match the sheet: 101 / 107 / 114 / 116 / 118 at 1200, 110 / 117 at 150.

## Nothing invented
- Thresholds are labelled with their source:
  - breakpoints are potency arithmetic (INFERRED);
  - TTK gates come from `data/jobs/rotations/arc.json` (S2/S3);
  - the refresh window comes from kit `dotRefreshSeconds`.
- The generator reproduces both overlay files byte for byte (EOL aside) from HEAD's generated specs.

## Tests assert something
- 21 checks with Require-style assertions: idle time, DoT cadence, quest gates, sheet constants, kills not below the base, and BRD songs never cut.
- The checks were also run with the hook switch off, with it on, and with all four sibling hooks merged: 21 passed in each case.

## Notes, not blocking
- H2 (charged-arrow `>= 3` → `>= 2`) and H3 (BRD onto the spec path) remain decisions for the owner or the integrator.
- The BRD overlay is dead at runtime until H3 is decided.
