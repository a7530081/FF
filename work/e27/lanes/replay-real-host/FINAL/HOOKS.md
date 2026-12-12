# replay-real-host: hooks the integrator adds (files owned elsewhere; not in the patch)

All three are optional. Without them the patch is inert: test_live_replay_host.py SKIPs with exit 0.

## H1: run-suites.sh builds the stdio host and names its DLL (review fix 3)
Without this hook the replay stays SKIPPED in every suite run. Make two edits to `work/e14/run-suites.sh`:

1. In the build loops (fast/full/all), after the OriginalFront build line, add:
   ```sh
   $D build tests/Reimagined.ReplayHost/Reimagined.ReplayHost.csproj -c Release --artifacts-path $OUT -m:1 -p:BuildInParallel=false > $OUT/logs/build-ReplayHost.log 2>&1 || echo "BUILD FAIL ReplayHost" >> $S
   ```
2. Before the python `test_*.py` loop, add:
   ```sh
   export FFXIV_REPLAYHOST_DLL=$OUTA/bin/Reimagined.ReplayHost/release/Reimagined.ReplayHost.dll
   ```
   Do not set `REPLAY_ALLOW_STALE`: a freshly built DLL is never stale.

Notes:
- The host reads `<root>/data`, `<root>/config` and `<root>/state/conversion-cache` read-only (TerritoryCatalog needs the conversion cache). It saves only to a temp `of-replay-*` directory.
- It starts no listener and uses no port, so it may run while a live session holds 54994-54996, 17480 and 17431.
- One run takes a few minutes; host Load alone is about 3 s.

## H2: test_live_replay.py drift R12 and the duplicated payloads (review fixes 1 and 2; that file's owner)
1. **3.4 drift.** Check 3.4 expects `UpdateQuest, QuestCompleteFlag, QuestTracker, EventFinish` for the completion of 66130.
   - The live front log log3:3238-3242 and the real host both send `UpdateInventorySlot` between QuestCompleteFlag and QuestTracker. That op carries the 103 gil reward, and the answer's `reward.exp` is 133.
   - Fix: add the reward to the Python model `Rules.answer('complete')` and add `UpdateInventorySlot` to the expected list in 3.4.
   - Once 3.4 names `UpdateInventorySlot`, test_live_replay_host.py stops printing `INFO R12 DRIFT 3.4`.
2. **Duplicated payloads.** Replace the 23 payload constants in test_live_replay.py with `from live_replay_data import *`, or with an explicit list of the 23 names.
   - Keep the names unchanged: check K8 in test_real_host_kit.py reads test_live_replay.py as text and compares the `NAME = 'hex'` lines.
   - After the import change, K8 would see no lines and fail. Update K8 in the same change: either drop it, or compare against the import.

## H3: documentation (that file's owner)
Add an E27 section to `docs/original-client-play.md` with the results in READY.md, labelled engineering-only:
- 26/26 PASS with 2 PENDING;
- the 2377075 'unknown-exit' path (b);
- the `OF_FIELD_NONCE` operation-id reuse warning.
