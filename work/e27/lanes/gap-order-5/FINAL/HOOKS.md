# HOOKS gap-order-5 (2026-12-12, HEAD 875044fd)
The patch is new-file-only data under `data/original-client/quests/e27-gap-order-5/`. No loader reads it.
- H1. New confidence label `e27-static-pin` is unknown to `scene_flow.py` line 94 / `station_flow.py` line 359 (`rank.get(label, 0)` = 0). If the pins are ever merged, map it to rank 1 (order-dp level) until a live pass; promote to order-exact rank only after the measurement.
- H2. `scenes/<id>.json` are replacements for the shared scene maps of 65771, 65960, 66064. 66064 changes 22 of 29 pinned heads compared with the old DP head; regenerate through `work/lane-scenes/build_scenes.py` OVERRIDES, not by hand.
- H3. The solver and builder scripts (`solve_order.py`, `build_lane.py`, `validate_loo.py`, `make_patch.py`) stay in the lane folder and are not in the patch; the patch carries data and `check_gap_order5.py` only.
