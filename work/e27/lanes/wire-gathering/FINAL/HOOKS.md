# wire-gathering hooks (採集), FINAL 2026-12-12, base HEAD 26eea7f6

Apply order (MEASURED in scratch):
1. `work/e27/lanes/sys-gathering/gathering-default-off.patch` FIRST. Without it OriginalFront fails with CS0246 (GatherPoint / GatherMember / GatherVisit / GatheringJournal).
2. `FINAL/wire-gathering.patch` (4 new files).
3. The 7 hooks below, by anchor text. Each anchor occurs exactly once at HEAD 26eea7f6.

`FINAL/hooks-reference.patch` holds the same lines as a diff. It was generated against HEAD 26eea7f6 plus steps 1-2, and `git apply --check` gives rc 0 there and on the clean HEAD tree. It collides textually with other lanes' diff-form hooks on the same anchors, so treat the text below as the authority.

Changed from the lane's HOOKS.md: P1 is now a guarded import, and P2/P3 test `e27g is not None`. e27_gathering_wire imports `event_packets`, which bridge_front treats as optional (the events lane sits in a try block). With the old unconditional import, a missing event_packets.py stops the whole front from starting. This was MEASURED in scratch: `ModuleNotFoundError: event_packets`. With the guard, bridge_front imports and e27g is None. This is the same defect WAVE4 asked wire-teleport to fix (F1/F3).

## src/Reimagined.OriginalFront/Program.cs
H1, after the line containing `    private StoreHost? storeHost;`:
```
    private E27.GatheringWireHost? gatherHost;   // E27 wire-gathering (work/e27/lanes/wire-gathering): only with OF_GATHER=1
```
H2, before the line containing `if (Environment.GetEnvironmentVariable("OF_CLASS_CHANGE") != "0") inventory.ClassChange`:
```
        gatherHost = E27.GatheringWireHost.TryAttach(runs, Op, Say, () => territory, () => Career().SelectedJobId, project);   // E27 wire-gathering (null unless OF_GATHER=1)
```
H3, before the line `            case "inv-sync":`:
```
            case E27.GatheringWireHost.MessageType: Emit(E27.GatheringWireHost.Handle(gatherHost, m)); break;   // E27 wire-gathering (refused gathering-disabled when off)
```
H4, after the line containing `        TrialMoveChecks.Run(a, dir, Check);`:
```
        E27.GatheringWireChecks.Run(a.ProjectRoot, dir, Check);   // E27 wire-gathering (own save, switches passed in, never from the shell)
```

## work/original-client-run/bridge_front.py
P1 (module level), before the line starting `try:   # E26-ranges: indoor room doors (OF_ROOM_WARP=1`:
```
try:   # E27 wire-gathering (HOOKS.md P1): inert unless OF_GATHER=1 and OF_GATHER_HANDLER_TYPE are set; the front runs without it
    import e27_gathering_wire as e27g
except ImportError:   # pragma: no cover
    e27g = None
```
P2, in `on_client_ipc`, before the line `        self._events_client(op, p)         # events lane: Talk 766, ...`:
```
        if e27g is not None and e27g.bridge_client(self, op, p): return   # E27 wire-gathering (HOOKS.md P2): False unless OF_GATHER=1 + OF_GATHER_HANDLER_TYPE
```
P3, in class `BridgeConn`, before `    def r_inv_loot(self, m):`:
```
    r_gather_result = lambda self, m: e27g.bridge_host(self, m) if e27g is not None else self.r_unknown(m)   # E27 wire-gathering (HOOKS.md P3): the rules host gather-result
```

`../harness/apply_hooks.py` inserts exactly these lines into a scratch copy.

## Shared anchors
wire-crafting uses the same three Program.cs anchors (H1, H3, H4). Both hook sets were applied together in one scratch tree and built with 0 warnings and 0 errors.

## Suite runner (integrator)
- Add sys-gathering's tests/Reimagined.Gathering.Checks to the build and run lists.
- Add `python -I -B -X utf8 work/original-client-run/e27_gathering_test_wire.py`. It is not named `test_*`.
- Add OF_GATHER, OF_GATHER_HANDLER_TYPE, OF_GATHER_SCENE and OF_GATHER_SELECT_MAP to the unset list.

## Not hooks, but needed before anything reaches the client (OPEN)
- A selectable MIN / BTN career: ClientQuests.ClassJobIds has no BTN. adapt-crafting-gathering hook A1 adds classes 8-18.
- Host RemainingSource / YieldSource. They are null, so every open is refused `remaining-unverified`.
- The values of OF_GATHER_HANDLER_TYPE, OF_GATHER_SCENE and OF_GATHER_SELECT_MAP, from live measurement.
