# wire-gathering hooks (採集 wiring)

Apply order (MEASURED in scratch, see STATUS.md):
1. `work/e27/lanes/sys-gathering/gathering-default-off.patch` FIRST. Without it the OriginalFront project does not compile
   (CS0246 GatherPoint / GatherMember / GatherVisit / GatheringJournal, measured by reverting it in scratch).
2. `work/e27/lanes/wire-gathering/wire-gathering.patch` (4 new files, no existing file touched).
3. The 7 one-line hooks below. They are listed by anchor text, not line number (the main tree moves). `hooks-reference.patch` holds
   the same 7 lines as a diff against HEAD f353b0fe; it applies to that HEAD (MEASURED) but not to a dirty working tree whose
   Program.cs differs near the anchors (`git apply --check` failed there, `-C1` succeeded). Treat the text below as the authority.

All hooks are inert by default: the host is null unless `OF_GATHER=1`, the front consumes nothing unless `OF_GATHER=1` AND
`OF_GATHER_HANDLER_TYPE` (OPEN value, from a live measurement) are set.

## src/Reimagined.OriginalFront/Program.cs

H1 field, directly after the line containing `private StoreHost? storeHost;`:
```
    private E27.GatheringWireHost? gatherHost;   // E27 wire-gathering (work/e27/lanes/wire-gathering): only with OF_GATHER=1
```
H2 attach, directly before the line containing `if (Environment.GetEnvironmentVariable("OF_CLASS_CHANGE") != "0") inventory.ClassChange`
(the items lane has attached the inventory there; `project`, `runs`, `territory`, `Career()` are in scope):
```
        gatherHost = E27.GatheringWireHost.TryAttach(runs, Op, Say, () => territory, () => Career().SelectedJobId, project);   // E27 wire-gathering (null unless OF_GATHER=1)
```
H3 dispatch, directly before the line `            case "inv-sync":` in the message switch:
```
            case E27.GatheringWireHost.MessageType: Emit(E27.GatheringWireHost.Handle(gatherHost, m)); break;   // E27 wire-gathering (refused gathering-disabled when off)
```
H4 self-test, directly after the line containing `TrialMoveChecks.Run(a, dir, Check);`:
```
        E27.GatheringWireChecks.Run(a.ProjectRoot, dir, Check);   // E27 wire-gathering (own save, switches passed in, never from the shell)
```

## work/original-client-run/bridge_front.py

P1 import, directly before the line starting `try:   # E26-ranges: indoor room doors (OF_ROOM_WARP=1` (module level):
```
import e27_gathering_wire as e27g   # E27 wire-gathering: inert unless OF_GATHER=1 and OF_GATHER_HANDLER_TYPE are set (HOOKS.md P1)
```
P2 client packets, in `on_client_ipc`, directly before the line `        self._events_client(op, p)         # events lane: Talk 766, ...`:
```
        if e27g.bridge_client(self, op, p): return   # E27 wire-gathering (HOOKS.md P2): False unless OF_GATHER=1 + OF_GATHER_HANDLER_TYPE
```
P3 host answers, in class `BridgeConn`, directly before `    def r_inv_loot(self, m):` (the `r_<type>` dispatch picks it up):
```
    r_gather_result = lambda self, m: e27g.bridge_host(self, m)   # E27 wire-gathering (HOOKS.md P3): the rules host gather-result
```

## Not hooks, still needed for anything to reach the client (all OPEN, see STATUS.md)
- A selectable MIN / BTN career: ClientQuests.ClassJobIds has no BTN (doh-BTN lane gate G1); TryAttach's job function then always
  returns a combat job, so every open is refused `job-not-gatherer`.
- RemainingSource / YieldSource on the host (no local source for uses, success or yield). Null = every open refused `remaining-unverified`.
- The three front values `OF_GATHER_HANDLER_TYPE`, `OF_GATHER_SCENE`, `OF_GATHER_SELECT_MAP` from live measurements.
- Suite runner: the checks run inside the OriginalFront `--self-test` (H4) and as
  `python -I -B -X utf8 work/original-client-run/e27_gathering_test_wire.py`; add the latter to the suite list if wanted (not done here:
  shared list).
