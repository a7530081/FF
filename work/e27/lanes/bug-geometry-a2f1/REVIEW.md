# REVIEW bug-geometry-a2f1
Verdict: integrate-after-fix (minor; hold not needed).

- Applies: `git apply --check` OK. New files only (FastMode.cs, FastModeChecks.cs, test project); no product code touched.
- Hooks verified: Program.cs lines 47/67/366/467 match HOOKS.md text exactly; Flood params (maxNodes, maxRadius, validateSteps), Truncated, NodeCount, Raycast, CollisionPack/CollisionSource signatures all exist.
- Inert: not literally. The patch is inert until the 3 manual hooks; after hook 1 fast flood is DEFAULT-ON (FFXIV_GEOMETRY_FULL=1 restores old). Hook 2 is a changed expectation. Acceptable for a test-only project, but integrate must apply hooks and say so.
- Paths/network: none absolute, none network. TC names: not applicable (no names). Web values: none.
- Tests: 3 synthetic checks assert numeric distances (lean 0 and 8 deg) and phase-2 selection/radius floor. Real-data claims (298->300, 11 min) are measured by the lane only, not re-run here.
- Fix needed: fast mode makes graphNodes smaller and the suite rewrites evidence/territories/*/collision-checks.json; integrate must run once with FFXIV_GEOMETRY_FULL=1 (or accept changed evidence) so evidence is not silently degraded. Also fast phase 2 weakens "reachability from all starts"; keep the one-line note in the test output (already printed).
- STATUS honest: states unrelated open failures (a2f2 299/300, d2t1/r2f1, NPC-floor) and that the default suite was not run. Not human-play evidence.
