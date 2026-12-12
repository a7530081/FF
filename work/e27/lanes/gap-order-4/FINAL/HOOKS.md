# HOOKS gap-order-4 (2026-12-12, HEAD 875044fd)
The patch is new-file-only data under `data/original-client/quests/e27-gap-order-4/`. No loader reads it.
Hooks only if the integrator later merges the bindings:
- H1. `scenes/<id>.json` in this lane are full replacements for `data/original-client/quests/scenes/<id>.json`. Carry `e27gap4.changes` into the OVERRIDES of `work/lane-scenes/build_scenes.py`, otherwise the next regeneration restores the order-dp heads.
- H2 (also in the READY verdict). The changed rows are labelled `order-exact`, which ranks 2 and passes the e25d order gate (`build_playable_e25d.py` RANK). The basis is static (INFERRED / equivalence). Keep these quests closed on capability gates; promote nothing to `playable.json` before a live pass.
- H3. Overlap with other lanes on the same quest id (one lane registers a quest id): 65665 and 65888 with gap-data-3, 65697 with gap-data-2. Bindings differ, see READY.md. Choose one per quest; do not take both.
- H4. 65665 seq 3, 65697 seq 2 and 65888 seq 4 trim a structure-pinned chain (chain-trim). If the live check shows the old chain, revert those three rows.
