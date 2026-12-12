# READY: rotation-GLA (2026-12-12, HEAD cd242cec)

## Verdict
**ready.** The lane is inert until hook 0002 is added and default-off after it (`OF_GLA_SPEC_OVERLAY=1` turns it on).

## Codex version
**None.** There is no `work/codex/takeover2/rotation-GLA/`. `takeover2/{wave2,wave3,waves45}/STATUS.md` have no rotation row, and the WAVE2-5 summaries have no rotation-GLA row.

## Files the patch adds
`FINAL/0001-gla-pld-spec-overlay.patch` has the same bytes as the lane's 0001 (sha256 1eb87973…4140). It adds new files only:
- src/Reimagined.Runs/GlaSpecOverlay.cs
- data/jobs/spec-overlays/gla.json
- data/jobs/spec-overlays/pld.json
- tests/Reimagined.RotationGLA.Checks/Program.cs
- tests/Reimagined.RotationGLA.Checks/Reimagined.RotationGLA.Checks.csproj

`FINAL/0002-optional-loader-hook.patch` is the one-line hook in src/Reimagined.Runs/JobData.cs. It was regenerated with 1 line of context, so it commutes with rotation-MRD's hook. The content is unchanged.

## Hooks the integrator must add
- The JobData.cs line in FINAL/0002. See FINAL/HOOKS.md for how it composes with rotation-MRD, rotation-ARC and rotation-THM.
- No register.json: the lane defines no quest, duty or item ids.

## Switch
`OF_GLA_SPEC_OVERLAY`, default off, on only when it equals `1`.

## What it would make playable
**No quests, duties or items: 0.** It changes how the automatic rotation behaves for 劍術士 Lv1-50 and 騎士 Lv30-51. Each change still needs a live measurement:
1. **日全蝕 at 2 targets, Lv6-25.** Needs a live pull of 2 field mobs by a Lv6-25 GLA, with both hits shown in the original client.
2. **戰逃反應 held until melee reach, and 投盾 only with 65798 箭雨中的勝機 and only out of reach.** Needs a live approach from range.
3. **PLD 日全蝕→日珥斬 at 2 targets, only after 66593 (失望、憤怒、責任).** Needs the client combo display and log names checked live, after the quest flag is reachable.

These stay OPEN, unchanged and not guessed:
- 盾牌猛擊 is a GCD in the sheet.
- 保護 has no rule.
- The 厄運流轉 DoT is missing.
- 親疏自行 and 退避 have no automatic use.
- Sheltron overcap is not exercised.

## Checks run
All of these ran in scratch from `git archive HEAD`. Nothing ran in the game, on a server or through run-suites.
- `git apply --check` from the repo root passed for each of FINAL/0001 and FINAL/0002, for both together, and together with rotation-MRD FINAL.
- A real apply in scratch, then `Reimagined.RotationGLA.Checks` built with 0 warnings and 0 errors (TreatWarningsAsErrors):
  - `OF_GLA_SPEC_OVERLAY=0`: 13/13, hook active: no.
  - `OF_GLA_SPEC_OVERLAY=1`: 13/13, hook active: yes.
- **Combined tree:** FINAL patches of GLA, MRD, LNC and PGL 02, plus the GLA and MRD hooks.
  - All four checkers pass with both switches at 0 and at 1.
  - JobSim validate: ok (19 jobs, 167 level tables).
  - JobSim starters: 27/0.
  - spec_rotations.py regenerates every spec file byte-identically.
- Names: 15/15 verbatim against the TC Action, Trait and Quest sheets (REVIEW.md).

## Conflicts with other lanes
- **JobData.cs hook line.** It is shared with rotation-ARC 02 (same line) and rotation-THM 0003 (adjacent insert). Compose by hand as shown in HOOKS.md. It commutes with rotation-MRD FINAL/0002.
- **`data/jobs/spec-overlays/`.** It is shared with rotation-CNJ, which uses different files and a different job list. No collision.
- **Ids.** No other lane patch defines `GlaSpecOverlay`, `OF_GLA_SPEC_OVERLAY`, `Reimagined.RotationGLA.Checks` or these overlay files. No register.json in any rotation lane defines GLA/PLD ids.
