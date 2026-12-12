# xdef-shb-2 hooks (integrator)
1. `git apply work/e27/lanes/blk-npcs-shb/blk-npcs-shb.patch` (or its `-no-overlap` variant when blk-npcs-ew is merged; definitions only need NPC tables 813 815 816 817 819 844 859 823, ew's are supersets)
2. `git apply work/e27/lanes/xdef-shb-2/0001-e28-xdef-shb-2.patch` (81 new files under data/original-client/quests/e28-xdef-shb-2/; inert, nothing loads that folder)
3. `python -I -B -X utf8 data/original-client/quests/e28-xdef-shb-2/check.py .` then `.../test_check.py .` (exit 0 expected; add `--npcs <root>` only when the NPC patch is not merged yet)
No edits to existing files. register.json stays registered/enabled/live = false; registering is a separate integrator step after scene pins are measured and the territories are served.
