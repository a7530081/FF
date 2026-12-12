# c5-sys-retainers hooks (integrator only)

Apply `c5-sys-retainers-0001.patch` with `git apply` from the repo root. It adds new files only.

**No hook line is to be added yet.** The rules have no reachable entry point. The retainer desk (CustomTalk 720905) and the bell (傳喚鈴 7064) both need packets that no packet doc describes. Wiring anything now would only be a code path nobody can call. See STATUS.md, OPEN items 1-6.

The one line for the shared runner:
- Add `OF_E27_RETAINERS` to the suite runner's unset list (the same place as the other `OF_E27_*` switches), so a suite never sees it on.

Future hook, after the live measurement in STATUS.md settles the packets (listed here so it is decided once):
- Front, in the CustomTalk dispatch of `work/original-client-run/event_flow.py`, add exactly one line that calls a new `e27_retainers_wire.py`, guarded by `if e27ret.on():`. That module would translate the measured venture packets into `Ventures.send` / `Ventures.collect` calls.
- Host: the venture rules move to C# under `src/Reimagined.OriginalFront/E27/` (one rule set: the Python module is then deleted, not kept alongside). At the same time, a roster store and persistence are added in the same transaction as the bag.
