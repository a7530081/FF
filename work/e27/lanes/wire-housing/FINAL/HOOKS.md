# wire-housing FINAL hooks (integrator)

Generated from the table in `apply_final_hooks.py` (the same table that was applied to a scratch copy of HEAD and built/tested; see READY.md).
Apply `wire-housing-FINAL.patch` first (new files only). Anchor on the quoted text: each occurs exactly once in HEAD (checked by the script, which asserts it).
Automatic form, on a COPY or at integration time: `python apply_final_hooks.py <tree-root> wire-housing`.

1. `src/Reimagined.OriginalFront/Program.cs`: Insert AFTER the line containing

```
    private RoomWarpHost? roomWarps;
```

the line(s):

```
    private readonly E27.HousingHost? housingHost = E27.HousingHost.FromEnvironment(Console.WriteLine);   // E27 wire-housing (OF_HOUSING=1, default off): E27/HousingHost.cs
```

2. `src/Reimagined.OriginalFront/Program.cs`: Insert BEFORE the line containing

```
            case "raise-answer":
```

the line(s):

```
            case E27.HousingHost.MessageType when housingHost is not null: housingHost.Handle(m, E27.HousingHost.Served(territories), new RoomWarpPorts(RoomWarpNow, ArriveTravel, RoomWarpInside, Say, Console.WriteLine)); break;   // E27 wire-housing (e27_housing_front.py)
```

3. `src/Reimagined.OriginalFront/Program.cs`: Insert AFTER the line containing

```
        RangeRoomChecks.Run(a, dir, Check);
```

the line(s):

```
        E27.HousingChecks.Run(Check);   // E27 wire-housing (E27/HousingHost.cs): sets and restores OF_HOUSING itself
```

4. `work/original-client-run/bridge_front.py`: Insert BEFORE the line containing

```
try:   # E26-stations: quest event objects
```

the line(s):

```
import e27_housing_front as ehs   # E27 wire-housing (OF_HOUSING=1, default off): ehs.on_client tests the switch itself
```

5. `work/original-client-run/bridge_front.py`: Insert AFTER the line containing

```
            rwp.on_client(self, op, p)
```

the line(s):

```
        ehs.on_client(self, op, p)   # E27 wire-housing: a housing Warp click -> housing-warp to the rules host; never answers the client
```

6. `work/e14/run-suites.sh`: add `OF_HOUSING` to an `unset OF_...` line (none of the four E27 wire switches is unset there today), so a suite never inherits it from the shell.
