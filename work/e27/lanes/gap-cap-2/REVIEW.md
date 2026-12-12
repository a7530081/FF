# Review gap-cap-2 (read-only)

Verdict: integrate.

- git apply --check rc 0; 18 new files, all under data/original-client/quests/e27-gap-cap-2/; none is read by a loader (registrable false, closed).
- Applied to a scratch repo: checker 389 pass / 0 fail against the installed TC sheets, covering quest names, NPC names and placements, kill BNpcName, scene ids for 16 quests; selftest mutations run.
- Only absolute paths are the game install and sheet locations (provenance strings); no user home paths or private data.
- Inferred kill-name pairings are marked OPEN, not asserted. STATUS.md matches the measured counts.
- Note: the file is named gap_cap_2.py inside the data folder; fine while inert, but a test/tool location may suit it better.
