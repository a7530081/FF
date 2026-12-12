# blk-level-cap: READY (data and plan), stats for intermediate levels OPEN

**Verdict: READY to merge as inert data.** `blk-level-cap.patch` contains 12 new files, all under `data/original-client/e27-level-cap/`. `git apply --check` passes, and the checker passes with all 12 mutations caught. Merging changes no behaviour. Raising the cap is **not** ready: the code hooks in HOOKS.md A1-A8 are still to do, and stats for 45 levels have no source.

What it unblocks:
- **c5-sb/shb/ew/dt-jobs `quest-exp-table` blocker.** `quest-exp-1-100.json` is a drop-in candidate: rows 1-60 are identical to the current file, and rows 61-100 come from the ParamGrow sheet.
- **c5-*-jobs `level-above-list-cap` blocker.** HOOKS.md A8 gives the order: raise `MAX_LEVEL` per stage, and only after that stage's EXP, stat and action data are in.
- **Stat rows for 51-100.** SUB/DIV are MEASURED. MAIN, HP, K and the attack slope have T3 anchors at 60/70/80/90/100. The Lv50-only fATK slope is identified at `PlayerStatPipeline.cs:196`.
- **Per-stage counts and owners.** `stages.json` gives actions, traits, gauges and synced duties per stage. `abilities-index.json` gives the owning lane per job and band.
- **Lane ownership decisions.** RPR/SGE start kits (21 rows) are in no lane, and 11 VPR/PCT rows appear in two lanes (HOOKS.md C).

Still blocking a playable stage beyond 50:
1. **Stat rows between the anchors.** MAIN, LevelHP and K for the 45 intermediate levels: OPEN.
2. **Gear lane.** Weapon damage, reference k and recommended gear above 50.
3. **Monster-HP lane.** `monster-hp-v3.json` for 51-100.
4. **Kits for 11 jobs.** These combat jobs have no curated kit, and every new ability needs rule work.
