# READY: c5-sys-fates (2026-12-12)

**Verdict: ready-data-only** (inert catalogue + unreferenced C# rule host + inert front helper; all 151 FATEs closed).

**Version chosen:** ours (`E27/FateSession.cs` is the single FATE rule host). No work/codex/takeover2 version exists. Codex `solo-round1/fates` (fates.py, sample.json): fates.py stays 先留 (Python rules, caller-supplied goal, item turn-in only); sample.json 要改/not used - its label `TurnInEventItem` 2002962 is really Fate col 40 while col 39 = 2002956 (REVIEW confirmed against fate_tc row 1538). Nothing copied from work/codex.

## Files in FINAL
- `c5-sys-fates-0001.patch` (content unchanged from the lane patch; `git apply --check` from repo root at HEAD f61df076 OK, 5 new files), `HOOKS.md`.
- STATUS.md was not edited. Its statement "No other lane on this topic exists" and open item M3 are stale: fate-1 / fate-2 (written later) resolve M3 (Fate.Location = planevent EventRange InstanceId) and supply centre/scale/monsters. Integrator: take position + monsters from `e27-fate-1` / `e27-fate-2`; keep `fates-2x.json` only as the Mappy-observed id list. Do not read `openItems`/col 39 as a turn-in item source (fate-1 measured col 39/40 = 0 for its 207 rows).

## Files the patch adds
- `data/original-client/e27-sys-fates/fates-2x.json` (151 FATE rows, 276 monster pairs; 1 excluded for empty TC name, FATE 287 / BNpcName 952), `data/original-client/e27-sys-fates/register.json` (enabled:false, openFates:[])
- `src/Reimagined.OriginalFront/E27/FateSession.cs` (compiled into the OriginalFront csproj once applied)
- `work/original-client-run/e27_fates_wire.py`, `work/original-client-run/e27_fates_replay_test.py`

## Hooks the integrator must add
None now (listed future hooks in HOOKS.md need measurements M1-M3 first). Bookkeeping only: add `OF_E27_FATES` to the suite runner unset list, add `e27_fates_replay_test.py` to the Python list, and call `E27.FateSession.SelfCheck()` from an existing checks project.

## Switch
`OF_E27_FATES=1` (default off; host `FateSession.On`, front `e27_fates_wire.on()`). Even on: every row refuses (closed / no goal / no duration); `steps_for()` returns [].

## Playable after integration
0. No FATE opens. Needs: M1 wire capture/static analysis of FATE start/progress/end packets; M2 goal/duration source; M3 binding monsters to occurrences using fate-1/fate-2 data and BNpcName rows; owner decisions on companion contribution, level sync, rewards.

## Checks run (scratch only)
- `git apply --check` OK; real apply in fresh scratch repo OK.
- `e27_fates_replay_test.py` in applied tree (event_packets.py and fate_tc.jsonl.gz copied in): 4 tests OK.
- C#: copied src/ (Server, Runs, Combat, Domain, Geometry, OriginalFront at HEAD, no bin/obj) into scratch, added E27/FateSession.cs, `dotnet build Reimagined.OriginalFront.csproj -warnaserror` with private artifacts path: 0 warnings, 0 errors. Standalone console running `FateSession.SelfCheck()` with OF_E27_FATES=1: `SELFCHECK PASS`.
- Independent spot-check vs TC sheets (local_excel.py): 12 random FATE names (Fate col 0) and 76 observed monster names (BNpcName col 0, 40 random FATEs): 0 mismatches.
- Not run: tests/ suites, client, any host.

## Conflicts with other lanes
No path/id collision (no other patch defines e27-sys-fates, FateSession, e27_fates_*, OF_E27_FATES). Topic overlap: fate-1 and fate-2 (data, different folders) - rule host stays here; three Fate-id-keyed catalogues exist, key by Fate id. fate-2 STATUS already confirms the split. Other `E27/*.cs` files (BeastTribeHost, ChocoboCompanion, HuntBills, LeveJournal) share only the namespace; no class-name clash.
