# wire-mounts-minions: hooks for the integrator

Apply `wire-mounts-minions.patch` first (`git apply work/e27/lanes/wire-mounts-minions/wire-mounts-minions.patch`, new files only). The C# files compile into Reimagined.OriginalFront on their own (the csproj has no explicit Compile list) and stay inert: nothing calls them until the hooks below are added. Every hook is anchored on quoted existing text, not on line numbers (the writer agent is editing both files). Each anchor occurs exactly once in HEAD 70e562f3 and in the working tree as measured on 2026-12-12.

Switch: `OF_E27_MOUNTS_MINIONS=1` (host and front read the same name at every call; unset = off). Add it to the list of OF_* switches that work/e14/run-suites.sh unsets, as for the other default-off switches (do not run the suites from a patch lane).

## Host (src/Reimagined.OriginalFront/Program.cs)

H1. Replace this line (Bridge, case `"travel-sync" or "travel-op" or "teleport" or "flight-sync"`):

    if (travelHost.Handle(m) is { } travelAnswer)

with

    if (E27MountsMinionsHost.Wrap(runs, Op, m, travelHost.Handle, Say) is { } travelAnswer)   // E27 wire-mounts-minions: same as travelHost.Handle(m) unless OF_E27_MOUNTS_MINIONS=1

H2. Self-test: add this line directly after the existing `TrialMoveChecks.Run(a, dir, Check);` line:

        E27MountsMinionsChecks.Run(a.ProjectRoot, dir, Check);   // E27 wire-mounts-minions: sets and restores its own switch

## Front (work/original-client-run/bridge_front.py)

F1. Add this line (column 0) directly before the line `try:   # E17 flight / dive / pillion (work/lane-flight); ...`:

    import e27_mounts_minions_front as e27mm   # E27 wire-mounts-minions: inert unless OF_E27_MOUNTS_MINIONS=1 (read per call)

F2. In `r_travel_result`, add this line (8 spaces) directly before the line `        if op == 'water' and meta.get('dive') is not None and ffl is not None:`:

        if op == 'water' and (e27s := e27mm.water_result_steps(m, self.player, self._travel_actor_ids(), self.__dict__.setdefault('pillion_seats', {}), ffl if ffl is not None and ffl.on('OF_PILLION') else None)): self._tsteps(e27s, e27mm.describe(m))   # E27 wire-mounts-minions

Nothing else. Minions (CT 102/103 -> AC 270) keep the existing OF_STORE branch; no hook touches it.

## After registering

    venv python -I -B -X utf8 work/original-client-run/e27_mounts_minions_replay_test.py   # 8 tests, OK
    venv python -I -B -X utf8 work/original-client-run/e27_mounts_minions_hook_test.py     # SKIP before F1/F2, then E27-MM-HOOK 6/6
    venv python -I -B -X utf8 work/original-client-run/test_travel_front.py                 # existing, 28/28 with F1/F2 applied (scratch)
    Reimagined.OriginalFront --self-test                                                    # +13 "E27-mm" checks (same Run as the lane harness: 13/13)

Measured in a scratch copy with H1, H2, F1 and F2 applied: Reimagined.OriginalFront builds with 0 warnings and 0 errors, bridge_front imports, the hook test gives 6/6 and test_travel_front.py gives 28/28. The full Bridge self-test was not run (it needs the whole data/ tree and was not started from a patch lane).
