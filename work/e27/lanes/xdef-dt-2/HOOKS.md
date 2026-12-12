# xdef-dt-2 hooks (integrator)
1. `git apply work/e27/lanes/blk-npcs-dt/blk-npcs-dt.patch` (NPC tables for the 36 Dawntrail territories; definitions need 1170 1171 1185 1186 1189 1190 1191 1194 1198 1207 1219 + their copies; the overlay assumption is stated in register.json `npcOverlay`)
2. `git apply work/e27/lanes/xdef-dt-2/0001-e28-xdef-dt-2.patch` (87 new files under data/original-client/quests/e28-xdef-dt-2/; inert, nothing loads that folder)
3. `python -I -B -X utf8 data/original-client/quests/e28-xdef-dt-2/check.py .` then `python -I -B -X utf8 data/original-client/quests/e28-xdef-dt-2/test_check.py .` (exit 0 expected; add `--npcs <root>` only when the NPC patch is not merged yet)
No edits to existing files. register.json stays registered/enabled/live = false; registering is a separate integrator step after the scene pins are measured and the territories are served.
