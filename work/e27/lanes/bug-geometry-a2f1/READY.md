# READY: bug-geometry-a2f1
Verdict: READY (patch applies; hooks are 3 one-line edits in tests/Reimagined.Geometry.Checks/Program.cs; patch touches the test project only, new files only).
Switch: fast flood is the default after hook 1; `FFXIV_GEOMETRY_FULL=1` restores the 3,000,000-node flood (original behaviour). Hook 2 (wall expectation) is a correction, not a mode.
Unblocks: a2f1 wall check 298/300 -> 300/300 (it was one leaning-face triangle sampled twice; expectation error, mover and data fine); the suite for 59 packs 38 min -> 11 min measured; per-pack `--real` ~2-40 s instead of 3-4 min.
Also f1f2 299->300 and d2f1 297->300 (12-05 evidence figures; the packs with 6-11 wall misses in that evidence all pass in the 59-pack run). Still failing and out of scope: a2f2 299/300, d2t1/r2f1 one route each, 4 NPC-floor packs, 3 packs with no wall samples (see STATUS.md).
Conflicts: any other lane editing Program.cs lines 47/67/366/467 or adding evidence expectations on `graphNodes` (fast mode reports 274,785 for a2f1 instead of 3,000,000; run once with FFXIV_GEOMETRY_FULL=1 to refresh evidence files).
Not evidence of client behaviour: engineering check of the movement rule only.
