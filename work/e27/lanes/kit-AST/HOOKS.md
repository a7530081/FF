# kit-AST hooks (integrator)

Install = `git apply work/e27/lanes/kit-AST/kit-AST.patch` from the repo root (NEW files only, edits no existing file), then the
one-line hooks below. Each inserted line ends with `// E28 kit-AST hook (...)`. Anchors were verified once each against HEAD 4f1717d6 and b688cdf0 (no change to the hooked files between them; final run on b688cdf0)
(the working tree had the same text for these files). The scratch helper that applied them for the test run is reproduced in the
"apply" section at the end.

| # | file | where (anchor = existing line) | exact line |
|---|---|---|---|
| H1 | data/jobs/catalog-manifest.json | append to `files` (after `"arcanist-starter.json"`) | `"e28-kits/AST/astrologian.json"` |
| H2 | src/Reimagined.Runs/JobData.cs | insert after `var kitPath = Path.Combine(jobsDirectory, "curated", abbr + ".kit.json");` (Apply) | `            curatedPath = E28KitFiles.Pick(jobsDirectory, abbr, abbr + ".json", curatedPath); kitPath = E28KitFiles.Pick(jobsDirectory, abbr, abbr + ".kit.json", kitPath);   // E28 kit-AST hook (E28KitFiles.cs)` |
| H3 | src/Reimagined.Runs/JobData.cs | insert after `var strategyPath = Path.Combine(jobsDirectory, "strategies", abbr + ".json");` | `            strategyPath = E28KitFiles.Pick(jobsDirectory, abbr, "strategy.json", strategyPath);   // E28 kit-AST hook (E28KitFiles.cs)` |
| H4 | src/Reimagined.Runs/JobData.cs | insert after `var specPath = Path.Combine(jobsDirectory, "spec-rotations", abbr + ".json");` | `            specPath = E28KitFiles.Pick(jobsDirectory, abbr, abbr + ".spec.json", specPath);   // E28 kit-AST hook (E28KitFiles.cs)` |
| H5 | src/Reimagined.Combat/Kit.cs | insert after `if (Gameplay.Flag(ability, "requiresCombat") && !enemies.Values.Any(e => e.Attackable && e.Enmity.Count > 0)) return "requires-combat";` (GaugeRestriction, before its `return null;`) | `        if (AstGaugeRestriction(actor, ability) is { } e28) return e28;   // E28 kit-AST hook (AstrologianGauges.cs)` |
| H6 | src/Reimagined.Combat/Kit.cs | insert after `if (consumed.Length > 0 && ActiveStatus(actor, consumed) is { } status) actor.Statuses.Remove(status.Id);` (last line of GaugeTransactions) | `        AstGaugeRules(actor, ability);   // E28 kit-AST hook (AstrologianGauges.cs)` |
| H7 | src/Reimagined.Combat/Casting.cs | insert before `if(actor.LeyLinesUntil>Tick && actor.Position.Distance(actor.LeyLinesPosition)<=3) seconds*=0.85;` (CastDuration, the line after `seconds=SpeedScaled(actor,seconds);`, which kit-SAM H7b replaces) | `        seconds=Math.Max(0,seconds-AstCastReduction(actor,ability));   // E28 kit-AST hook (AstrologianGauges.cs)` |

No GameplayKeys.cs change: the new behaviour is kit data (`ast.kit.json` "astRules", read by AstrologianGauges.cs through
JobKit.AdditionalData) and a status property (`castSecondsReduction`), which the catalog key check does not cover. Every ability key
used in `astrologian.json` is already in GameplayKeys.All (the catalog loaded with Validate in the test run).

## Switch
- `RULES_E28_KITS=0` (rules host environment): H2-H4 return the default path wherever one exists; AST has none, so it keeps its e28 files (the catalog still loads). To switch AST off, leave H1
  out of the manifest. H5-H7 are inert for every job without `astRules` / `castSecondsReduction` (they return at once).

## Overlap with other lanes
- kit-DRG replaces the `var curatedPath` / `var kitPath` / `var specPath` lines with `E28Kits.Resolve(...)`. If kit-DRG H2-H4 landed
  first, skip AST H2 and H4 (Resolve already finds `e28-kits/AST/ast.json`, `ast.kit.json`, `ast.spec.json`, the same file names);
  H3 (strategy) is still needed because Resolve has no strategy kind. If both land, the Pick lines are harmless (same path).
- kit-DRG H7 inserts right after `GapCloserRestriction` (top of GaugeRestriction); AST H5 is at the end of it: different lines.
- rotation-PGL inserts after the `gaugeGain` line of GaugeTransactions; AST H6 is after the last line: different anchors.
- kit-GNB H1/H2 are in ApplyStatuses / ConsumeStacks; none share an anchor with H5-H7.
- kit-SAM H2/H3 insert after the same GaugeRestriction / GaugeTransactions anchors as AST H5/H6, kit-WAR inserts after the same
  `var kitPath` / `var specPath` anchors as AST H2/H4, rotation-MRD after `var specPath`: anchored insertion (as apply_hooks.py does)
  lets all of them coexist in any order; a context-diff patch of the same lines would conflict. kit-SAM H7b replaces
  `seconds=SpeedScaled(actor,seconds);`, which is why AST H7 anchors on the following Ley Lines line.
- Member names: AstrologianGauges.cs uses only `Ast*` members (AstRuleFor, AstGaugeRestriction, AstGaugeRules, AstCastReduction,
  field astRules) and the kit data key `astRules`, because kit-SCH and kit-WAR read a kit key `e28Rules` and define `E28*` members in
  the same partial CombatWorld.
- `E28KitFiles.cs` is a lane-specific file name (kit-DRG ships `E28Kits.cs`): no file collision.

## Run after install
- Data check against the raw sheets: `work/original-client-study/venv/Scripts/python.exe -I -B -X utf8 tools/e28/kit_ast/check_ast_kit.py <repo root>`
- Planner check: build `tests/Reimagined.AstKit.Checks` (no .sln) with work/engine_route/dotnet, then
  `Reimagined.AstKit.Checks <repo root> [<result.json>]` (env `AST_LEVELS=30,50,...` to narrow; full default list ~30 min).
- Regenerate the data after a change to data/jobs/generated/ast: `python -I -B -X utf8 tools/e28/kit_ast/build_ast_kit.py <repo root> <repo root>`.

## apply (scratch helper used for the test run)
Anchored on the exact lines above, refuses unless each anchor occurs once; kept at
`work/e27/lanes/kit-AST/apply_hooks.py`.
