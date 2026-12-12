# kit-VPR review (read-only; no suites run)

Verdict: integrate-after-fix (small).

Checked
- `git apply --check kit-VPR.patch` passes against the current dirty tree. 14 files, all `/dev/null` -> new; no existing file is edited. No `C:\`, `D:\` or `C:/`/`D:/` absolute paths in the patch.
- Inert: nothing under data/jobs/e28-kits is read by the loader; ViperRules.cs is only reachable through the five hook lines (apply_hooks.py, separate step); the manifest line and the 4 copies are manual (HOOKS.md). Tier A needs no code hook.
- Sheet match: all 54 rows in kit-table.json agree with data/jobs/generated/vpr/actions.json (name, UnlockLevel, recast, cast, cooldown group, charges, GCD flag): 0 mismatches. All 44 abilities resolve to a sheet action id with the same name and unlock level (44/44). 40 potency-bearing abilities were compared with parsed levelBrackets (see issue 1).
- Web-informed parts are labelled: rotation order (S2/S3/S5), 30 s bookkeeping windows, Gauge max 100, 0.85 haste (TC tooltip), GCD 2.5 s for Vicewinder/Vicepit; STATUS has MEASURED / INFERRED / OPEN / "Engine lacks" sections. Openers are labelled as planner output, not footage. Nothing is presented as client-verified.
- Tests assert: the checker has 10+ rules (owned actions, unlock <= level, resource bounds, GCD spacing, recast groups, charges, combo legality, gauge cost, spec-bracket coverage, AoE list, boost ratio) and fails on violation. I did not re-run it; the 81/81 figure is the lane's own claim (engineering only, as STATUS says).

Issues to fix before integrating
1. Level-dependent potency is not modelled. Ability `gameplay.potency` holds the lowest bracket value only. The sheet raises Steel/Reaving Fangs 180 -> 200 and Hunter's/Swiftskin's Sting 280 -> 300 at Lv74, and the four 320 combo finishers to 340 at Lv84. Above those levels the kit under-damages, and the checker never compares potency with the sheet, so 81/81 does not cover it. Fix: add per-level potency (the existing potency-trait key, or a levelBindings override) and add a checker assertion against the sheet brackets.
2. The spot-check mentions "measured" openers, but they come from the lane's own planner at the lane's HEAD (182ae008); re-run the checker once after integration on current HEAD (the working tree is dirty with unrelated Runs changes).

Notes (not blocking)
- Overlap with c5-dt-jobs VPR tables and the catalog-manifest line is declared in READY.md; integrate one of them.
- VPR is not reachable yet (starting Lv80, ClassJobIds, quest MAX_LEVEL); the kit stays unused until that lane lands.
