# REVIEW xdef-ew-3 (read-only review; nothing run except git apply --check and data comparison)
Verdict: integrate (after blk-npcs-ew is applied first, as HOOKS.md states).
- Applies: `git apply --check` OK at main tree; sha256 matches READY.md (b9ddb7c2...).
- New files only: 81 diffs, 81 "new file mode", all under data/original-client/quests/e28-xdef-ew-3/. No existing path touched.
- Inert: register.json has registered/enabled/live false; check.py errors if any is true. No code reads the files.
- Paths: grep for drive letters / user name in the patch found no absolute user paths.
- Spot check vs data/story/msq/chain.json (client-sheet derived), all 39 definitions: name, level, issuer id, receiver id, previous quests all match (0 mismatches). Ids span 69971..70070 as stated. Not checked: job-skill potency/recast data (not applicable, this is a quest-data lane); BNpcName and Level rows were not re-derived from raw sheets.
- Web: STATUS says no web search used; every datum local. Nothing web-informed to label.
- Invented: no. The 8 unknown kill names and 5 other gaps are left as open[] items, not guessed; scene order-dp interactions are candidates only, order-exact pins are labelled INFERRED.
- Tests: test_check.py asserts clean tree rc==0 and each planted mutation rc==1 (plain asserts). Not executed by me.
- STATUS honest: states engineering data only, nothing played, 386 open items, 3 of 39 definition-complete. Counts consistent with READY.md.
- Caveats: 70062 unreachable until duty/QB 70000 exists; NPC placement claims verifiable only with blk-npcs-ew applied.
