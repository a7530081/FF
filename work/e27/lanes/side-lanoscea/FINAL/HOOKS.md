# side-lanoscea: integrator hooks (nothing here is applied; the patch adds new files only)

The patch `side-lanoscea.patch` adds `data/original-client/quests/e27-side-lanoscea/` (definitions, `register.json`, 70 scene maps, checker, mutation test). No shipped code reads this folder, so the patch changes no behaviour until a merge below is done.

## Merge steps for the 39 `register` entries (all labels INFERRED until a client run)
1. `playable.json` (data): append each `register[].file` definition to `quests`. The definition is the `plan()` record of work/e25d/tools/build_playable_e25d.py plus an extra key `e27SideLanoscea` (drop it if a consumer is strict). Then recompute `order`, `needsTestGrant`, `prerequisitesInList` for the list (the generator's R0 tail does this).
2. Scene maps (data): copy `e27-side-lanoscea/scenes/<id>.json` to `data/original-client/quests/scenes/<id>.json` (the only place `work/original-client-run/scene_flow.py` and the E25 builders read; `sceneMapFile` in each definition names the lane path, so rewrite it to `scenes/<id>.json` while copying, or keep both).
3. Placements: the gates already passed against `data/original-client/npcs/*.json` and `npc-placements-e25d.json`; no new placement file is needed.
4. Kills: the 25 kill steps among the 39 are counted kills of names the field spawn files already place (`field_names` rule of the builder), so no event-enemy capability is needed.
5. Verify before and after: `venv python -I -B -X utf8 check_side_lanoscea.py --defs <folder> --repo-root <repo>` (pre-merge) and with `--post-merge` after step 1.

## Not hooks (decisions the owner takes)
- 31 `conditional` entries have no pipeline gate but a sheet or served-capability blocker (beast-tribe dailies, moogle deliveries, hand-over of non-event items, reward columns without a consumer). They need the system named in `blockers[].code`, not just a merge.
- Rules hooks that would unlock more of the 234 `closed` entries are listed in STATUS.md (BNpcName bindings, order-dp scenes, NPC placements).
