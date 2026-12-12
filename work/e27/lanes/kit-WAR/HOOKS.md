# HOOKS kit-WAR (lane E28)

The patch adds NEW files only and is inert: nothing reads `data/jobs/e28-kits/`, and the two new C# files compile without any hook
(`WarriorGauges.cs` adds private members to `CombatWorld` that nothing calls; `E28KitWar.cs` is a static class nothing calls).
Switch: environment variable `OF_E28_KIT_WAR=1`, default off. Six one-line hooks, each carrying the marker comment `// E28 kit-WAR hook`.
The test project counts that marker (expects 6) and refuses to run the engine checks without it.
Line numbers are from the scratch copy of HEAD d416723e (`apply_hooks.py` applies exactly these lines to a scratch tree and asserts each anchor occurs once).

## A. `src/Reimagined.Runs/JobData.cs` (3 lines)
1. In `LoadManifest`, immediately before `Apply(catalog, jobsDirectory);` (HEAD line 23):
```
        E28KitWar.Prepare(catalog, jobsDirectory);   // E28 kit-WAR hook
```
2. In `Apply`, immediately after `var kitPath = Path.Combine(jobsDirectory, "curated", abbr + ".kit.json");`:
```
            curatedPath = E28KitWar.Override(jobsDirectory, abbr, "curated", curatedPath); kitPath = E28KitWar.Override(jobsDirectory, abbr, "kit", kitPath);   // E28 kit-WAR hook
```
3. Immediately after `var specPath = Path.Combine(jobsDirectory, "spec-rotations", abbr + ".json");`:
```
            specPath = E28KitWar.Override(jobsDirectory, abbr, "spec", specPath);   // E28 kit-WAR hook
```
Composition with the other rotation lanes (same region): hook 3 must come AFTER rotation-MRD's `OF_MRD_CLASS_SPEC` line (rotation-MRD FINAL/0002),
because this lane reuses MRD's Lv1-49 lists and wins for WAR/MRD when its own switch is on. Neither GLA/ARC/THM overlays touch WAR or MRD;
hook 3 sits before the `if (File.Exists(specPath))` block, so their `ReadSpec` rewrites still wrap whatever path is chosen.

## B. `src/Reimagined.Combat/Kit.cs` (2 lines)
4. In `GaugeRestriction`, immediately after `if (GapCloserRestriction(actor, ability) is { } gap) return gap;`:
```
        if (WarKitRestriction(actor, ability) is { } waived) return waived.Length == 0 ? null : waived;   // E28 kit-WAR hook
```
5. First statement of `GaugeTransactions(ActorState actor, AbilityDefinition ability, bool combo)`:
```
        if (WarKitTransactions(actor, ability, combo)) return;   // E28 kit-WAR hook
```
`WarKitTransactions` returns false for every ability the kit rules do not name, so the generic path (cost, gain, combo gain, consumesStatus) runs unchanged for them.

## C. `src/Reimagined.Combat/Casting.cs` (1 line)
6. In `ResolveCast`, immediately after `var statusBuff = OutgoingMultiplier(actor, ability);`:
```
        statusBuff *= WarKitOutgoing(actor, ability);   // E28 kit-WAR hook
```

## Not hooked (decisions for the integrator)
- `data/jobs/catalog-manifest.json` is NOT edited: `E28KitWar.Prepare` loads `catalog.json` itself and extends WAR's `allowedSkillIds` / `requiredRoleAbilityIds`
  (job-promotions.json is unchanged). With the switch off the catalog is byte-for-byte the current one.
- No `GameplayKeys.cs` row: the new ability data uses only keys that already exist; the WAR-specific rules live in the kit file's `e28Rules` block
  (`JobKit.AdditionalData`, which the loader already keeps), so ability ids stay out of code.
- After any rerun of `tools/job_audit/build_skill_defs.py` or `spec_rotations.py`, rerun `python tools/job_audit/build_e28_kit_war.py . <stage>` and compare,
  then `python tools/job_audit/check_kit_war.py . --mutations`.

## Running the checks (what the lane ran)
`dotnet build tests/Reimagined.WarKit.Checks` then
`E28_JOBS_DIR=<jobs dir> dotnet .../Reimagined.WarKit.Checks.dll <repo root> [result.json]` (env `E28_SECONDS`, `E28_LEVELS`, `E28_NEGATIVE=1` = negative control).
Do NOT add it to `work/e14/run-suites.sh` / `tools/suite/run.py` without the integrator deciding the tier (about 10 minutes at 45 s per case).
