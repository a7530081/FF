# HOOKS xdef-dt-1 (data only, no code hook)

Order matters. From the repo root. `PY=work/original-client-study/venv/Scripts/python.exe`

1. Prerequisite (NPC tables for 36 Dawntrail territories): `git apply work/e27/lanes/blk-npcs-dt/blk-npcs-dt.patch`. 962.json and 987.json of that patch supersede the level-only files of work/lane-world-data (do not merge both).
2. This lane: `git apply work/e27/lanes/xdef-dt-1/0001-e28-xdef-dt-1.patch` (87 NEW files under data/original-client/quests/e28-xdef-dt-1/, 0 deletions).
3. Check (expect `0 problems`): `$PY -I -B -X utf8 data/original-client/quests/e28-xdef-dt-1/check.py`
4. Tests (expect `0 failures`): `$PY -I -B -X utf8 data/original-client/quests/e28-xdef-dt-1/test_check.py`
5. Before step 1 run both as `... check.py . --npcs <scratch dir holding the applied blk-npcs-dt patch>` (without the overlay check.py reports 1078 npcTable/territory mismatches, measured).
6. Consumer hook (none exists today; nothing reads data/original-client/quests/e28-xdef-dt-1): when a quest of this folder is registered, copy `scenes/<id>.json` to `data/original-client/quests/scenes/<id>.json` (schema `original-client-quest-scenes/1`) and build its playable.json entry from `<id>.json` (`steps[]`, `issuer`, `receiver`, `capabilities`, `sceneDispatch`); `definition.open == []` and empty `playGates` are the gates to look at.
7. data/original-client/quests/e27-x-dt-1 (lane x-dt-1 inventory + 10 drafts) is a different folder; the ten drafts are superseded by `<id>.json` here. Both can be merged side by side.
8. Regenerate (lane folder, not in the patch): `derive.py` (re-derives builder/checker/tests from the xdef-shb-1 files plus dt-1 passes), `build_xdef_dt_1.py <repo> <stage outside repo> <npc overlay root>`, `make_patch.py <stage> <patch out>`.
