# Review: c5-sys-fates (read-only)

Verdict: **integrate** (FateSession.cs is the single FATE rule host; doc notes below, none blocking).

## Checks
- `git apply --check c5-sys-fates-0001.patch` from repo root: OK. 5 files, all `new file`: `data/original-client/e27-sys-fates/{fates-2x.json,register.json}`, `src/Reimagined.OriginalFront/E27/FateSession.cs`, `work/original-client-run/{e27_fates_wire.py,e27_fates_replay_test.py}`. None exists in the tree yet. The stage/ copy matches.
- Inert: register `enabled:false`, `openFates:[]`; all 151 rows `open:false` (verified); `FateSession` is referenced by nothing, and every entry point checks `OF_E27_FATES=1`. With the switch on it still refuses rows that have no goal or duration. `steps_for()` returns `[]` on every path.
- No network or process code. `e27_fates_wire.py` uses only struct/json/os. The test builds a packet in memory with `event_packets.object_spawn` (the signature exists, and fate is at +0x24 as in docs/original-client-event-packets.md:126).
- Paths: no user-profile path and no private data. Absolute `D:/Download/FINAL FANTASY XIV TC/...Fate_0_tc.exd` appears in the fates-2x.json sources and in build_catalog.py. It is the read-only install path, and the repo already does this (data/jobs/rotations/*.json). Acceptable.
- Names: independent spot-check of 15 FATE names (e.g. 121 遏制魔菇的生長, 378, 250, 447, 163, 185, 575, 215, 424, 647, 169, 558, 309, 153, 195, 486) against fate_tc col 0. All match and occur byte-exact in the raw Fate_0_tc.exd. All 151 match the sheet. I also checked 12 observed monsters against bnpcname_tc (e.g. 1442 波羅斯, 268 盧恩族跑獐手, 865 劫難巨蟾蜍, 2172 聖寇伊納克財團的送貨員, 1522 美男子 布迦加). All match.
- Codex claim confirmed: Fate 1538 col39 = 2002956 and col40 = 2002962. So Codex sample.json is wrong to label 2002962 as TurnInEventItem. 要改 / not used is correct, and Codex fates.py stays 先留. Nothing was copied from work/codex.
- Tests assert real things: register off, no steps in any switch state, the ObjectSpawn fate field round-trips, and catalogue names and columns are compared to the sheet. FateSession.SelfCheck covers refusal reasons, counting each event once, the goal cap, timeout, a single settlement per actor and the companion flag. It is not yet run by any suite (HOOKS.md says so).
- No multi-human features. Companions are flagged, and how they share is left for the owner to decide.

## Notes for integrator (non-blocking)
1. STATUS.md "No other lane on this topic exists" is stale. `fate-1` and `fate-2` were written later (21:10+). They are data-only, defer to this lane's FateSession.cs as rule host, and already resolve M3: Fate.Location is a planevent EventRange InstanceId. They also add the centre/scale data. This is not a second rule set. There are now three FATE catalogues keyed by Fate id, so when wiring, take position and monsters from e27-fate-1/e27-fate-2 and keep fates-2x.json only as the Mappy-observed list. Update STATUS.md M3 accordingly.
2. fate-1 measured cols 39/40 = 0 for all its 207 rows. So the `TurnInEventItem` label (col 39) does not give the turn-in item for ARR Rule==2 FATEs. The `openItems` field here should not be read as a source for that item.
3. When the suite runner is next edited, add `OF_E27_FATES` to the unset list and `e27_fates_replay_test.py` to the Python list. Call `FateSession.SelfCheck()` from an existing checks project.
