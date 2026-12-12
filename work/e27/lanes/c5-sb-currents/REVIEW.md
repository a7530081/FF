# REVIEW: c5-sb-currents (2026-12-12, written during the FINAL pass; it was missing, WAVE5-SUMMARY section 0 item 1)

Verdict: **integrate** (data only, inert).

## Checks
- **Applies cleanly.** `git apply --check c5-sb-currents-0001.patch` from the repo root passes at HEAD 39ef0c3f.
  - The patch adds 5 files, all under `data/original-client/e27-sb-currents/`, and modifies nothing.
  - Applied with `git -c core.autocrlf=false apply` into a scratch `git archive HEAD` export, the result is byte-identical to `stage/` (`diff -r` empty).
- **Rebuild.** `build_sb_currents.py --out <scratch>` re-run against the current tree gives `sb-currents.json` byte-identical to the patch copy (cmp), so the data has not drifted.
- **Inert / default-off.**
  - Nothing in src/, work/original-client-run or config reads `e27-sb-currents`.
  - The patch has no switch, and every hook in HOOKS.md is optional and default-off.
  - `register.json` `status` says inert.
- **Checker.** `check_sb_currents.py --selftest` was run twice:
  - With `REPO_ROOT` = the scratch export: OK. The sheet part is skipped because it locates the TC sheets at `ROOT.parent`.
  - With `REPO_ROOT` = the live repo (read-only) and `--dir` = the scratch-applied folder: header hashes, column proofs, the 369-territory flag cross-check and the re-derivation all pass; 7/7 mutations DETECTED; config/travel/flight.json 54/54; flight-e17.json 6/6; Codex native.json 6/6.
- **Names verbatim: 10+ independent spot-checks** with `tools/job_audit/local_excel` against the installed TC sheets, outside the lane checker. All matched.
  - AetherCurrentCompFlgSet 7: Column0 = 612; currents 2818128-2818133, 2818135, 2818139, 2818140. These are 9 slots and match the table.
  - AetherCurrent 2818128 → Quest 68069; 2818144 → 68191; 2818159 → 68413; 2818174 → 68209; 2818189 → 68260; 2818204 → 68296. Field rows 2818133 and 2818208 → 0, so they are field currents.
  - Quest names: 68069 溫暖的款待, 68191 奪回採石場, 68209 暗中聯絡, 68260 臭有所用, 68296 緘默之民, 68413 預想之外的敵人. All equal the lane's `questName`.
  - EObjName 2007965, 2007987, 2008015 = 風脈泉.
  - EObj 2007965 Data = 2818133; EObj 2008015 Data = 2818208.
  - PlaceName 2406 = 基拉巴尼亞邊區.
  - Level 6846360 = (-487.266, 76.726, -249.561), object 2007965, territory 612, type 45. This equals the lane's field position. Level 6846728 = object 2008015, territory 622, type 45.
- **Nothing invented.**
  - No milestone quest was picked for sets 7-12.
  - The per-current rule is labelled INFERRED and is not wired.
  - No 66060/70058 milestone appears in this lane (grep 0), so the WAVE5 66060 → 70058 issue does not touch it.
- **Tests assert something.** The selftest mutates bit, quest id, name, position, EObjName, dropped current and Level row, and each is detected. `opens()` rejects the case where all but one current is done.
- **Private data.** None found: no user paths, no network or process code. The builder reads only through tools/store/exdio.py.

## Findings
1. **Stale statement in STATUS.** "24 side quests: **no lane defines them**" is no longer true. All 24 are in c5-sb-optional `register.json` `notRegistered` with exact blockers. 68296 緘默之民 is an inert draft definition there. The 6 MSQ currents are in x-sb-2 and x-sb-3 as STATUS says. Recorded in FINAL/READY.md; the data needs no change.
2. **Shared hook with c5-hw-currents (H2).** Both lanes need the same per-zone rule in `FlightUnlock` (sets 1-6 for HW, 7-12 for SB) and rows in the same shared `travel/territories.json`. The integrator must write one rule for both, not two.
3. **Nit.** The checker finds the TC sheets only at `REPO_ROOT.parent`. An env override such as `FFXIV_TC_EXD` would let a scratch-tree run do the sheet part too. Non-blocking.
