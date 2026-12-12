# kit-RDM hooks (integrator)

Install = `git apply work/e27/lanes/kit-RDM/kit-RDM.patch` (11 NEW files: RedMageKit.cs, tests/Reimagined.RdmKit.Checks (2), data/jobs/e28-kits/RDM/* (8)), then the hooks below. The patch edits no existing file.
Fast path for the hooks: `python -I -B -X utf8 work/e27/lanes/kit-RDM/apply_hooks.py <root>` (idempotent; refuses to edit when an anchor is not unique). Lane-folder helper, not part of the patch.

Data install (copy from data/jobs/e28-kits/RDM/ into data/jobs/, same relative names):
D1. `catalog-manifest.json`: append `"e28-kits/RDM/rdm-catalog.json"` to files (any path JobData.LoadManifest resolves works; the checker copies it as `rdm-catalog.json`).
D2. copy `curated/rdm.json`, `curated/rdm.kit.json`, `strategies/rdm.json`, `spec-rotations/rdm.json` to data/jobs/<same dir>/ (the loader reads them by job abbreviation).
Regenerate any time: `python -I -B -X utf8 data/jobs/e28-kits/RDM/build_rdm_kit.py <root> [<outdir>]` (reads data/jobs/generated/rdm and curated/drg.kit.json).

C# hooks (each calls a helper in RedMageKit.cs; inert unless an ability or status carries a new rdm* key / fromLevel / stacksByLevel / onExhaust / rdmChain):
H1 `src/Reimagined.Runs/GameplayKeys.cs`, last row of the dictionary, after the `["damageReduction"] = ..., ["mitigationDurationMultiplier"] = ...` row:
   `        ["rdmEnchanted"] = Kind.Parameter, ["rdmAcceleratable"] = Kind.Parameter, ["rdmGrantsDualcast"] = Kind.Parameter, ["rdmReplacedByFinisher"] = Kind.Parameter, ["rdmFinisherProc"] = Kind.Parameter, ["rdmBreaksCombo"] = Kind.Parameter,   // E28 kit-RDM hook`
H2 `src/Reimagined.Combat/Kit.cs` GaugeRestriction, first statement (before `if (GapCloserRestriction(actor, ability) is { } gap) return gap;`):
   `        if (RdmRestriction(actor, ability) is { } rdm) return rdm;   // E28 kit-RDM hook`
H3 `src/Reimagined.Combat/Kit.cs` GaugeTransactions, first statement (before the gaugeCost foreach):
   `        RdmBeforeGauge(actor, ability);   // E28 kit-RDM hook`
H4 `src/Reimagined.Combat/Kit.cs` ApplyStatuses loop, after `if (id.Length == 0) continue;`:
   `            if (!RdmStatusReachedLevel(actor, definition)) continue;   // E28 kit-RDM hook`
   SAME gate as kit-GNB H1 (`StatusReachedLevel`): install only one of the two lines (apply_hooks.py skips H4 when kit-GNB's is already there; RdmStatusReachedLevel then stays unused, harmless).
H5 `src/Reimagined.Combat/Kit.cs` FinishUtility, after `ExtendStatuses(actor, ability);`:
   `        RdmAfterUtility(actor, ability);   // E28 kit-RDM hook`
H6 `src/Reimagined.Combat/Casting.cs` BeginAbility, after `var naturallyInstant = NaturallyInstant(actor, ability);`:
   `        naturallyInstant |= RdmAcceleratedCast(actor, ability);   // E28 kit-RDM hook`
H7 `src/Reimagined.Combat/Casting.cs` ResolveCast attack path, after the 8-space-indented `RollProc(actor, ability, cast.Id);` that is followed by `if (enemy is not null && Gameplay.Element(ability) == "thunder")`:
   `        RdmAfterCast(actor, ability, cast);   // E28 kit-RDM hook`
Not hooked (known, see STATUS OPEN): `NaturallyInstant` call sites at Casting.cs:45 (client-walking test) and CombatWorld.Territory.cs:104 do not see Acceleration; Vercure/Verraise casts do not grant Dualcast (the heal/raise paths return before H7).

Collisions: the file defines only `Rdm*` members and `RdmWhite/RdmBlack/...` constants in the partial CombatWorld. kit-GNB/kit-DRG/rotation-PGL add differently named members; the only shared hook site is Kit.cs ApplyStatuses (H4 above) and the GameplayKeys.cs last row (append, keep both lines).
Checker: `dotnet run --project tests/Reimagined.RdmKit.Checks -- <root> <result.json>` (env RDM_LEVELS, RDM_SECONDS; RDM_KIT_INSTALLED=1 once the data is installed). It overlays the kit into a temp copy of data/jobs and rewrites catalog-manifest.json there.
