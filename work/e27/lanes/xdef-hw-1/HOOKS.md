# HOOKS xdef-hw-1 (data only, no code hook)

Order matters. All commands from the repo root. `PY=work/original-client-study/venv/Scripts/python.exe`

1. Prerequisite (NPC tables 397 401 419 433 ...): `git apply work/e27/lanes/blk-npcs-hw/0001-e27-blk-npcs-hw.patch`
2. This lane: `git apply work/e27/lanes/xdef-hw-1/0001-e28-xdef-hw-1.patch`
3. Check (expect `0 problems`): `$PY -I -B -X utf8 data/original-client/quests/e28-xdef-hw-1/check.py`
4. Tests (expect `0 failures`): `$PY -I -B -X utf8 data/original-client/quests/e28-xdef-hw-1/test_check.py`
5. Without step 1 check.py reports about 400 npcTable/territory mismatches (measured: 410) (the definitions state which NPC rows the blk-npcs-hw tables hold). Before step 1 run it as `check.py . --npcs <scratch dir holding the applied blk-npcs-hw patch>`.
6. Do NOT also apply work/e27/lanes/x-hw-1 (its 67136 entry and scene map are superseded by `67136.json` + `scenes/67136.json` here).
7. Consumer hook (none exists today; nothing reads `data/original-client/quests/e28-xdef-hw-1`): when a quest of this folder is registered, copy `scenes/<id>.json` to `data/original-client/quests/scenes/<id>.json` (schema `original-client-quest-scenes/1`, same shape as the installed maps) and build its playable.json entry from `<id>.json` (`steps[]`, `issuer`, `receiver`, `capabilities`, `sceneDispatch`); `definition.open == []` and `playGates` empty are the gates to look at.
