# REVIEW kit-NIN (read-only review, 2026-12-13)

Verdict: **integrate-after-fix** (small fixes only).

## Checked
- `git apply --check kit-NIN.patch` passes. The patch has 15 new files and no modifications.
- Inert until hooked: C1-C3 are separate one-line hooks and D1-D7 are copies. Nothing under `e28-kits/` is read by the engine. `NinjaGauges.cs` is only called by the hooks.
- Spot-check of 12 actions: 旋風刃 (2255), 絕風 (2242), 飛刀 (2247), 風魔手裏劍 (2265), 縮地 (2262), 活殺自在 (2264), 強甲破點突 (3563), 夢幻三段 (3566), 天地人 (7403), 命水 (16489), 分身術 (16493), 百雷銃 (36958) and 月影雷獸牙 (25778). Name, unlock level, recast and GCD flag match `data/jobs/generated/{rog,nin}/actions.json`. All 48 actions pass this comparison with 0 diffs. Potencies and brackets are consistent with the sheet-derived generated data. I did not re-read the raw EXD, so this is generated-vs-kit, not a fresh decode.
- Web-informed parts (rotation order from thebalanceffxiv) and the INFERRED / OPEN items are labelled in STATUS.md. I found nothing invented without a label.
- Tests: Program.cs has 8 Check groups, including a table-vs-sheet comparison, quest gates in both directions and per-tick legality over 32 brackets. They assert real conditions. It exits 2 when the hooks are missing.
- STATUS is honest: the results are labelled engineering-only, the starters golden failure is disclosed (E1) and so is the Combat.Checks environmental failure.

## Fix before integrating
1. `build_kit.py` hard-codes the absolute default `D:\Download\FINAL FANTASY XIV TC\...` for `--sheets` (patch line 50). Make `--sheets` required or use a repo-relative or env default.
2. D1-D7 overwrite existing curated files, and c5-shb-jobs touches nin.kit.json, nin.json and spec-rotations/nin.json. Integrate in a fixed order and merge by hand.
3. Must-do after integration: E1 starters golden regeneration, and E2 stop `spec_rotations.py` from overwriting rog/nin.

## Not verified
I ran no suites. The reported results (NinKit 38/0, JobSim) are the lane's own claims.
