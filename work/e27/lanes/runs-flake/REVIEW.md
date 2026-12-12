# Review: runs-flake (2026-12-12; nobody had reviewed this lane before)

This lane is **not** "new files only". All three patches edit existing files, so each one gets its own verdict.

- **01: integrate.**
  - What it changes: `src/Reimagined.Runs/SaveStore.cs`, a product code change with **no switch**, plus `tests/Reimagined.Runs.Checks/PersistenceChecks.cs`.
  - Why: the root cause is real and is MEASURED in the lane logs, 13 of 13 failures. `File.Replace` is two renames, and a kill between them makes the next `Load` start from an empty save.
  - Why it is safe: the restore acts only on one exact signature (no save, `.previous` present, a `<save>.*.tmp` present). It runs under the lock file, which I verified in code at HEAD:
    - Every `Load` caller holds the `.lock` file (FileShare.None, `AcquireLock` SaveStore.cs:384-389). The write-through paths take `using var gate = AcquireLock()` before `Load` at SaveStore.cs:82-83, 103-104 and 146-147. The deferred owner calls `Load` at :467 after `lifetimeLock = AcquireLock()` at :456.
    - While a deferred owner lives, no other process can load. A write-through writer replaces the file only while it holds the same lock.
    - So a restore can never run inside another writer's two-rename window.
  - The restore copies `.previous` to a `.restore` file, fsyncs it, and then does a plain move. `.previous` is kept.
  - If the restore fails, an IO error goes up to the caller. Before, the caller silently got an empty state, so failing loudly is the safer behaviour.
  - Deliberate deletion (no tmp) is not resurrected, and a new check covers that case.
  - A switch was not added on purpose: default-off would leave the data-loss path open. If one is wanted, put an env check at the top of `RecoverInterruptedReplace`.
- **02: integrate.** Test-only, `tests/Reimagined.Server.Checks/StoryChecks.cs`.
  - It samples deaths between the field tick and the story tick.
  - The requirements are unchanged: killed == 3, counted == 3, monsters removed afterwards, objective 瓦林.
  - The root cause is INFERRED from code (the 1 Hz quest-spawn removal on tick % 60).
  - **Compiled only; never executed anywhere. Run it first on integration.** StoryChecks reads `state/conversion-cache/field-hunts` (StoryChecks.cs:36) and writes evidence/ (StoryChecks.cs:1363-1367).
- **03: integrate.** Test-only, `tests/Reimagined.Combat.Checks/TerritoryChecks.cs`.
  - Attempts where the thread got at least 0.9 of the wall time are judged exactly as before: wall mean < 0.5 ms and p99 < 1.0 ms, using the lowest p99 of up to 3 attempts.
  - Known limitation (nit, not fixed): when every attempt has a CPU share below 0.9, only the CPU-time mean is judged. A regression that makes the tick *block* (lock wait, sleep, I/O) lowers the CPU share. It would then be judged on CPU mean only and could pass with a bad wall-clock p99.
  - That case is recorded as `tickCost.packJudgedOn = "cpu-mean-only"` and is never reported as a p99 pass. The integrator should treat a recurring `cpu-mean-only` on an idle machine as a signal.
- **Do not apply `work/codex/test-fixes/runs-timing.patch`.** It is Codex clue data, not a takeover2 version. It relabels the persistence check as timing-sensitive, which would hide the bug that 01 fixes.
- **Line endings:** the lane patches carry CRLF content. They apply only to a CRLF working tree, and they fail on the LF blobs (`git archive`). FINAL/ holds LF versions with identical +/- lines, which apply to both.
- No conflicts: no other lane patch, FINAL patch or takeover2 patch touches SaveStore.cs, PersistenceChecks.cs, StoryChecks.cs or Combat.Checks/TerritoryChecks.cs (grep).
- No absolute user paths, network or listener code in the patches. 03 adds a kernel32 `GetThreadTimes` P/Invoke, test-only, and returns NaN when not on Windows.
