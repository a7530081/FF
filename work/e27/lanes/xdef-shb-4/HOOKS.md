# HOOKS xdef-shb-4

Nothing reads `data/original-client/quests/e28-xdef-shb-4` (no hook is required for the files to be inert; registered/enabled/live = false everywhere).

1. Prerequisite NPC tables (the definitions assume them merged; `npcTable` claims are re-derived by check.py):
   `git apply work/e27/lanes/blk-npcs-ew/blk-npcs-ew.patch && git apply work/e27/lanes/blk-npcs-shb/blk-npcs-shb-no-overlap.patch && git apply work/e27/lanes/blk-npcs-hw/0001-e27-blk-npcs-hw.patch` (399, 402, 419, 463 come from blk-npcs-hw).
2. This lane: `git apply work/e27/lanes/xdef-shb-4/0001-e28-xdef-shb-4.patch`
3. Check: `python -I -B -X utf8 data/original-client/quests/e28-xdef-shb-4/check.py .` (add `--npcs <dir>` if the NPC patches are applied in scratch only); mutation tests: `.../test_check.py .` (same flags).
4. Regenerate (lane folder, not in the patch): `python -I -B -X utf8 work/e27/lanes/xdef-shb-4/build_xdef_shb_4.py <repo> <stage outside repo> <npc overlay root>` then `make_patch.py <stage> <patch>`.
5. To play a quest an integrator converts a definition to the definitions-e25d schema (not done here); only 69546, 69549, 69550 have no closed capability and no unserved territory (see STATUS.md).
