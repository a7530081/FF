# HOOKS (enc-arr-d3)

Nothing in the patch edits an existing file. All five encounter files are inert (`registered:false`, `enabled:false`); no code reads them.

Integrator hooks (one line each, only when a consumer exists):
1. Loader: read `data/original-client/encounters/e28-arr-d3/cfc-<cfc>.json` next to `data/original-client/duties/cfc-<cfc>.json`; use `bosses[].abilities[]` (actionId + `sheet`) and `bosses[].adaptedScript.entries[]` as the 改編 fallback cooldown list, `bosses[].hp.fallback.maxHp` while `hp.value` is null, `trash.packs[]` for pack grouping (members already carry instanceId/position/level; legacy packs match the ambient ids the loader spawns).
2. Register boss-down only through the duty lanes' bindings (duty-1..3, blk-duty-bosses); this lane sets no clear trigger.
3. Checker: add `python -I -B -X utf8 tools/e28/enc_arr_d3/check_enc_arr_d3.py --selftest` to the suite list (read-only, about 1 s). Rebuild with `tools/e28/enc_arr_d3/build_enc_arr_d3.py` only if the pack zip, sheets or spawn encounters change.
