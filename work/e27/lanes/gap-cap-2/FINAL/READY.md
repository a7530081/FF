# gap-cap-2 READY

**Verdict: ready-data-only** (inert, `registrable:false`, all quests closed on capability tokens).
**Version chosen:** ours (no Codex takeover2 version for this lane). REVIEW.md says "integrate", no must-fix; one non-blocking note (generator/checker `gap_cap_2.py` lives inside the data folder) kept as is: moving it would change nothing functional and the checker locates its data by its own folder. Patch unchanged (new files only), still applies to HEAD 39ef0c3f.
**Patch:** `FINAL/gap-cap-2.patch` sha256 68183c63db2bf15efdbae9c65b4ae39025a3b8368003db51f031ebd22473ca32; `FINAL/register.json` copy.

## Files the patch adds (18, under data/original-client/quests/e27-gap-cap-2/)
14 quest files (65620 65646 65681 65781 65899 65917 65956 65983 66274 66345 66386 66538 66897 69409), 2 findings-only files (`66079.findings.json`, `66105.findings.json`: both ids already in playable.json, DO NOT register), `register.json`, `gap_cap_2.py`.

## Hooks / switch
No hooks. No switch for the data. Capabilities needed before any registration are listed per quest below. Findings to apply at registration time: add `eobj-interact` to the capability list for 65681 65917 66274 66345 66386 66538 (definitions-e25d under-tags them); add event-enemy members missing from spawn-groups-e25d.json (66345 Level rows 4291279 4291283 4291284; 66538 row 4300145).

## Quests it would make playable (now: 0)
| quest | closed tokens | note |
|---|---|---|
| 65620 冷若霜雪的冰神濕婆, 65781 挑戰沙斯塔夏之人, 66897 決戰利姆薩・羅敏薩 | instance-duty | RESOLVED data, duty entry/clear live-only |
| 65899 艾奧傑亞的支柱, 69409 南方堡死戰 | instance-duty | 1-2 open items (no duty-entry step in 65899; 2 order-dp scenes in 69409) |
| 65956 塔塔露的憂鬱 | eobj-interact | RESOLVED |
| 65646, 65917, 66274, 66345, 66386, 66538 | eobj-interact event-enemies | open: kill-name pairings INFERRED, order-dp scenes, spawn-group gaps |
| 65681, 65983 | eobj-interact quest-battle | QB 92 / QB 12 sheet-linked; definitions have empty questBattles |
Potential after capability + live measurement: 14 (5 data-resolved: 65620 65781 65956 66897, plus 66079 which is findings only and already listed). New playable now: 0. 66079 and 66105 are not additions.

## Checks run
- `git apply --check` from repo root: rc 0; applied in scratch, `gap_cap_2.py check --root D:/Download/remake --dir .`: TOTAL pass 389 fail 0; `--selftest`: 5/5 mutations detected.
- Independent spot check (own script): 16 quest names, 38 NPC ids, 10 BNpcName ids: 0 mismatches.
- Not run: run-suites, game, servers.

## Conflicts with other lanes
- 65620 65899 66274 were also defined in gap-cap-4's original patch: resolved in gap-cap-4 FINAL (it drops them; this lane owns them).
- 66079/66105 are in playable.json (66079 Tier D with eobj-interact + quest-battle, 66105 Tier A attune); findings files only, no collision.
- No other lane patch or takeover2 patch defines the other ids; no register.json `register` list names them.
- 65584 66594 66616 66624 66633 are covered by class/job lanes and intentionally absent here.
