# gap-cap-3 READY

**Verdict: ready-data-only** (every quest file `enabled:false, registered:false, live:false`, register.json `registered: []`).
**Version chosen:** ours (no Codex takeover2 version). No REVIEW.md existed; review done here (REVIEW.md written in the lane folder): applies cleanly, new files only, inert, names verbatim, tests assert. No must-fix items found. Patch unchanged, still applies to HEAD 39ef0c3f.
**Patch:** `FINAL/gap-cap-3.patch` sha256 34ce5d816fd83a2c8dda30de47958e9517b0ff654ff7a83e191877a4d08c7eec; `FINAL/register.json` copy.

## Files the patch adds (16, under data/original-client/quests/e27-gap-cap-3/)
13 quest files (65621 65659 65691 65905 65923 65958 66087 66106 66292 66346 66425 69389 69410), `register.json`, `build_gap_cap_3.py`, `check_gap_cap_3.py`.

## Hooks / switch
No hooks, no switch. At registration time use `capabilitiesRequired` from each file, not the old definitions-e25d list (under-tagged: 65923 66292 66425 lack eobj-interact + hand-over; 65958 66346 69389 69410 lack eobj-interact). Hand-over quests (65923 66292 66425 66087) need OF_QUEST_ALLOW_HANDOVER=1.

## Quests it would make playable (now: 0)
Five files are records of quests ALREADY in playable.json or trial (65621 65659 66106 attune Tier A; 65691 Tier D; 69389 trial/69389.json, OF_QUEST_TRIAL): never register a second entry. New candidates: 8.
| quest | closed tokens | live need |
|---|---|---|
| 65905 迎戰尊嚴王 | instance-duty | seq 2 type suspect, CFC 84 entry (duty-3 owns cfc-84 files) |
| 65923 取回遺留的貨物 | eobj-interact event-enemies (+hand-over served) | EObj 2001086/87/88/2001845 have no Level row |
| 65958 大家都愛塔塔露, 69410 追星 | eobj-interact event-enemies | kill count, Garland name pairing INFERRED |
| 66087 至寶的暗影 | eobj-interact quest-battle | QB 38 |
| 66292 佯動的狼煙, 66346 泰蛋討伐勇武後傳, 66425 回收遺失的貨物 | eobj-interact event-enemies | kill counts, name links |
Playable after integration now: 0 (potential 8 new, 5 already listed).

## Checks run
- `git apply --check` rc 0; applied in scratch; `check_gap_cap_3.py --repo D:/Download/remake --lane-data . --selftest`: 0 errors, 0 warnings, 7/7 mutations detected.
- Independent spot check (own script): 13 quest names, 33 NPC ids, 7 BNpcName ids: 0 mismatches. Patch contains no user paths; the builder docstring carries a repo-root path only.
- Not run: run-suites, game, servers.

## Conflicts with other lanes
- 66346 also defined in gap-cap-4's original patch: resolved in gap-cap-4 FINAL (dropped there).
- 65621 65659 66106 65691 69389 collide with playable.json / trial files only if someone registers them: do not.
- 65905 duty files `duties/cfc-84.json` untracked at HEAD (duty-3). No other lane patch defines these ids; no register list names them.
