# READY: enc-arr-d1

Verdict: ready-data-only. Inert (`registered=false`, `enabled=false`, `finalDeathBinding=null`); nothing reads the folder.

Switch: hook 1 in HOOKS.md (`E28_ENC_ARR_D1=1`, chosen here, not existing).

Unblocks: per-encounter trash packs, boss ability lists with sheet cast times/ranges, Ifrit's cactbot timeline, add bindings (Madison, Denn, Galvanth, Ifrit nails) and credit-vs-helper bases for the four ARR early duties and the Ifrit story trial.

Conflicts: none with the lanes duty-1..3 / blk-duty-bosses (they hold bosses in `duties/cfc-N.json`; this lane copies the same names and bases and checks them against the sheets). The spawn dataset's ambient points are referenced by instance id; do not spawn both. Dungeon boss HP is mostly OPEN, and mid/final bosses run the 改編 fallback rotation until a live session supplies real timelines.
