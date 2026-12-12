# xdef-dt-2 REVIEW (read-only, 2026-12-13)
Verdict: integrate (after blk-npcs-dt patch; no fixes required).

- Applies: `git apply --check` OK at repo root. 87 files, all `--- /dev/null`, all under data/original-client/quests/e28-xdef-dt-2/ (no edits to existing files).
- Inert: register.json registered/enabled/live = false; HOOKS.md says nothing loads the folder.
- Paths: no user-profile paths. Only absolute path is the default read-only TC sheet folder `D:/Download/FINAL FANTASY XIV TC/...` in check.py/builder (env-overridable); minor.
- Sheet spot-checks (independent EXD/ index reads, not via check.py): all 42 name/level/previous/issuer id+name+Level row match data/story/quests-index.json (0 diffs); all 346 NPC refs match ENpcResident names (0 diffs); all 346 Level-row positions match Level sheets within 0.01 (0 diffs); BNpcName 13519/13515/13516/13518 names match; CFC 829/831/982/983/998 names match. Potency/recast/unlock levels: not applicable (quest data).
- Web: STATUS states none used; community kill candidates (13515/13516/13518) are labelled unbound reference only. Nothing invented: unknowns recorded as exact open items (123).
- Tests: test_check.py runs real data plus in-memory mutations, each must be reported (name, level, previous, level rows, npc table, kill names, pinning, etc.); asserts something real. Not executed here (no suites).
- STATUS honest: says engineering data only, nothing played, 8 complete / 34 open, gates (14 unserved territories, 3 quest-battle-data) listed.
- Caveat: npcTable presence claims assume blk-npcs-dt patch merged first (stated in HOOKS.md). xdef-dt-1/dt-3 still use the old EObj rule (noted in READY.md).
