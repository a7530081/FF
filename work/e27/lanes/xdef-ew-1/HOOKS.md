# HOOKS xdef-ew-1 (data only, no code hook)

Repo root, `PY=work/original-client-study/venv/Scripts/python.exe`. Order matters.
1. `git apply work/e27/lanes/blk-npcs-ew/blk-npcs-ew.patch` (NPC tables of 65 territories; the definitions' npcTable claims need it).
2. `git apply work/e27/lanes/xdef-ew-1/0001-e28-xdef-ew-1.patch` (81 new files, sha256 prefix d6482dfc7effd471 under data/original-client/quests/e28-xdef-ew-1/).
3. `$PY -I -B -X utf8 data/original-client/quests/e28-xdef-ew-1/check.py` expect `errors 0`; `... test_check.py` expect `test_check: all passed`.
4. Without step 1 check.py reports npcTable/territory mismatches; run it before step 1 with `--npc-root <scratch dir holding the applied blk-npcs-ew patch>`.
5. Consumer hook (none exists; nothing reads the folder): to register a quest copy `scenes/<id>.json` to `data/original-client/quests/scenes/<id>.json` (schema original-client-quest-scenes/1) and build its playable.json entry from `<id>.json`; gates: `definition.open == []` and `definition.gates`/closedCapabilities.
6. Do NOT also merge work/e27/lanes/x-ew-1 as authority: its drafts and inventory cover the same ids (different folder, no file collision; superseded).
