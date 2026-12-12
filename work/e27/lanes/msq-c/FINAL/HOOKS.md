# msq-c integrator hooks (merge 66426 and 66058 now; hold 65614)

1. Append `e27-c/66426.json` and `e27-c/66058.json` to playable.json `quests` and set `order`.
   - Do not append `e27-c/65614.json` yet (see 5).
   - The `e27c` key is unread and may be dropped if the list schema forbids extra keys.
2. Copy `e27-c/scenes/66426.json` and `e27-c/scenes/66058.json` over `quests/scenes/<id>.json`, then set `sceneMapFile` to `scenes/<id>.json`. SceneDocs reads only `quests/scenes/<id>.json`.
3. Carry each quest's `e27c.changes` into the OVERRIDES of `work/lane-scenes/build_scenes.py`. Otherwise the next regeneration restores the order-dp heads.
4. Rebuild `scene-flags.json` with its builder. `test_scene_flag_table.py` needs rows for 66058 scenes 4 and 5 (and for 65614 scene 7 once it is merged). The REFERENCE value 0xC01 is unconfirmed (live M1).
5. **65614 is held** because of a cross-lane conflict.
   - `e27-msq2x-24-25/register.json` lists it in `open[]` as kind scene-dispatch. c5-arr-post makes msq2x-24-25 the owner of stations 180-205 and records 先留.
   - Both checkers raise an error if 65614 is in playable.json (`OPEN quest 65614 is in playable.json`, `quest 65614 is in playable.json but its lane says ...`).
   - To merge it later, first measure the live client status after 65614 scene 6 "No" (CancelEventScene): the front ignores non-zero 0x32/0x33 returns and plays scene 7 on status 0. If the status is non-zero, remove 65614 from msq2x-24-25 `open[]`, update c5-arr-post `stations.json` laneStatus, then do steps 1-4 for 65614.
6. Update `scenes/index.json` and `playable-blocked-e25d.json`.
   - side-thanalan lists 66058 as `defined-e25d-not-listed`, and that becomes stale after this merge.
7. Re-run after the merge, with E27C_DIR set when the tools run outside the repo:
   - `E27C_ROOT=<repo> E27C_DIR=<repo>/data/original-client/quests/e27-c python -I -B -X utf8 tools/quest-e27c/check_e27c.py <e27-c dir>`
   - the same environment with `tools/quest-e27c/test_e27c.py`
   - Neither tool has a merged mode, so after the merge they fail on purpose. Run both before the merge, against the patch as it applies.
   - check_e27c.py line 247 reports `<id>: already in playable.json` for each merged quest, and the checker exits non-zero.
   - test_e27c.py line 132, `inert: none of the 3 is in playable.json`, fails.
   - The rest of test_e27c builds its own merged temp copy from the HEAD playable.json. If 66426 and 66058 are already in it, those tests add them a second time.
   - After the merge, a `--merged` mode is needed: drop the line 247 assertion for registered ids, and invert or skip test line 132. Otherwise retire these two tools.
8. Switches for play: `OF_SCENES_NEW=1`. The `cutscene` capability (SceneRun path) is needed for 66058 and 65614. No hand-over is involved.
