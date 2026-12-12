# HOOKS for the integrator (xdef-hw-4). The patch edits no existing file; each line below is a manual one-line hook.

1. Order: `git apply work/e27/lanes/blk-npcs-hw/0001-e27-blk-npcs-hw.patch` first, then `git apply work/e27/lanes/xdef-hw-4/0001-e28-xdef-hw-4.patch`.
2. Verify: `python -I -B -X utf8 data/original-client/quests/e28-xdef-hw-4/check.py <repo root>` (0 problems) and `python -I -B -X utf8 data/original-client/quests/e28-xdef-hw-4/test_check.py <repo root>`.
3. Enable a quest: for each `<id>.json` with `definition.complete == true` and `closedCapabilities == []` (67778, 67891), build its playable.json entry from `steps`/`issuer`/`receiver` (shape of work/e25c/tools/build_playable_e25c.py plan()) and copy `scenes/<id>.json` to `data/original-client/quests/scenes/<id>.json`; quests need `OF_SCENES_NEW=1`.
4. Widen: a quest whose only open items are scene-pin-open can be enabled once its listed (sequence, actor) pairs are pinned by one client observation; edit `confidence` in `scenes/<id>.json` and re-run check.py.
5. 67886/67891 also exist in the x-hw-4 patch: pick one source per quest as the playable entry (neither supersedes the other; this lane registers nothing and its files are inert).
6. Territories in `register.json territories[]` marked `served: null` need a served-index.json entry before any quest using them can run.
