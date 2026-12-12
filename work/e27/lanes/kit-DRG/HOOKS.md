# kit-DRG hooks (nine one-line edits of existing files; the patch itself only creates files)

`apply_hooks.py <repo root>` applies them (each anchored on one unique existing line, refuses otherwise); `apply_hooks.py <root> --check`
reports present/missing. Every inserted line ends with the marker `// E28 kit-DRG hook`. Anchors verified against HEAD 312b42e2.

| # | file | where (anchor = existing line) | exact line |
|---|---|---|---|
| H1 | src/Reimagined.Runs/JobData.cs | insert after `manifest.Files.Skip(1).Select(file => Path.Combine(jobsDirectory, file)).ToArray());` (LoadManifest) | `        E28Kits.ExtendCatalog(catalog, jobsDirectory);   // E28 kit-DRG hook (E28Kits.cs): e28-kits/<JOB>/catalog.json` |
| H2 | src/Reimagined.Runs/JobData.cs | replace `var curatedPath = Path.Combine(jobsDirectory, "curated", abbr + ".json");` | `            var curatedPath = E28Kits.Resolve(jobsDirectory, job.Id, "curated", Path.Combine(jobsDirectory, "curated", abbr + ".json"));   // E28 kit-DRG hook` |
| H3 | src/Reimagined.Runs/JobData.cs | replace `var kitPath = Path.Combine(jobsDirectory, "curated", abbr + ".kit.json");` | `            var kitPath = E28Kits.Resolve(jobsDirectory, job.Id, "kit", Path.Combine(jobsDirectory, "curated", abbr + ".kit.json"));   // E28 kit-DRG hook` |
| H4 | src/Reimagined.Runs/JobData.cs | replace `var specPath = Path.Combine(jobsDirectory, "spec-rotations", abbr + ".json");` | `            var specPath = E28Kits.Resolve(jobsDirectory, job.Id, "spec", Path.Combine(jobsDirectory, "spec-rotations", abbr + ".json"));   // E28 kit-DRG hook` |
| H5 | src/Reimagined.Combat/Kit.cs | insert after `if (enemyScope is { } scope && scope != (PropText(definition, "target", "self") == "target")) continue;` (ApplyStatuses) | `            if (!StatusAllowed(actor, definition)) continue;   // E28 kit-DRG hook (DragoonKitRules.cs): status fromLevel/toLevel/quest gates` |
| H6 | src/Reimagined.Combat/Kit.cs | insert after `GenerateGauges(actor);` (UpdateKit) | `        EndLinkedStatuses(actor);   // E28 kit-DRG hook (DragoonKitRules.cs): endsWith` |
| H7 | src/Reimagined.Combat/Kit.cs | insert after `if (GapCloserRestriction(actor, ability) is { } gap) return gap;` (GaugeRestriction) | `        if (ComboRestriction(actor, ability) is { } comboGate) return comboGate;   // E28 kit-DRG hook (DragoonKitRules.cs): requiresCombo` |
| H8 | src/Reimagined.Combat/Casting.cs | insert before `potency += Gameplay.Number(ability, "potencyPerRank") * (actor.Abilities.GetValueOrDefault(ability.Id, 1) - 1);` | `        potency = ComboPositionalPotency(actor, ability, enemy, comboMet, potency);   // E28 kit-DRG hook (DragoonKitRules.cs): comboPositionalPotency` |
| H9 | src/Reimagined.Runs/GameplayKeys.cs | insert after `["healArea"] = Kind.Parameter, ["positional"] = Kind.Parameter, ["positionalPotency"] = Kind.Parameter,` | `        ["comboPositionalPotency"] = Kind.Parameter, ["requiresCombo"] = Kind.Parameter,   // E28 kit-DRG hook (DragoonKitRules.cs)` |

Notes for the integrator
- H1-H4 are generic (any job folder under data/jobs/e28-kits/<JOB>/ with catalog.json / <abbr>.json / <abbr>.kit.json / <abbr>.spec.json).
  Other e28 kit lanes can reuse E28Kits.cs; only one copy of E28Kits.cs and of H1-H4 may land (same file name, same lines).
- H5-H9 are no-ops for every ability/status without the new keys (verified: tools/suite route_rotation 45/45 with all hooks applied).
- Switch: `RULES_E28_KITS=0` (environment of the rules host) makes H1-H4 load the shared files exactly as before. H5-H9 have no switch
  (no data outside e28-kits uses their keys).
- If rotation-PGL 02 lands, its Kit.cs/Casting.cs/GameplayKeys.cs hooks touch different lines (GaugeTransactions, the positional potency line,
  UseUtility, a different GameplayKeys row): no anchor overlap; apply_hooks.py still finds each anchor once (re-run `--check`).
- After applying: build `tests/Reimagined.DrgKit.Checks` (no .sln) and run `Reimagined.DrgKit.Checks <repo root>`; run
  `python -I -B -X utf8 data/jobs/e28-kits/DRG/check_drg_kit.py <repo root> --selftest`.
- Regenerate the kit after a sibling lane changes data/jobs/lancer-starter.json or curated/drg*.json:
  `python work/e27/lanes/kit-DRG/build_kit.py <repo root> <stage>` then copy <stage>/data/jobs/e28-kits/DRG over (the builder reads the
  current shared files, so e.g. rotation-LNC's lnc.life_surge is kept and only extended with the Lv88 charges).
