# wire-housing HOOKS (integrator)

Apply `wire-housing.patch` first (4 new files). Then add exactly these lines. Each is one line; each was applied in a scratch copy of HEAD
63e94e35, built (0 warnings, 0 errors) and replayed (see STATUS.md). Insert by anchor, not by line number.

## src/Reimagined.OriginalFront/Program.cs (class Bridge)

H1. After the line `    private RoomWarpHost? roomWarps;` (field list):

```
    private readonly E27.HousingHost? housingHost = E27.HousingHost.FromEnvironment(Console.WriteLine);   // E27 wire-housing (OF_HOUSING=1, default off): E27/HousingHost.cs
```

H2. In `Handle(JsonObject m)`'s `switch (type)`, directly before the line `            case "raise-answer":`:

```
            case E27.HousingHost.MessageType when housingHost is not null: housingHost.Handle(m, E27.HousingHost.Served(territories), new RoomWarpPorts(RoomWarpNow, ArriveTravel, RoomWarpInside, Say, Console.WriteLine)); break;   // E27 wire-housing (e27_housing_front.py)
```

H3 (self-test list, optional but recommended). After the line `        RangeRoomChecks.Run(a, dir, Check);   ...`:

```
        E27.HousingChecks.Run(Check);   // E27 wire-housing (E27/HousingHost.cs): sets and restores OF_HOUSING itself
```

## work/original-client-run/bridge_front.py

B1. Directly before the line `try:   # E26-stations: quest event objects ...` (module imports):

```
import e27_housing_front as ehs   # E27 wire-housing (OF_HOUSING=1, default off): ehs.on_client tests the switch itself
```

B2. In `BridgeConn._events_client`, directly after the line `            rwp.on_client(self, op, p)` (same indentation as the `if rwp ...` line, 8 spaces):

```
        ehs.on_client(self, op, p)   # E27 wire-housing: a housing Warp click -> housing-warp to the rules host; never answers the client
```

## Optional registration of the checks (not done by this lane; shared list)

- work/e14/run-suites.sh: the checks are deliberately named outside `test_*.py`. To run them in the suite, add
  `e27_housing_replay_check.py` (no data needed) and `e27_housing_check_data.py` (needs the TC sheets and the R10 schema folder).

## Behaviour with the switch states

- OF_HOUSING unset (default): H1 leaves the field null; H2's `when` guard never matches (the message type is never sent anyway, because
  B2's module returns at once); H3 checks only that the host is null when unset/2 and restores the variable. The Bridge and the front behave
  as without the hooks (front: client packets byte-identical, MEASURED in scratch for two clicks).
- Front on, host off (half set): the front sends `housing-warp`; Program.cs's message switch has no default arm, so it is ignored
  (same as `room-warp`). The front still logs its own HOUSING line.
- Both on: see STATUS.md decision table.
