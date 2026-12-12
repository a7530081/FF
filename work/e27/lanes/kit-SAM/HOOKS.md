# kit-SAM HOOKS (for the integrator; the lane edits no existing file)

Order: (1) `git apply work/e27/lanes/kit-SAM/kit-SAM.patch` (NEW files only), (2) hooks H1-H8 below, (3) registration.
`tools/e28_kits/apply_sam_hooks.py <repo copy root>` performs H1-H8 + registration on a COPY with the exact anchors listed here (it aborts if an anchor is missing or ambiguous).
All `Samurai*` methods live in `src/Reimagined.Combat/SamuraiGauges.cs` and return immediately unless `actor.JobId == "SAM"` (so they never touch another job's abilities).
Each hook is ONE inserted/changed line next to a line other lanes also touch; none changes the same text.

H1 `src/Reimagined.Runs/GameplayKeys.cs`: after the line containing `["damageReduction"] = Kind.Behaviour, ["mitigationDurationMultiplier"] = Kind.Behaviour,` add 3 lines:
```
        ["samGaugeByLevel"] = Kind.Parameter, ["samComboGaugeByLevel"] = Kind.Parameter, ["iaijutsuSen"] = Kind.Parameter, ["forbidsStatus"] = Kind.Parameter,   // E28 kit-SAM H1 (SamuraiGauges.cs)
        ["levelStatuses"] = Kind.Parameter, ["meikyoApplyStatus"] = Kind.Parameter, ["senToKenki"] = Kind.Behaviour, ["startsGcd"] = Kind.Parameter,
        ["samStatusPotency"] = Kind.Parameter, ["comboPositionalPotency"] = Kind.Parameter, ["castSecondsByLevel"] = Kind.Parameter, ["morph"] = Kind.Metadata, ["guaranteedCrit"] = Kind.Metadata,
```
(`comboPositionalPotency` is the same key kit-DRG H9 adds: keep ONE row. The dictionary uses indexer initialisers, so a duplicate silently overwrites instead of throwing; the meaning must still be one: flat potency when combo AND positional are both met.)

H2 `Kit.cs` `GaugeRestriction`: after `if (Gameplay.Flag(ability, "requiresCombat") && !enemies.Values.Any(e => e.Attackable && e.Enmity.Count > 0)) return "requires-combat";` add
`        if (SamuraiRestriction(actor, ability) is { } samurai) return samurai;   // E28 kit-SAM H2`

H3 `Kit.cs` `GaugeTransactions`: after `if (consumed.Length > 0 && ActiveStatus(actor, consumed) is { } status) actor.Statuses.Remove(status.Id);` add
`        SamuraiTransactions(actor, ability, combo);   // E28 kit-SAM H3`

H4 `Casting.cs`: before `potency += Gameplay.Number(ability, "potencyPerRank")` add (own line)
`        potency = SamuraiPotency(actor, ability, enemy, comboMet, potency);   // E28 kit-SAM H4`

H5 `Kit.cs` `ComboReady`: replace the tail `... && ComboPredecessors(ability).Contains(last);` by
`actor.LastWeaponskill is { } last && Tick < actor.ComboUntil && ComboPredecessors(ability).Contains(last) || SamuraiMeikyo(actor, ability);   // E28 kit-SAM H5`

H6 `Kit.cs` `OutgoingMultiplier`: after the loop that ends with `result *= Prop(s.Definition, "damageDealtMultiplier", 1);` + `        }` and before `return result;` add
`        result *= SamuraiOutgoing(actor);   // E28 kit-SAM H6`

H7a `Kit.cs` `GcdTicks`: replace `return (long)Math.Round(SpeedScaled(actor, seconds) * TicksPerSecond);` by
`return (long)Math.Round(SamuraiSpeed(actor, SpeedScaled(actor, seconds)) * TicksPerSecond);   // E28 kit-SAM H7a`

H7b `Casting.cs` `CastDuration`: replace `        seconds=SpeedScaled(actor,seconds);` by
`        seconds=SamuraiSpeed(actor,SpeedScaled(actor,SamuraiCastBase(actor,ability,seconds)));   // E28 kit-SAM H7b`

H8 `Kit.cs` `UpdateKit`: between `        GenerateGauges(actor);` and `        PlanWeave(actor);` add
`        SamuraiUpkeep(actor);   // E28 kit-SAM H8`

## Registration (data, no code)
1. The patch already places `data/jobs/e28-kits/SAM/*`. Copy `catalog.sam.json` to `data/jobs/e28-sam-catalog.json` and append `"e28-sam-catalog.json"` to `files` in `data/jobs/catalog-manifest.json`.
2. Copy `e28-kits/SAM/curated/sam.json` and `curated/sam.kit.json` to `data/jobs/curated/`, `strategies/sam.json` to `data/jobs/strategies/`, `spec-rotations/sam.json` to `data/jobs/spec-rotations/` (the loader reads those fixed paths).
3. SAM stays inert until a run is created with JobId "SAM" (unlock `jobquest.68095`; the job-grant quest is a c5-sb-jobs item). The checker overlays the files into a temp copy of data/jobs when the manifest does not list SAM, so it runs before steps 1-2.

## Run
`dotnet run --project tests/Reimagined.SamKit.Checks -- <repo root> [result.json]`. It needs H1-H8 (H1 missing: loud `FAIL hook H1 missing`, exit 2; any other missing hook fails the behaviour checks).
Refresh the data: `python -I -B -X utf8 tools/e28_kits/build_sam_kit.py <repo root> <repo root>/data/jobs/e28-kits/SAM [result.json]` (optional result.json rewrites the per-bracket `oracle` openers).
