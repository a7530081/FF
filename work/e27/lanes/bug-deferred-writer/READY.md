# bug-deferred-writer: READY

## Verdict
**ready: product bug, fix included.** The failure of `deferred_writer_survives_process_kills_mid_write_and_replays_operations_once` at PersistenceChecks.cs:252 is a real data-loss bug.
- Cause: a kill between the two renames of `File.Replace` (SaveStore.cs:442) leaves no save. The next `Load` (SaveStore.cs:397) then starts an empty state.
- Ruled out: acknowledging before the data is durable.
- The test is correct and is not relaxed.
- Counts over 72 iterations each, interleaved under the same load: before **37/72 failed**, all with the exact signature. After **0/72 failed**, with 59 window hits restored.
- Full Runs.Checks on the after build: 38/38.
- Details: STATUS.md.

## Switch
None, on purpose. When the save exists, which is the normal path, `RecoverInterruptedReplace` returns after one `File.Exists`. When the save is absent, it also sweeps `<save>.*.restore` leftovers. The save path is rooted by `Path.GetFullPath` (SaveStore.cs:67), and the folder exists because every `Load` runs under the `.lock` file created there. A restore happens only on the exact signature: no save, a `.previous`, and a `<save>.*.tmp`. Without the fix, that state silently resets the career. If a switch is required anyway, put an environment check at the top of `RecoverInterruptedReplace`. Default-off would leave the data loss open.

## What it unblocks
- Save durability for the .NET authority (careers.json) on a crash or kill during a save.
- A green Runs suite. The check failed about half the time under ordinary multi-lane load.
- The suite no longer needs to retry this check (tools/suite/run.py:53 `RUNS_FLAKE`). The writer may remove that retry once 0001 is in.
- Playable quests added: 0.

## Conflicts
- **runs-flake FINAL/01** (`work/e27/lanes/runs-flake/FINAL/01-savestore-interrupted-replace.patch`, sha256 e2038dbe…) touches the same hunks, and INTEGRATION-MANIFEST.md:34-35 lists it for integration. Apply **exactly one** of:
  - `0001-product-fix.patch` (sha256 d0559641…) instead of FINAL/01. It is a superset.
  - `0001b-delta-on-top-of-runs-flake-FINAL-01.patch` (sha256 ac4e6eb3…) if FINAL/01 is already applied. Verified: the result is byte-identical to HEAD plus 0001.
- runs-flake FINAL/02 and 03 touch other files and stay independent.
- No other lane patch touches SaveStore.cs or PersistenceChecks.cs (grep over work/e27/lanes/**/*.patch).
- Do not apply `work/codex/test-fixes/runs-timing.patch`. It would hide the bug.
- `git apply --check work/e27/lanes/bug-deferred-writer/0001-product-fix.patch` passed from the repo root at the end of this lane. The patches have LF content and also apply to the CRLF working tree.

## Open, for the writer (not in the patch)
The same two-step rename appears in `work/original-client-run/chara_lobby.py:226-237`, with no restore on load. The unlocked `read_careers` at :105-114 returns `{}` during the window. See STATUS.md section 4.
