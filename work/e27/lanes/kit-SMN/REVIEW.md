# REVIEW kit-SMN (read-only review; nothing run)

Verdict: integrate-after-fix (small, non-blocking fixes; install after rotation-ACN 0001/0003/0002).

## Checked
- `git apply --check kit-SMN.patch`: OK. sha256 b9b1a177... matches READY.md.
- 12 files, all `new file mode`; no existing file edited.
- Inert until hooked: H1-H4 are one-line no-ops without `summonerRules`; D1-D3 are the live switch. SummonerKit.cs holds no ability ids (rules from data).
- Names/levels spot-check (12) against data/jobs/generated/smn/actions.json: 星極脈衝 25820, 烈日龍神召喚 36992, 深紅旋風 25835 (Lv86), 超毀滅 7426 (Lv62), 紅寶石災變 25832 (Lv82), 靈泉之炎 16514 (Lv80), plus statuses 3228/3229/2724/2701 named verbatim. Bindings are generated from the sheet export, not hand-typed; checker (382/0) compares them to installed TC Action rows.
- Web-informed parts are labelled (demi cycle order J_SMN100, Lv50-100 rotation priority, sources already in rotations/smn.json). Inferences and gaps G1-G10 are listed honestly; nothing found invented.
- Tests (SmnKit.Checks) assert S1-S9 plus 5 mutation checks that were reported failing as expected; STATUS is clear it is scratch-only, not client evidence.

## Fixes wanted
1. check_smn_kit_sheet.py hardcodes `EXD = Path("D:/Download/FINAL FANTASY XIV TC/...")`. It is the read-only install and the same convention as tools/job_audit/check_kit_action_sheet.py, so it is acceptable, but add an env/arg override.
2. STATUS table calls Lv62 Ruin IV "毀滅之暗" while the sheet/curated name is 超毀滅 (7426). Correct the text.
3. Open items to record in docs, not blockers: 烈日龍神附體 has no Status row (labelled new/internal); the locked-mode Lv100 cycle gets stuck (smn.cycle_after_solar never cleared); trait 471 quest gate is not applied; G6 SpecOffGlobal gap also fails ACN R4 without this lane.
4. Apply order: D2 after kit-SCH (shared arcanist-starter.json); the 0002/0003 whitespace caveat needs `git apply --check` first.
