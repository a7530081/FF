# xdef-sb-2 hooks (integrator)
1. `git apply work/e27/lanes/blk-npcs-sb/blk-npcs-sb.patch` (NPC tables 613/614/622/681/1143 etc.; definitions assume it)
2. `git apply work/e27/lanes/xdef-sb-2/0001-e28-xdef-sb-2.patch` (85 new files under data/original-client/quests/e28-xdef-sb-2/; inert, nothing loads that folder)
3. `python -I -B -X utf8 data/original-client/quests/e28-xdef-sb-2/check.py <repo root>` (+ test_check.py); exit 0 expected.
No edits to existing files. Registering (register.json registered/enabled stay false) is the integrator's separate step after scene pins are measured.
