# READY xdef-ew-3
Verdict: data READY to apply (inert, engineering data only; nothing played). 39/39 quests of 曉月 slice 3 (positions 79-117, 69971..70070) defined; 3 definitionComplete (70062, 70064, 70070), 36 carry exact open items (386 total, STATUS.md).
Switch: none (registered/enabled/live false). Patch work/e27/lanes/xdef-ew-3/0001-e28-xdef-ew-3.patch sha256 b9ddb7c2b9dfe860895ba4bc2ca506b5ae4b3c5a7ff4ec31be48303098d2e7b2: 81 new files under data/original-client/quests/e28-xdef-ew-3/ (39 definitions, 39 scene maps, register.json, check.py, test_check.py). `git apply --check` OK at the main tree.
Depends on: work/e27/lanes/blk-npcs-ew/blk-npcs-ew.patch applied first (all 239 ENpc step-target placements resolve only against its tables for 23 of the 25 territories).
Unblocks: authoring of EW slice 3 for the integrator (steps, NPC placements, scenes, items, capabilities, kill/BNpcName status, duty/QB ids).
Conflicts: none by path or quest id. Supersedes (does not delete) the x-ew-3 inventory/drafts under e27-x-ew-3; both can coexist. Duty ownership (CFC 787 786 790 792 796, 70065 duty) stays with c5-ew-duties; this lane references ids only.
