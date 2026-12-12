# REVIEW: c5-sys-loot-coffers (2026-12-12, read-only review)

Verdict: **integrate-after-fix** (small documentation fixes only; the code and patch can go in as they are)

## Checked
- `git apply --check c5-sys-loot-coffers.patch` from the repo root: OK. The patch only adds 4 new files: 3 lane-prefixed `work/original-client-run/e27_loot_coffers_*.py` files and `data/original-client/e27-sys-loot-coffers/pool-evidence.json`. Other c5-sys lanes put their files in the same places. No existing file is edited.
- Inert by default. Nothing registers the data file. The front module is only imported through hook F1 when `OF_E27_LOOT_COFFERS=1`. H2 and H3 check the same switch, and H1 is a method that only H2 calls. No other code in `src`, `work/original-client-run` or any other lane uses this switch.
- Anchors: each of the 4 HOOKS.md anchors occurs exactly once in the current working tree (`grep -cF`). In H2, the C# pattern `reason is "bag-full" or "stack-full"` is grouped as intended. H1 `given.Remove(item)` is safe, because `OpenCoffer` only adds an item that was not already in `given` (`ClientDuties.cs:118-120`).
- Network/process: the patch has no socket, subprocess or HTTP code.
- Names: I compared all 48 pool entries (more than the 12 required) with the TC Item sheet through `tools/store/exdio.py`: col 9 name, col 20 stack and col 21 unique. 48/48 match verbatim, for example 31423 掠奪戰戈, 36374 管弦樂琴樂譜：昏暗的深處 (stack 999, not unique), 38467 掠奪劍術士武具（15級） and 2235 夜伏者皮盾. The duty name 天然要害沙斯塔夏溶洞 matches cfc-4.json.
- One rule set: the lane keeps the main-tree E24 coffer rules and does not adopt Codex `loot.py`. Only the defect from repro case A is fixed. Nothing is copied from work/codex unverified, and pool rates and counts stay OPEN.
- No multi-human features: AI companions have no bag, and there is one human character.
- Tests: `e27_loot_coffers_test.py` has 17 check/assert sites. They cover the F1 decision table and replay the host's inv-loot messages through `inventory_flow.loot_packets_from`. The checker reports problems and compares its output with the stored evidence JSON.
- STATUS.md is honest. It separates MEASURED, INFERRED and OPEN, says the Duty checks and live play were not run, and records the owner decisions with their conservative defaults.

## Fixes before integration
1. STATUS.md line 102 contains the absolute scratch path with the Windows user name (`C:/Users/<user>/AppData/...`). Replace it with `<scratchpad>/loot-repro` (lines 103-105 already use `.../scratchpad`).
2. `repro-coffer-consume/Program.cs` and `repro.csproj` hard-code `D:/Download/remake`. They are evidence only and not in the patch. Either keep the folder out of Git or take the root from an argument or environment variable.

## Integrator follow-up (not blocking)
- Apply H1-H3 and F1 together. Then rebuild `src/Reimagined.OriginalFront` and `tests/Reimagined.Duty.Checks` and run the Duty checks, which the lane did not run.
- The live check for a second op 383 click on a chest whose lid is already open is still OPEN. It is in the STATUS "Shortest live measurement" list.
