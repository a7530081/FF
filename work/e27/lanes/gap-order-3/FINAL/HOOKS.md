# HOOKS gap-order-3 (2026-12-12, HEAD 875044fd)
The patch is new-file-only data under `data/original-client/quests/e27-gap-order-3/`. No loader reads it, so no hook is needed to merge it.
Hooks only if the integrator later copies the pins into the shared scene map or `playable.json`:
- H1. New confidence labels `speaker-pair` and `interval` are unknown to `work/original-client-run/scene_flow.py` line 94 and `station_flow.py` line 359 (`rank.get(label, 0)`), so they rank 0. Map them to rank 1 (same as order-dp) until a live pass; do not give them rank 2.
- H2. `67255` is deferred to this lane by gap-cap-4 (`gap-cap-4/FINAL/register.json` deferred[]): register 67255 only from this lane's file.
- H0. 66572 is a retired quest version (out-of-scope, successor 70057): never register it.
- H3. 65887 has a conflict finding (scene 4 vs the corpse rows); do not change a scene number before the live check in `register.json` -> quests[65887].liveMeasurement.
