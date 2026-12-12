# Review x-dt-3 (read-only)
Verdict: integrate.
- git apply --check OK; 18 new files, all under data/original-client/quests/e27-x-dt-3/; nothing existing touched.
- Inert: register registered/enabled/live false, drafts enabled false; 0 registered, 12 drafts.
- Names: patch inventory vs TC sheets via the lane's derive(): 41 quest names + 82 issuer/receiver NPC names = 123 compared, 0 mismatches. Territory claim (no npcs/1186,1170,1200.json) confirmed.
- No private paths beyond a doc-comment reference to the TC install folder in build script (read-only, not a user path); subprocess is only git; no network.
- Checker asserts real things (8 planted mistakes). Not re-run (no suites rule).
- STATUS.md honest: all 41 OPEN, no client claims.
- Minor note: build script imports subprocess for git read only; selftest not re-run here.
