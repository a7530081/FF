# Housing entry spec (rules side) - default off, not queued

Labels: MEASURED (file:line / sheet row), INFERRED, OPEN.

## Source pack
work/codex/systems/housing (Codex, static only): rules.patch, spec.md, live-checklist.md, out/catalog.json
(HousingFurniture 1,609 non-zero rows, HousingYardObject 351; MEASURED-static per Codex spec.md, not re-measured here).
Layers: estate-services, lottery, combined-estate, storage-evidence, round25-prices/transition/staff, removal-warnings, staff-shops.
Only the base layer is reproduced here; layered rules need their own lanes after the preconditions below.

## Hooks the host/front would need (none exist; MEASURED by work/e26/plan/systems-wiring.md pack 1: no caller, no persistence, no wire)
1. Territory: housing-area zones 339/340/341/641/979 loaded as playable territories (OPEN, systems-wiring.md:21).
2. Scene scripts warp_warphousingenterhouse / warp_warphousingexithouse (data/story/scenes/system, line 1): front must recognise the accept event and answer; region handoff, plot marker, bounds, furniture cap and success reply are OPEN (Codex spec.md).
3. Host service `HousingHost.Claim/Travel/Place/Retrieve` (name INFERRED/proposed) wrapping Estate: caller identity, vacant plot set, inventory and geometry predicate come from trusted server state, never from packet fields.
4. Persistence: Estate (owner, plot, location, furnishings token -> area,item,xyz+heading) written in the same transaction as the inventory change (INFERRED, Codex spec.md).
5. Inventory: place decrements, retrieve increments, via the existing inventory path (docs/original-client-inventory-packets.md).

## Packets (what our docs know)
- docs/original-client-inventory-packets.md:246: opcodes 0x170..0x194 cover "retainer, market, gearset, armoury and housing code paths", not named, outside Stage 1 (MEASURED text). No housing packet is decoded.
- docs/original-client-travel-packets.md:72: 203/207/210/211 "friend estate / other", not needed for minimum travel (MEASURED text).
- Request/reply opcodes, offsets, widths, timing for enter/place/retrieve: OPEN. No front patch is proposed.

## Switch
OF_HOUSING=1 (default unset = every Estate method raises PermissionError). Proposed name from systems-wiring.md:22.

## Tests
tools/systems_pack/housing/test_housing_rules.py (synthetic fixtures): default-off, claim, yard<->inside path, place/retrieve conservation, wrong owner/area/duplicate token/NaN/bounds rejection.

## Live-session questions (cannot be answered from code)
Per Codex live-checklist.md: real plot ID for a character; each request/reply when entering area/house/exiting; whether a single-player estate waits on lottery/visitor/FC permission fields (could hang); placement of table/yard item in legal area; retrieve then re-enter.
Single-player note: lottery, bidding, FC and visitor rules are out of scope (private single-player project).
