# HOOKS for bug-geometry-a2f1 (all in tests/Reimagined.Geometry.Checks/Program.cs; apply the patch first)

Patch: `git apply work/e27/lanes/bug-geometry-a2f1/geometry-fast-wallplane.patch` (adds FastMode.cs and FastModeChecks.cs, no existing file touched).

1. Program.cs line 366 (RealData.Run), replace
   `var graph = PcbDerivedWalkGraph.Flood(mover, starts, out var startNodes, validateSteps: []);`
   with
   `var graph = FastMode.Flood(mover, starts, out var startNodes, input);`
   (keep the trailing comment and the `Console`/timing lines as they are).
2. Program.cs line 467 (wall loop), replace
   `var before = Vector3.Dot(feet - centre, nrm) * side; var after = Vector3.Dot(end - centre, nrm) * side;`
   with
   `var (before, after) = WallPlane.Sides(world, feet, end, nrm, side, centre);`
3. Program.cs line 67, add a line after `Synthetic.Run(Check);`:
   `FastModeChecks.Run(Check);`
   and (optional, makes `--synthetic` cover it) after line 47 inside the `--synthetic` block:
   `FastModeChecks.Run((ok, name, detail) => { Print(ok, name, detail); if (!ok) bad++; });`

Switch: fast is the default; `FFXIV_GEOMETRY_FULL=1` restores the original 3,000,000-node flood from all starts (hook 1 only; hook 2 is a
correction of the expectation, not a mode). Knobs: FFXIV_GEOMETRY_FLOOD_NODES (phase-1 cap, default 250000), FFXIV_GEOMETRY_FLOOD_MARGIN (m, default 40).

Note: with hook 1 in place the default full run still rewrites evidence/territories/*/collision-checks.json (graphNodes will be smaller in fast
mode); run once with FFXIV_GEOMETRY_FULL=1 if the evidence files must keep the 3,000,000-node figure.
Per-pack diagnostic without touching evidence: `Reimagined.Geometry.Checks --real state/conversion-cache/territories/<bg>/collision/gate-input.json`.
