# READY: c5-sys-loot-coffers (2026-12-12)

**Verdict: ready** (patch is data and test files only; the behaviour fix needs hooks H1-H3 + F1, all behind one switch, default off).

**Version chosen:** ours (main-tree E24 coffer rules plus a "bag-full does not spend the coffer" fix). Codex `loot.py` `Coffers` is not adopted (second rule set, toy bag). Codex takeover2 (`work/codex/takeover2/c5-sys-loot-coffers`) only changes documentation/repro paths: its two fixes (STATUS line 102 scratch path -> `<scratchpad>`; repro Program.cs/csproj root from argument or `E27_COFFER_ROOT`) equal this lane's own REVIEW fixes, and were applied in FINAL (equivalent edit, our files kept; its `portable-repro.patch` is a JSON change list, not needed). Its claims were checked by re-running, not trusted.

## Files in FINAL
- `c5-sys-loot-coffers.patch` (regenerated check against HEAD f61df076: `git apply --check` OK; content unchanged, 4 new files, no existing file edited, LF).
- `HOOKS.md` (H1-H3 host, F1 front; anchors re-counted at HEAD and in the working tree: each exactly once).
- `STATUS.md` (path fixed), `repro-coffer-consume/` (portable: root from argv[0] or `E27_COFFER_ROOT`; evidence only, keep out of Git or in work/e27).

## Files the patch adds
- `work/original-client-run/e27_loot_coffers_front.py`
- `work/original-client-run/e27_loot_coffers_check.py`
- `work/original-client-run/e27_loot_coffers_test.py`
- `data/original-client/e27-sys-loot-coffers/pool-evidence.json`

## Hooks the integrator must add (full text in HOOKS.md; apply all four together)
- H1 `src/Reimagined.Runs/ClientDuties.cs`: `ReturnCoffer` method before the Wipe summary.
- H2 `src/Reimagined.OriginalFront/DutyHost.cs`: one line after `var (ok, reason) = grant(...)`.
- H3 `src/Reimagined.OriginalFront/InventoryHost.cs`: one line after `runs.GrantItem(op("inv-coffer"), ...)`.
- F1 `work/original-client-run/bridge_front.py`: one line after `op, act = m.get('op'), m.get('action')`.
- Switch: `OF_E27_LOOT_COFFERS=1` (default unset = off). Add it to the suite runner unset list.

## Playable after integration
0 new quests/duties/items. It corrects an existing behaviour: duty 4 (天然要害沙斯塔夏溶洞) clear coffer is kept when the bag/armoury is full (item 31423 掠奪戰戈 was lost before). Needs live measurement: owner session steps in STATUS "Shortest live measurement" (full bag, click chest, free a slot, second 383 click; which `base` the 240 chest carries). Not claimed from code.

## Checks run (scratch, nothing in main tree changed)
- `git apply --check` from repo root: OK. Real apply in an empty scratch git repo: OK.
- `e27_loot_coffers_test.py` in scratch (with tools/store, items.json, duties copied in): all PASS, "0 failed".
- `e27_loot_coffers_check.py` in scratch: `PASS coffer pools 7, pool entries 48 (unique 45), problems 0` (reads TC names via items.json; REVIEW already compared 48/48 to the TC Item sheet).
- C# H1-H3 applied to scratch copies of Runs + DutyHost + InventoryHost at current HEAD, build `-warnaserror`: 0 warnings 0 errors. Repro run: switch 0 -> 31423 lost (retry gives 2683 from coffer 1, 31423 owned 0); switch 1 -> 31423 from coffer 0, owned 1, index 0 then `already-opened`. Matches the lane's earlier outputs. `tests/Reimagined.Duty.Checks` not run (compiles DutyHost.cs; integrator to run).
- No game, server, suite runner or listener used.

## Conflicts with other lanes
None. No other lane's patch/register/HOOKS mentions `OF_E27_LOOT_COFFERS`, `ReturnCoffer`, or defines coffer rules (grep over work/e27/lanes). duty-1/2/3 copy coffer markers only; c5-sys-treasure-hunt leaves the 240/940/383 chest open too.

## Owner decisions still open (defaults taken, see STATUS)
Skip owned uniques to next pool item (default no); pool by clicked chest row (default unchanged); bag-full chat row (default none); other 6 coffers (default only clear chest).
