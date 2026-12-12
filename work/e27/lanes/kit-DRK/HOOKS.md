# HOOKS kit-DRK (apply after `git apply 01-kit-drk.patch`)

The patch only adds new files. Existing files need these one-liners (integrator).

1. `data/jobs/catalog-manifest.json`: add the file name in `files` after copying: `copy data/jobs/e28-kits/DRK/catalog.json data/jobs/drk-catalog.json` and add `"drk-catalog.json"`.
2. Copy: `data/jobs/e28-kits/DRK/curated.json` -> `data/jobs/curated/drk.json`; `kit.json` -> `data/jobs/curated/drk.kit.json`; `strategy.json` -> `data/jobs/strategies/drk.json`; `spec-rotation.json` -> `data/jobs/spec-rotations/drk.json`. (`ledger.json` is documentation + test input; leave in place.)
3. `src/Reimagined.Runs/GameplayKeys.cs`, before `["gapCloser"] = Kind.Behaviour,` insert:
   `["gaugeCostWaivedByStatus"] = Kind.Parameter, ["statusStackCost"] = Kind.Parameter, ["shieldBreakStatus"] = Kind.Behaviour,`
4. `src/Reimagined.Combat/Kit.cs` `GaugeRestriction`, first line of body: `if (DarkKnightRestriction(actor, ability, out var drkRestriction)) return drkRestriction;`
5. `src/Reimagined.Combat/Kit.cs` `GaugeTransactions`, first line of body: `if (DarkKnightTransactions(actor, ability, combo)) return;`
6. `src/Reimagined.Combat/Kit.cs` `UpdateKit`, after `SyncMaxHealth(actor);`: `DarkKnightTick(actor);`
7. `QuestCatalog.ClassJobIds` (see lane c5-hw-jobs notes) lacks DRK = 32 if the job-quest flow needs it; not needed by the lane test (it uses `GrantUnlockFlag`).
8. Test project: add `tests/Reimagined.KitDRK.Checks` to the suite list by hand (never via run.py in this lane). Run: `Reimagined.KitDRK.Checks <repo root>` (env `KITDRK_SECONDS`, `KITDRK_LEVELS`).
Regenerate data: `python -I -B -X utf8 tools/e28-kits/drk/build_drk_kit.py <repo root> data/jobs/e28-kits/DRK`.
