# wire-teleport hooks (integrator only; 7 additions, no existing line changes)

FINAL version, base HEAD 26eea7f6 (2026-12-12). F1/F3 are Codex's guarded-import form (work/codex/takeover2/wire-teleport/proposal.patch), which is
the fix REVIEW.md asked for; the rest is unchanged from ../HOOKS.md.

Apply `FINAL/wire-teleport-0001.patch` first (3 new files). Then add each block below. Line numbers are HEAD 26eea7f6 and only a guide; the anchor
text is what counts. Anchors are substrings: each occurs exactly once in HEAD 26eea7f6 (H1 and H2 lines now carry trailing comments, so match the
line CONTAINING the anchor). `FINAL/apply_hooks.py <copy-of-tree>` inserts exactly these lines (keeping the file's CRLF/LF) and fails on a missing
or duplicate anchor. Never run it on the main tree before the patch is applied.
All hooks are inert unless `OF_E27_TELEPORT=1` (host: read once at start in `TeleportWire.Attach`; front: read per call in `e27tp.on()`).
Add `OF_E27_TELEPORT` to the unset list of the suite runner together with the other OF_* switches.

Do NOT also apply work/e27/lanes/sys-teleport (ref patch, `OF_AETHERNET_VALIDATE_SOURCE`): both refuse the same case (`wrong-source-territory`);
sys-teleport/FINAL/READY.md is already `superseded-by wire-teleport`. This lane needs no edit of RunService.Travel.cs.

## Host: src/Reimagined.OriginalFront/Program.cs

H1. AFTER the line containing `private TravelHost? travelHost;` (line 101):
```
    private E27.TeleportWire? e27Teleport;   // E27 wire-teleport (OF_E27_TELEPORT=1 only): aethernet source-territory guard, work/e27/lanes/wire-teleport/HOOKS.md
```
H2. AFTER the line containing `openingOn ? t => territories.Maps.TryGetValue(t, out var om) && om.Kind == "opening" : null);` (line 247, end of the
`travelHost = new TravelHost(` statement, inside the travel `if` block, so `travelCatalog` is in scope):
```
            e27Teleport = E27.TeleportWire.Attach(travelCatalog, Console.WriteLine);   // E27 wire-teleport: null unless OF_E27_TELEPORT=1
```
H3. AFTER the line containing `if (travelHost is null) { Emit(TravelHost.NotAttached(m)); break; }` (line 800, case "travel-sync" or "travel-op" ...):
```
                if (e27Teleport?.Before(m, territory) is { } e27Refused) { Emit(e27Refused); Console.WriteLine($"TRAVEL {type} {(string?)m["op"]} -> {JsonSerializer.Serialize(e27Refused, json)} (E27 wire-teleport guard)"); break; }
```

## Front: work/original-client-run/bridge_front.py

F1. AFTER `    tfl = tpk = None` (line 40, end of the travel import try/except), at column 0 (4 lines):
```
try:
    import e27_teleport_wire as e27tp
except ImportError:
    e27tp = None
```
F2. BEFORE `            if meta.get('reply'):` followed by the `self._tsteps(tfl.teleport_reply_steps(...` line (line 1520, inside
`if op == 'teleport-query':` of `r_travel_result`):
```
            if meta.get('reply') and not meta.get('testaid') and e27tp is not None and e27tp.on(): self._tsteps(e27tp.teleport_reply_steps(m, meta.get('aeth', 0)), 'teleport-query reply (ACS 203, E27 code guard)'); return
```

## Front: work/original-client-run/event_flow.py

F3. BEFORE `# ---------------------------------------------------------------- constants` followed by `INVALID = ep.INVALID_ACTOR` (line 66, after the
optional-module imports), at column 0 (4 lines):
```
try:
    import e27_teleport_wire as e27tp
except ImportError:
    e27tp = None
```
F4. AFTER `            step.travel.append({'op': 'aethernet', 'from': aid, 'to': int(params[1])})` (line 1231, `_aetheryte_return`):
```
            if e27tp is not None and e27tp.on(): step.notes.append(e27tp.aethernet_note(self, aid, int(params[1])))
```

The wire-shops lane adds its own F1 one line above F3's anchor region (after `    stn = None`, line 60). The two do not share an anchor; both orders
were applied together in scratch and compile.

## After hooking
- `dotnet build` of Reimagined.OriginalFront with TreatWarningsAsErrors (proved in scratch at 26eea7f6 with wire-shops hooks also present).
- `python -I -B -X utf8 -W error work/original-client-run/test_e27_teleport_wire.py` (14 checks). Its name matches the `test_*.py` glob, so
  run-suites.sh picks it up as soon as the patch is applied.
- Existing suites unchanged with the switch unset (scratch: test_travel_flow 17 OK, test_travel_front 28/28, test_travel_packets 18 OK, test_event_flow
  PASS/FAIL list identical hooked vs unhooked).
