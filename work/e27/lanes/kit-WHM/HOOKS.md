# HOOKS kit-WHM (integrator)

The patch adds only new files; nothing runs until this one line is added (default behaviour of the main tree is unchanged without it).

1. `src/Reimagined.OriginalFront/Program.cs`, immediately after `JobData.LoadManifest(...)` (Bridge.Load): 
   `if (Environment.GetEnvironmentVariable("OF_E28_WHM_KIT") == "1") E28WhmKit.Apply(catalog, jobsDirectory);`
   Same one line (without the env gate if wanted) after `JobData.LoadManifest` in `src/Reimagined.Server/Program.cs` and in any test host.
2. Order with the rotation-CNJ lane: if `CnjSpecOverlay.Apply` is also registered, call it FIRST, then `E28WhmKit.Apply`. This lane replaces all WHM brackets Lv30-100 and wins for WHM; the CNJ overlay still owns CNJ Lv1-50.
3. After applying the patch, run `tools/e28-kit-WHM/check_whm_kit.py <repo>` (data) and `dotnet run --project tests/Reimagined.WhmKit.Checks -- <repo>` (rules).
No edits to existing files are required for the data to load. Not applying E28WhmKit leaves the new data folder unused.
