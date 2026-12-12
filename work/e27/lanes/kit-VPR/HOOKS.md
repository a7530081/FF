# kit-VPR HOOKS (integrator; the patch edits no existing file)

Patch: `git apply work/e27/lanes/kit-VPR/kit-VPR.patch` (14 new files, `git apply --check` passes). Nothing is loaded until the steps below.

## Install, tier A (existing engine keys only; loads and plays on the unmodified engine)
1. `data/jobs/catalog-manifest.json`: add `"e28-kits/VPR/vpr-starter.tierA.json",` before `"arcanist-starter.json"` (manifest paths are relative to data/jobs).
2. Copy `data/jobs/e28-kits/VPR/curated.vpr.json` -> `data/jobs/curated/vpr.json`; `curated.vpr.kit.json` -> `data/jobs/curated/vpr.kit.json`;
   `strategies.vpr.json` -> `data/jobs/strategies/vpr.json`; `spec-rotations.vpr.json` -> `data/jobs/spec-rotations/vpr.json`.
## Install, tier B (full kit: combo gating, venom/Ouroboros boosts, free Reawaken, 疾速 haste)
3. Use `vpr-starter.tierB.json` in step 1 and run `python -I -B -X utf8 tools/e28-kits/vpr/apply_hooks.py .` (idempotent; or make the five insertions by hand):
   - `src/Reimagined.Runs/GameplayKeys.cs`, after the `["extendsStatus"] ... ["requiresCombat"]` row: `["vprRequiresCombo"] = Kind.Parameter, ["vprBoostStatus"] = Kind.Parameter, ["vprBoostBonus"] = Kind.Parameter, ["vprAlsoConsumes"] = Kind.Parameter, ["vprCostWaiver"] = Kind.Parameter,`
   - `src/Reimagined.Combat/Casting.cs`, before the `potency += Gameplay.Number(ability, "potencyPerRank")` line: `potency = VprPotency(actor, ability, potency);`
   - `src/Reimagined.Combat/Kit.cs`, before `if (GapCloserRestriction(actor, ability) is { } gap) return gap;` in GaugeRestriction: `if (VprRestriction(actor, ability) is { } vprRefusal) return vprRefusal;`
   - `src/Reimagined.Combat/Kit.cs`, before the `foreach (var (id, amount) in GaugeMap(ability, "gaugeCost"))` line in GaugeTransactions: `VprSpend(actor, ability);`
   - `src/Reimagined.Combat/Kit.cs`, after the `TraitEffects(actor, ability, "gcdSeconds")` line in GcdTicks: `seconds *= VprGcdMultiplier(actor);`
   The anchors were re-applied on a copy of the tree at HEAD 182ae008 (and 4f1717d6); apply_hooks.py asserts each anchor occurs once and fails loudly otherwise. If ViperRules.cs does not compile because a helper name differs (ActiveStatus/ActiveStatuses/PropText/Prop/ComboReady/Gauge/SetGauge), rename inside ViperRules.cs only.
## Needed for a Lv80 start (not in this lane)
4. A starting level 80 for the job (RunService.UnlockJob grants Lv1; ClassJob 41 StartingLevel = 80) and the quest-70384 flag; quest-list cap MAX_LEVEL=50 (blk-level-cap lane); `ClassJobIds` in ClientQuests.cs and category job lists lack VPR (c5-dt-jobs STATUS).
## Check
5. `dotnet run --project tests/Reimagined.VprKit.Checks -- . result.json` with env `VPR_TIER=A|B` (VPR_LEVELS=comma list, VPR_SECONDS=70). Do not use run-suites.sh/run.py from here.
