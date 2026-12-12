# kit-SCH hooks (integrator)

Apply `work/e27/lanes/kit-SCH/kit-SCH.patch` from the repo root (`git apply`; new files only). Then add these four one-line hooks.
`apply_hooks.py <copy root>` applies exactly these edits to a copy (it was used to test them, never on the main tree).

| id | file | anchor (exact, existing) | add |
|---|---|---|---|
| H0 | src/Reimagined.Runs/JobData.cs (LoadManifest) | after `        Apply(catalog, jobsDirectory);` (the line before `return catalog;`) | `        ScholarKitOverlay.ApplyIfEnabled(catalog, jobsDirectory);   // E28 kit-SCH hook H0 (OF_E28_KIT_SCH=1)` |
| H1 | src/Reimagined.Combat/JobResources.cs (AddGauge) | after `        if (maximum <= 0 \|\| amount == 0) return;` | `        if (E28GaugeGainBlocked(actor, id, amount)) return;   // E28 kit-SCH hook H1 (ScholarGauges.cs)` |
| H2 | src/Reimagined.Combat/Kit.cs (FinishUtility) | after `        ExtendStatuses(actor, ability);` (the one followed by `if (MaxCharges(actor, ability) > 1`) | `        E28AfterUtility(actor, ability, instance);   // E28 kit-SCH hook H2 (ScholarGauges.cs)` |
| H3 | src/Reimagined.Combat/SpecRotation.cs (SpecTarget) | the expression `... \|\| Gameplay.Number(ability, "potency") > 0 ? enemy.Definition.Id : actor.Id;` | insert ` \|\| E28StatusTargetsEnemy(actor, ability)` before ` ? enemy.Definition.Id` |

H1-H3 are no-ops for every actor whose kit has no `e28Rules` (only data/jobs/e28-kits/SCH/kit.json has it). H0 does nothing unless
`OF_E28_KIT_SCH=1`. Without the hooks the patch only compiles; the SCH data then never loads in the host.

Run the check (copy or main tree after integration):
`dotnet build tests/Reimagined.SchKit.Checks/Reimagined.SchKit.Checks.csproj --artifacts-path <private>` then
`dotnet <private>/bin/Reimagined.SchKit.Checks/debug/Reimagined.SchKit.Checks.dll <repo root>` (exit 0 = all pass; the program forces the
overlay when H0 is off). Options: `SCHKIT_LEVELS=30,100`, `SCHKIT_SECONDS=30`.
Regenerate the data: `python -I -B -X utf8 tools/e28/kit_sch/build_sch_kit.py <repo root> <repo root>`.
