# Review gap-data-4 (read-only)
Verdict: integrate (optional nit below).
- git apply --check at f353b0fe: OK. 8 new files, all under data/original-client/quests/e27-gap-data-4/.
- Inert: no loader reads that folder (ClientQuests reads playable.json); status says not to add to playable.
- Checker re-run: 0 errors; it compares gates, tiling, names and served capabilities against sheets. Mutation suite reported 18/18 (not re-run, per scope).
- Spot-check 6 quests and 26 NPC ids and 3 BNpcName ids (393, 405, 962) against installed TC sheets: all verbatim. Scene ids in playPlan fit within data/story/scenes/<id>.json (existing files).
- 65991 kill 962 is INFERRED and carries a gate; 65610 stays OPEN honestly. Nothing opened.
- Nit: checker hardcodes INSTALL_EXD = D:/Download/FINAL FANTASY XIV TC/... (install path, no personal data). Add an --exd option if wanted.
- STATUS.md matches the data.
