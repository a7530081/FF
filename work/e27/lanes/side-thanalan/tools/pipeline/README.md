# Scratch pipeline (reproduction notes)

All copies are patched variants of existing repo tools; the originals are untouched. Run everything with
`work/original-client-study/venv/Scripts/python.exe -I -B -X utf8`, in a scratch directory OUTSIDE the repo (call it $W). Paths inside the copies are
absolute (`D:/Download/remake`, `$W`): edit the `C:/Users/.../scratchpad/st` literals to your scratch directory first.

1. `scope_probe.py` (run from the repo root): selection -> `$W/ids.json` (204 ids).
2. `quest-data/run_side_records.py` (copy of work/quest-data with PROJECT/OUT absolute): `build_quest_steps.build_record()` for each id -> `$W/records-side.json`.
3. `lane-scenes/build_scenes.py` (copy of work/lane-scenes; scene_mapper RECORDS -> records-side.json, PLAYABLE_PATH absolute): scene maps -> `$W/ls/changed/data/original-client/quests/scenes/`.
4. `builder/build_playable_side.py <out>` with env `E25C_SCENES=$W/ls/changed/data/original-client/quests/scenes` (copy of work/e25d/tools/build_playable_e25d.py).
   Patches against the original (all sed one-liners): ROOT absolute; `records` read from records-side.json; path gate accepts group "side:"; `index.get(qid)` instead of
   `index[qid]` (these quests are not in index-quests.json); held-counter loop skips quests not in records; R0 retention disabled (`before["quests"] = []`);
   `bind_seagrot_result()` replaced by `pass` (not in scope).
5. `../assemble.py --scratch $W --stage $W/stage`, then `check_side_thanalan.py`, `../test_mutations.py`, `../make_patch.py`.
