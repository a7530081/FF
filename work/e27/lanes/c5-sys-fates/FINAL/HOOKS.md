# c5-sys-fates hooks (integrator)

Apply `c5-sys-fates-0001.patch` (5 new files, HEAD f61df076). **No one-line hook is to be added yet.**

The lane is inert by construction:
- `src/Reimagined.OriginalFront/E27/FateSession.cs` is referenced by nothing; every entry refuses unless `OF_E27_FATES=1`, and even then
  `TryStart` refuses every catalogue row (all `open:false`, no goal, no duration).
- `work/original-client-run/e27_fates_wire.py` is imported by nothing; `steps_for()` returns `[]` in every state.
- `data/original-client/e27-sys-fates/register.json` has `enabled:false`, `openFates: []`.

Only suite-runner bookkeeping (when the integrator next edits it, not by this lane): add `OF_E27_FATES` to the unset list next to the other
`OF_*` switches, and add `work/original-client-run/e27_fates_replay_test.py` to the Python test list.

Hooks that WILL be needed once STATUS.md M1-M3 are measured (not to be added now; listed so nobody adds a second rule set):
1. Host: construct `E27.FateSession` from the catalogue entry when the field world decides a FATE occurrence starts (needs M2 goal/duration source).
2. Host: call `Credit(actor, eventId, 1, companion, now)` from the kill handler for monsters bound to that occurrence (needs M3 placement binding).
3. Front: send the measured FATE start/progress/end carrier from `e27_fates_wire.steps_for` (needs M1).
