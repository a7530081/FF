# kit-GNB hooks (integrator)

Install = `git apply work/e27/lanes/kit-GNB/kit-GNB.patch` (10 NEW files: GunbreakerKit.cs, tests/Reimagined.GnbKit.Checks, data/jobs/e28-kits/GNB/*), then these one-liners. The patch edits no existing file.

Data install (copy from data/jobs/e28-kits/GNB/ into data/jobs/, same relative names):
D1. `catalog-manifest.json`: append `"e28-kits/GNB/gnb-catalog.json"` to files (the checker copies it as `gnb-catalog.json`; any path JobData.LoadManifest resolves works).
D2. copy `curated/gnb.json`, `curated/gnb.kit.json`, `strategies/gnb.json`, `spec-rotations/gnb.json` to data/jobs/<same dir>/ (loader reads them by job abbreviation).
Regenerate any time: `python -I -B -X utf8 data/jobs/e28-kits/GNB/build_gnb_kit.py <root> [<outdir>]`.

C# hooks (each calls a helper in GunbreakerKit.cs; inert unless a status/ability carries the new data key):
H1 `src/Reimagined.Combat/Kit.cs` ApplyStatuses loop, after `if (id.Length == 0) continue;`:
   `            if (!StatusReachedLevel(actor, definition)) continue;   // E28 kit-GNB hook`
H2 `src/Reimagined.Combat/Kit.cs` ConsumeStacks loop, after `if (s.ExpiresAt <= Tick) continue;`:
   `            if (ConsumeSkipped(s)) continue;   // E28 kit-GNB hook`
H3 `src/Reimagined.Combat/ActorStatusEffects.cs` OnStatusApplied, first line of the body:
   `        GnbStatusApplied(recipient, definition);   // E28 kit-GNB hook`
H4 `src/Reimagined.Combat/Casting.cs` UseUtility, before the line `// Generic data utilities: status, gauge or extension effects only`:
   `        else if (GapCloserUtility(actor, ability, targetId) is { } dash) { if (!dash.Accepted) return dash; }   // E28 kit-GNB hook`
   (it must be the `else if` of the preceding utility branch chain; verified on the scratch copy of src at Casting.cs:548).
No GameplayKeys.cs change: the new keys (fromLevel, survivesSameAction, healthCapFraction, internal) live inside status definitions, which are not key-checked.

Run the checker: `dotnet run --project tests/Reimagined.GnbKit.Checks -- <root> <result.json>` (env GNB_LEVELS, GNB_SECONDS; GNB_KIT_INSTALLED=1 once the data is installed). It overlays the kit into a temp copy of data/jobs, so it works before D1/D2.
