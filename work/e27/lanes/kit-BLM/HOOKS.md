# HOOKS kit-BLM (integrator)

`kit-BLM.patch` adds 10 new files only. Nothing changes until one line is added after `JobData.LoadManifest`. Without the line, the main tree behaves exactly as before.

1. `src/Reimagined.OriginalFront/Program.cs`, immediately after line 137 `catalog = JobData.LoadManifest(Path.Combine(project, "data/jobs"));`:
   `if (Environment.GetEnvironmentVariable("OF_E28_BLM_KIT") == "1") E28BlmKit.Apply(catalog, Path.Combine(project, "data/jobs"));`
2. The same line in `src/Reimagined.Server/Program.cs`, after line 27 `var catalog = JobData.LoadManifest(jobsDirectory);`:
   `if (Environment.GetEnvironmentVariable("OF_E28_BLM_KIT") == "1") E28BlmKit.Apply(catalog, jobsDirectory);`
   Add the same line in any test host that should see the kit.
3. Order with other lanes:
   - rotation-THM: its 0003 hook (`SpecOverlay.Apply` inside `JobData.LoadManifest`) runs first, by construction. This lane then replaces all BLM brackets Lv30-100, so the THM overlay's BLM Lv40-49 entries are superseded. Its THM brackets are untouched.
   - Other kit lanes (`E28WhmKit` and the rest) are independent. The lines can go in any order.
4. Call `Apply` once. A second call throws `JobDataException` ("already applied").
5. Checks after applying:
   - `python -I -B -X utf8 tools/e28-kit-BLM/check_blm_kit.py <repo>` (data, no engine)
   - `dotnet run --project tests/Reimagined.BlmKit.Checks -c Release -- <repo>` (rules-host path, about 2.5 min; it calls `Apply` itself, so it needs no hook)
6. Optional: `BlackMageGauges` (src/Reimagined.Combat) can serve as a debug assertion in a host. Use `BlackMageGauges.Load(kit.json).Violations(snapshot, level, quests)`. No hook is required.

Rebuild the data with `tools/e28-kit-BLM/build_blm_kit.py <repo>` and `build_blm_spec.py <repo>` after any change to `data/jobs/generated/{thm,blm}` or to the BLM catalog.
