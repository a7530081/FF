# bug-geometry-a2f1 STATUS

## Findings
1. Failing walls on a2f1: ONE triangle sampled twice. MEASURED tests/Reimagined.Geometry.Checks/Program.cs:445-478 (`rng = new Random(3)` picks triangle 960058 twice; `tested` counts duplicates, so 1 wall = "298/300").
   Tri 960058 = a2f1_v1_wall1.pcb (MeshInstance, mat 0x207004), normal (-0.285, 0.141, -0.948), spans y 13.66..24.74. Sample feet (-84.23,13.57,299.96).
2. Cause = wrong expectation, not data and not the mover. MEASURED (scratch --diag): walking at the face, the mover stops (blocked=True) at z=298.46, 0.41 m from the face foot (z about 298.05), and
   HasLineOfSight is false. The check scored "crossed" because it measured the plane vertically through the triangle CENTRE (y 19.77): the face leans (normal.Y 0.14, 8 deg), so at the
   body (6 m below the centre) the real face is 0.87 m nearer than that plane (Program.cs:467 `Dot(end - centre, nrm)`).
3. Not a missing input. MEASURED: state/conversion-cache/territories/a2f1/collision/{collision.rcol,gate-input.json} still exist (work/e26/recycle-log-2.txt moved only scene/, lighting/, music for a2f1; the check reads only collision/).
   The same 298/300 is in evidence/territories/a2f1/collision-checks.json (ranUtc 2026-12-05, wallsHeld 298), so it predates the move.
4. Why 20+ min: MEASURED. The whole suite has 59 gate-input.json packs; per pack the time is the reachability flood (`PcbDerivedWalkGraph.Flood`, 3,000,000-node cap, about 80 us/node):
   a2f1 alone: flood 222-244 s of 228-250 s total; wall loop 0.2 s, NPC/mount/routes < 6 s. Old evidence totalMs summed over the 59 packs = 2265 s (38 min); a2f1 alone 3.3-4.2 min.
5. Fix to the wall expectation: measure from the vertical plane through the point where the probe ray meets the face (`WallPlane.Sides`). Vertical faces give identical numbers. MEASURED effect (--real, fast flood), see table.

| pack | old centre-plane (now) | anchored at probe |
|---|---|---|
| a2f1 | 298/300 | 300/300 |
| w1d1 | 300/300 (evidence 12-05) | 300/300 |
| f1f2 | 299/300 | 300/300 |
| s1f5 | 300/300 | 300/300 |
| d2f1 | 297/300 | 300/300 |
| a2f2 | 299/300 | 299/300 (tri 694738 a2f2_k1_kon01.pcb, OPEN, not analysed; same count as the 12-05 evidence) |
(An intermediate variant measured against the true triangle plane at feet height was REJECTED: it added new failures on w1d1/f1f2/s1f5 because a slanted triangle can be narrow at foot height and the body legitimately walks around it.)

## Speed (MEASURED, this session, ephemeral scratch build, `--real` per pack, nothing written to the repo)
- a2f1: 198-250 s -> 22 s (flood is 21 s of it; nodes 274,785 instead of 3,000,000). Route results identical (63/81/59 nodes, 3/3 exits).
- All 59 packs, fast mode: 11 min 6 s wall total (including 59 process starts) vs the 12-05 evidence sum of 38 min. Largest: d2f1 42 s, d2f2 27 s, a2f2 24 s.
- Fast mode = phase 1 flood from all starts capped at 250,000 nodes (towns and dungeons complete, identical to full); if truncated, phase 2 floods the 3 starts nearest each exit within (nearest distance + 40 m, min 60 m), cap 1,000,000.
  Full mode kept: `FFXIV_GEOMETRY_FULL=1`. Design iterations that failed and why: radius around all 40 starts (still 1.5M nodes); cap only (a2f1/d2f1/s1h1 routes "no path"); nearest 1 start (s1t1 route "no path"); nearest 3 passes all.

## Remaining failures in fast mode over all 59 packs (all unrelated to the flood or the wall plane; checked against FULL runs of d2t1 and r2f1)
d2t1 and r2f1 one route "no path" (same in FFXIV_GEOMETRY_FULL=1 MEASURED); NPC-floor <90% on f1t1 201/229, l1e1 418/530, r1e2 7/8, w1e6 49/65; s1e4, w1e4, w1ti have no wall samples (0/0, same as 12-05 evidence);
a2f2 299/300. OPEN, not analysed (outside this lane).

## What I ran
- Build: `DOTNET_CLI_HOME=work/engine_route/dotnet-home NUGET_PACKAGES=work/engine_route/nuget MSBuildEnableWorkloadResolver=false work/engine_route/dotnet/dotnet build <scratch copy of the test project + the 2 new files + 3 hook edits> -c Release --artifacts-path <scratch>`.
- `--synthetic` PASSED incl. 3 new FastModeChecks (lean 0 and 8 deg wall distances, phase-2 selection, radius floor).
- `--real <gate-input.json>` on a2f1 (original build, full: 298/300, 3m18s), a2f1 with timing instrumentation (flood 222-244 s), then the final build on all 59 packs.
- NOT run: the default no-arg suite, run-suites.sh, tools/suite (they rewrite evidence/); `git apply --check` of the patch: OK. The hooked Program.cs was tested as a scratch copy, not in the main tree.
- Scratch hygiene note: early commands wrote into the shared scratchpad dirs `proj`, `art`, `art2`, `ins.py` that older sessions (2026-12-04/05) had created; their old contents were overwritten (disposable build scratch). Later work used scratchpad/bga2f1.
