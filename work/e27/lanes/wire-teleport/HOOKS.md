> SUPERSEDED: use FINAL/HOOKS.md (base 1e7f4146, guarded F1/F3 imports). This file is kept as the original lane text.

# wire-teleport hooks (integrator only; 7 one-line additions, no existing line changes)

Apply `wire-teleport-0001.patch` first (3 new files). Then add each line below. Line numbers are HEAD 70e562f3; the anchor text is what counts
(each anchor occurs exactly once in HEAD and in the 2026-12-12 working tree; `harness/apply_hooks.py <copy-of-tree>` inserts exactly these lines and fails on a missing/duplicate anchor).
All hooks are inert unless `OF_E27_TELEPORT=1` (host: read once at start in `TeleportWire.Attach`; front: read per call in `e27tp.on()`).
Add `OF_E27_TELEPORT` to the unset list of the suite runner together with the other OF_* switches.

Do NOT also apply work/e27/lanes/sys-teleport/ref-default-off-teleport.patch with `OF_AETHERNET_VALIDATE_SOURCE`: both refuse the same case
(`wrong-source-territory`); pick one. This lane needs no edit of RunService.Travel.cs.

## Host: src/Reimagined.OriginalFront/Program.cs

H1. AFTER `private TravelHost? travelHost;` (line 100):
```
    private E27.TeleportWire? e27Teleport;   // E27 wire-teleport (OF_E27_TELEPORT=1 only): aethernet source-territory guard, work/e27/lanes/wire-teleport/HOOKS.md
```
H2. AFTER the line ending `om.Kind == "opening" : null);` (line 245, end of the `travelHost = new TravelHost(` statement, inside the travel `if` block, so `travelCatalog` is in scope):
```
            e27Teleport = E27.TeleportWire.Attach(travelCatalog, Console.WriteLine);   // E27 wire-teleport: null unless OF_E27_TELEPORT=1
```
H3. AFTER `if (travelHost is null) { Emit(TravelHost.NotAttached(m)); break; }` (line 796, case "travel-sync" or "travel-op" ...):
```
                if (e27Teleport?.Before(m, territory) is { } e27Refused) { Emit(e27Refused); Console.WriteLine($"TRAVEL {type} {(string?)m["op"]} -> {JsonSerializer.Serialize(e27Refused, json)} (E27 wire-teleport guard)"); break; }
```

## Front: work/original-client-run/bridge_front.py

F1. AFTER `    tfl = tpk = None` (line 40, end of the travel import try/except):
```
import e27_teleport_wire as e27tp   # noqa: E402  (E27 wire-teleport: every hook tests e27tp.on() = OF_E27_TELEPORT=1 first)
```
F2. BEFORE `            if meta.get('reply'):` (line 1500, inside `if op == 'teleport-query':` of `r_travel_result`):
```
            if meta.get('reply') and not meta.get('testaid') and e27tp.on(): self._tsteps(e27tp.teleport_reply_steps(m, meta.get('aeth', 0)), 'teleport-query reply (ACS 203, E27 code guard)'); return
```

## Front: work/original-client-run/event_flow.py

F3. BEFORE `# ---------------------------------------------------------------- constants` (line 62, after the optional-module imports):
```
import e27_teleport_wire as e27tp   # noqa: E402  (E27 wire-teleport: aethernet_note only when OF_E27_TELEPORT=1)
```
F4. AFTER `            step.travel.append({'op': 'aethernet', 'from': aid, 'to': int(params[1])})` (line 1219, `_aetheryte_return`):
```
            if e27tp.on(): step.notes.append(e27tp.aethernet_note(self, aid, int(params[1])))
```

## After hooking
- `dotnet build` of Reimagined.OriginalFront (proved in scratch: HEAD + patch + H1-H3 builds with TreatWarningsAsErrors).
- `python -I -B -X utf8 work/original-client-run/test_e27_teleport_wire.py` (13 checks).
- Existing suites unchanged with the switch unset (not run by this lane: Travel.Checks, test_travel_flow.py, test_travel_front.py).
