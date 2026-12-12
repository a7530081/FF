# REVIEW xdef-ew-2 (read-only review, nothing run besides git apply --check and local extraction of the patch to scratch)
Verdict: integrate (after blk-npcs-ew, as HOOKS.md says).
- Applies: git apply --check OK from repo root. 81 new files, all `new file mode`, all under data/original-client/quests/e28-xdef-ew-2/. No modified existing files.
- Inert: no code reads the files; register flags registered/enabled/live false; scene maps are copied only by a later consumer step.
- No absolute user paths, drive letters or user names found in the patch.
- Spot-checked against data/story/msq/chain.json: all 39 quests, name, level, previous chain, issuer id+name, receiver id+name match (0 mismatches). All 240 ENpc step placements have status ok and their instanceId appears in blk-npcs-ew.patch. 166 distinct ENpc ids carry consistent names. Potency/recast/unlock-level checks do not apply to a quest-data lane.
- Open items recomputed from definitions: 543 total (501 scene-pin-open, 23 kill-name-open, 10 kill-target-open, 5 step-completion-open, 3 kill-placement-open, 1 quest-battle-data); only 69937 and 69965 have 0 open. Matches STATUS exactly.
- Honesty: order-dp scenes are labelled candidate only, INFERRED/"never played" labels present; nothing invented found; ambiguous BNpcName kills left open with candidates. STATUS says nothing was run in client.
- Tests: test_check.py plain asserts, clean tree passes and 16 planted mutations must each return rc 1 (I did not execute them).
- Caveat: 37 of 39 quests are not offerable until the 543 items are resolved; the integrator must not enable them from this data alone.
