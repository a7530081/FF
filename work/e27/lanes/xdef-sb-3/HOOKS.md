# xdef-sb-3 hooks (integrator)
1. `git apply work/e27/lanes/blk-npcs-sb/blk-npcs-sb.patch` FIRST (NPC/EObj tables for 612 614 620 621 622 628 635 639 and the other Stormblood territories; the definitions' `npcTable` claims assume it).
2. Optional, only so that the referenced paths exist: the c5-sb-duties FINAL patch (data/original-client/duties/e27-sb/cfc-*.json named by `dutyRef.file`).
3. `git apply work/e27/lanes/xdef-sb-3/0001-e28-xdef-sb-3.patch` (85 new files under data/original-client/quests/e28-xdef-sb-3/; inert: nothing reads that folder, register `registered/enabled/live` are false).
4. `work/original-client-study/venv/Scripts/python.exe -I -B -X utf8 data/original-client/quests/e28-xdef-sb-3/check.py . [--npcs <root holding the blk-npcs-sb tables>]` expect `0 problems`; `test_check.py` the same arguments expect `0 failures`. Without the blk-npcs-sb patch applied in the tree, pass `--npcs`.
5. 68498 is also defined by xdef-sb-4 (folder e28-xdef-sb-4, identical facts): keep one copy.
No existing file is edited; no code hook, no switch.
