# sys-housing lane STATUS

NOT queued for integration. Default-off (OF_HOUSING), inert, new files only; no shared list edited.

## Deliverable
- housing.patch (git apply --check from repo root: OK, run). Adds under tools/systems_pack/housing/: housing_rules.py (single-owner Estate, every method raises PermissionError unless OF_HOUSING=1), test_housing_rules.py (synthetic fixtures), register.json (integrator merge; queued_for_integration=false, requires_first list), ENTRY-SPEC.md (hooks, packets, switch, tests, live questions).
- Source: work/codex/systems/housing/rules.patch (relocated from repo root housing.py, as systems-wiring.md:24 advised, gated by switch). Layered Codex packs (estate-services, lottery, combined-estate, storage, round25-*) NOT reproduced.

## Evidence
- MEASURED: systems-wiring.md:12,19-24 (no host/front entry, no persistence, zones not loaded); packet docs inventory-packets.md:246 and travel-packets.md:72 (housing opcodes unnamed/undecoded); Codex spec.md/README (static sheet counts, quoted not re-measured).
- INFERRED: trusted-host contract, same-transaction persistence, host service name.
- OPEN: all opcodes/offsets, housing zone loading, enter/exit house handoff, bounds, furniture caps, prices, lottery-wait behaviour, persistence.

## Ran
- test_housing_rules.py with scratch copy via project venv python -I -B -X utf8: PASS. git apply --check on the lane patch.
## Could not run
- Anything with .NET, the front, the client, real catalog (out/catalog.json not copied; 116K, tests use fixtures), Codex verify.py layers.

## Must exist first
1. Housing-area territory loading + client-verified enter/exit warp reply; 2. persistence slot (Career/SaveStore) with inventory in one transaction; 3. decoded place/retrieve packets; 4. trusted plot/identity source. Live questions: see ENTRY-SPEC.md.
