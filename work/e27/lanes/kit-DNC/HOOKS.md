# kit-DNC hooks (integrator)

Install = `git apply work/e27/lanes/kit-DNC/kit-DNC.patch` (11 NEW files: `src/Reimagined.Combat/DancerKit.cs`, `tests/Reimagined.DncKit.Checks/*`,
`tools/e28/dnc_apply_hooks.py`, `data/jobs/e28-kits/DNC/*`). The patch edits no existing file. Then D1 and either H1-H8 by hand or
`python -I -B -X utf8 tools/e28/dnc_apply_hooks.py .` (idempotent; exits 1 if an anchor moved). All C# hooks are one line and carry `// E28 kit-DNC hook`.
Without the hooks the kit data is rejected (key `dancer` unknown to GameplayKeys), so install D1 and H1-H8 together.

D1  `data/jobs/catalog-manifest.json`: add `"e28-kits/DNC/dnc-catalog.json"` to `files` (JobData.LoadManifest reads it relative to data/jobs).
D2  copy `data/jobs/e28-kits/DNC/curated/dnc.json`, `curated/dnc.kit.json` -> `data/jobs/curated/`; `strategies/dnc.json` -> `data/jobs/strategies/`;
    `spec-rotations/dnc.json` -> `data/jobs/spec-rotations/` (same file names; the loader reads them by job id).
    Regenerate any time with `python -I -B -X utf8 data/jobs/e28-kits/DNC/build_dnc_kit.py <root>` (reads data/jobs/generated/dnc/* and curated/arc.kit.json only).

C# (file : anchor -> added/changed line)
H1  `src/Reimagined.Runs/GameplayKeys.cs` before the `// Damage and healing.` line:
    `        ["dancer"] = Kind.Behaviour,   // E28 kit-DNC hook: one object key, see DancerKit.cs`
H2  `src/Reimagined.Combat/SpecRotation.cs` `SpecOffGlobal`: prefix the existing non-attack test with `!DancerGcdAction(a) &&`:
    `        IsOffGlobal(a) || !DancerGcdAction(a) && !Gameplay.IsAttack(a) && !Gameplay.IsTransition(a)` (rest of the expression unchanged)
H3  `src/Reimagined.Combat/Casting.cs` `BeginAbility`, line immediately before `if (!Gameplay.IsAttack(ability) && !Gameplay.IsTransition(ability) && !Gameplay.IsHeal(ability) ...`:
    `        if (DancerGcdAction(ability) && (actor.Cast is not null || actor.NextCastAt > Tick)) return new(false, "actor-busy");   // E28 kit-DNC hook`
H4  `src/Reimagined.Combat/Casting.cs` `UseUtility`, line immediately before `// Generic data utilities: status, gauge or extension effects only`:
    `        else if (DancerUtility(actor, ability) is { } dancerUtility) { if (!dancerUtility.Accepted) return dancerUtility; }   // E28 kit-DNC hook`
H5  `src/Reimagined.Combat/Kit.cs` `ApplyStatuses`, line after the `enemyScope` check:
    `            if (!DancerStatusGate(actor, definition)) continue;   // E28 kit-DNC hook`
H6  `src/Reimagined.Combat/Kit.cs` `GaugeRestriction`, line after the `GapCloserRestriction` line:
    `        if (DancerRestriction(actor, ability) is { } dance) return dance;   // E28 kit-DNC hook`
H7  `src/Reimagined.Combat/Kit.cs` `GaugeTransactions`, first line of the body:
    `        DancerUse(actor, ability);   // E28 kit-DNC hook`
H8  `src/Reimagined.Combat/Kit.cs` `FinishUtility`, line before `Emit("utility-used", ...)`:
    `        DancerStartGcd(actor, ability);   // E28 kit-DNC hook`

Checker (engineering only): `DOTNET_ROOT=work/engine_route/dotnet DOTNET_CLI_HOME=work/engine_route/dotnet-home NUGET_PACKAGES=work/engine_route/nuget MSBuildEnableWorkloadResolver=false`
`work/engine_route/dotnet/dotnet build tests/Reimagined.DncKit.Checks -c Release --artifacts-path <private>` then
`work/engine_route/dotnet/dotnet <private>/bin/Reimagined.DncKit.Checks/release/Reimagined.DncKit.Checks.dll <root> <result.json>`
env `DNC_LEVELS` (default 1,4,10,18,26,30,40,50,54,60,70,72,76,80,86,88,90,96,100), `DNC_SECONDS` (default 60; 240 for the Lv100 player single-target case), `DNC_KIT_INSTALLED=1` once D1/D2 are done.
The checker overlays the kit itself into a temp copy of data/jobs, so it runs before D1/D2 but needs H1-H8 (it copies every installed e28-kits catalog except DNC).

Interaction with other lanes: H5 sits on the same anchor as kit-GNB's `StatusReachedLevel` hook and kit-MCH-style status hooks; both lines may stand one after the other (different method names, both `continue`).
H8 is next to kit-GNB/others' `FinishUtility` hooks (any order). `DancerStatusGate` additionally rolls `chance`; if another lane adds a `chance` meaning, keep one.
