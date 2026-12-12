# sys-teleport lane (patch lane; main tree untouched; NOT queued for integration)

## Files
- sys-teleport-0001.patch: 2 NEW files under data/original-client/e27-sys-teleport/ (check_sys_teleport.py static read-only checker, register.json). `git apply --check` OK on HEAD 11d89ba. Inert: nothing reads them.
- ref-default-off-teleport.patch: copy of work/codex/systems/handoff/default-off/teleport.patch. It EDITS main files (RunService.Travel.cs Aethernet overload, Travel.Checks/Program.cs), so it is a reference for the integrator, not part of the new-file patch. `git apply --check` OK on HEAD. (MEASURED)

## Entry spec (rules side)
Scope: rules-side validation that an aethernet jump starts in the territory of the source aetheryte; teleport query/commit/cancel already exist.
1. Rules: apply ref-default-off-teleport.patch. Adds `Aethernet(op, from, to, ctx, bool validateSource)`; old signature delegates with false; op kind `travel-aethernet-validated`; refusal `wrong-source-territory` (territory = ctx.Territory, else career.TownLocation.TerritoryId). Refusal leaves position unchanged (test in patch).
2. Host hook: src/Reimagined.OriginalFront/TravelHost.cs:112 `"aethernet" => runs.Aethernet(op(what), I("from"), I("to"), c)` must pass `validateSource: Env("OF_AETHERNET_VALIDATE_SOURCE")=="1"` (PROPOSED switch name, default unset; add to the unset list of the suite runner by the integrator). Ctx() at TravelHost.cs:96 supplies TravelCtx(Territory, InCombat, Indoors) (ClientTravel.cs:119).
3. Front hook: event_flow.py talk handler (menu scene 0, EventReturn 710 `[4, dest]`) already sends `travel-op aethernet {from,to}` after finishing the event (docs/original-client-travel-packets.md section 6 row E14). The `from` must be the aetheryte/shard actually clicked (handler = 0x50000 + Aetheryte id, per open-aetheryte lane). No new packet.
4. Packets (known from docs/original-client-travel-packets.md): CT 202 teleport query {aetheryte, ticket, sub}; ACS 203 reply (0 OK, 2 gil, 4/other 1661, 5 not attuned, 6 in progress); then client UseAction(1,5) = 473, cast 5 s, CT 204 cancel; zoning PrepareZoning 474, InitZone 916, CT 201, ACS 200. Aethernet uses events 766/710, not these. No new packet fields are proposed.
5. Tests: Travel.Checks cases inside the ref patch (enabled refuses territory 140 source for Ul'dah, keeps position; accepts 130; original caller unchanged). Plus check_sys_teleport.py (below).

## Evidence
- MEASURED: aetherytes.json 68 rows, 27 teleport-listed (check_sys_teleport.py PASS). Group sizes {1:10, 2:11, 3:14, 4:1, 5:9}; group 4 has a single member so it can never pass `not-same-network` (MEASURED, data). 302 ordered pairs inside groups cross territories, so the check must use the SOURCE row's territory only, as the patch does. Grouped rows without arrival (arrival-unresolved): 62-69, 89.
- MEASURED: host routes teleport-query/commit/cancel and aethernet; neither the host nor RunService has the switch/overload yet (checker INFO lines).
- INFERRED: fee `teleport-fee-v1` and free aethernet are project rules (docs section 7 #4 formula untraced).

## Ran / could not run
- Ran: git apply --check on both patches; the checker with the repo venv python (-I -B -X utf8): all PASS.
- Could NOT run: .NET Travel.Checks (patch not applied to a tree; not attempted), any client or server.

## What must exist first
1. Ref patch merged and Travel.Checks re-run on main (Codex counts 30/30, 32/32 were on old copies). 2. Host switch wired. 3. OPEN live: value of ctx.Territory at aethernet use in all states (opening, duty, after zone line); a stale value would wrongly refuse a legal jump, so keep the switch off until measured. 4. Live: Teleport action unlock (client answers CT 204 without it, docs section 7), client fee display vs teleport-fee-v1.

## Top open item
Measure ctx.Territory at aethernet use in a live session before enabling OF_AETHERNET_VALIDATE_SOURCE.
