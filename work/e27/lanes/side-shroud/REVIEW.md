# Review side-shroud (read-only, 2026-12-12)
Verdict: integrate.
- git apply --check OK; 134 new files, all under data/original-client/quests/e27-side-shroud/ (incl. tools/); nothing else touched.
- Inert: register.json 24 quests all registerNow:false, 102 blocked with codes, alreadyPlayable [65575]; no loader reads the folder (per STATUS, not re-grepped).
- No user paths/private data; only read-only TC install paths (D:/Download/FINAL FANTASY XIV TC...) in tools. No network code; one subprocess runs the lane's own generator.
- Names: all 127 quest names equal data/story/quests/quests/<id>.json (0 mismatches); 15 sampled also matched the quests-index; levels/rewards consistent. Enemy BNpcName not independently rechecked (STATUS claims 0 mismatches).
- Checker has real ok() assertions plus a mutation selftest (9/9 claimed); I did not run it. STATUS is honest (nothing played, kill bindings 0/95 open).
- Minor: three ids overlap other lanes (66236, 67096, 66925); merge only one definition per quest.
