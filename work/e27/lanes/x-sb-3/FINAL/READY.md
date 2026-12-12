# x-sb-3 READY

**Verdict: ready-data-only.** Slice 3 inventory (41 quests, stations 83-123, 68052 .. 68498): 9 inert definitions in the playable.json entry shape plus scene maps, 32 OPEN with exact blockers. `register.json` entries are all `enabled:false` with non-empty `blockedBy`. Nothing is registrable now (blockedBy empty for 0).

**Version chosen:** ours (no work/codex/takeover2/x-sb-3). Codex's work/codex/sb-base proposals/sb-definitions.json covers the same ids in another folder and schema with every quest enabled:false; it is a clue only and no value was taken from it (the lane STATUS records that no file collides).

**Fixes applied (REVIEW nit 1):** each of the 9 definition files now carries an explicit `"enabled": false` (top-level key right after `"lane"` inside the `e27` object, so the playable.json entry shape is untouched). REVIEW nit 2 (checker non-zero exit on failure): already true, `check_x_sb_3.py` ends with `sys.exit(0 if ok else 1)`; its failures print `FAIL <kind> <detail>` rather than assert, which is equivalent.

**Files FINAL/x-sb-3.patch adds (22 new, 0 modified; `git apply --check` OK at HEAD 1ae7ebde), all under data/original-client/quests/e27-x-sb-3/:** definitions 68053 68054 68055 68057 68059 68067 68075 68077 68081 .json; scenes/<same ids>.json (9); register.json, inventory.json, build_x_sb_3.py, check_x_sb_3.py.

**Hooks the integrator must add:** none while blocked. After blockers are lifted (not done here): append the quest object to playable.json `quests`, copy `scenes/<id>.json` to `quests/scenes/<id>.json`, set `sceneMapFile`, add the cutscene scenes where STATUS section 3 says (68055 uses `cutscene`; others use no capability). **Switch:** none.

**Playable after integration: 0 now.** The 9 definitions are blocked by: (a) territory NPC data missing (21 of the 22 territories used have no data/original-client/npcs/<T>.json; only 129 is served; e.g. 622 太陽神草原 for 68053 飛燕/其日娜), (b) level 66-70 versus the E25-D gate MAX_LEVEL 50 and the front's level refusal and quest-exp.json covering 1..60, (c) the slice's first quest 68052 has an untyped step, so no predecessor chain exists in playable; kill steps of the OPEN quests keep the 'no BNpcName' blocker. The other 32 need closed capabilities, unserved territory, or hand-over answer carrier (68482, 68088 not defined). Once blockers are gone each quest needs live client measurement (scene dispatch is INFERRED: heads are `structure` or `join`, no `order-dp`).

**Checks run (patch applied for real into an empty scratch git dir; E27_ROOT=D:/Download/remake, E27_DIR=scratch lane, read-only on the repo):**
- `check_x_sb_3.py`: `checked: slice 41 quests, 9 definitions, 32 open, 21 unserved territories; failures 0`, exit 0 (before and after the `enabled` edit).
- `check_x_sb_3.py --selftest`: 9 planted mistakes caught.
- Own spot-check: 137 distinct CJK names in the lane (quest, issuer/receiver/target ENpc, items, duties) looked up verbatim in the installed TC exd sheets: 0 not found; 10 random samples ok. Reviewer additionally matched all 41 inventory quest names and levels to the Quest sheet.
- Files have no CR, no user-profile paths, no network or process code (reviewer + own grep of the scratch copy).
**Conflicts with other lanes:** no definition id appears in another lane's patch (x-sb-1: 13 drafts, x-sb-2: 7, x-sb-4: 17; all disjoint, computed from the patches). One station overlap at inventory level only: **68498 冒險邀請 (position 123)** is the last quest of this slice and the first of x-sb-4 (divmod vs ceil slice rule); it is OPEN (not defined) in both, so nothing collides in files; the integrator should list it once, under x-sb-4 (default, per WAVE summary). Territories 635/612/628 also block x-sb-1 drafts.
