# E27 lane bug-deferred-writer: STATUS (2026-12-12, HEAD 2d0696eb)

This is a patch lane. Nothing in the main tree changed except this folder.

Deliverables:
- `0001-product-fix.patch`: modifies src/Reimagined.Runs/SaveStore.cs and tests/Reimagined.Runs.Checks/PersistenceChecks.cs.
- `0001b-delta-on-top-of-runs-flake-FINAL-01.patch`
- `HOOKS.md`, `READY.md`
- `logs/`
- `scratch-harness/`: scratch-only instrumentation, not part of any patch.

## Verdict: a real PRODUCT durability bug. The test is right.

The task named three hypotheses. Each is settled separately below.

| Hypothesis | Result | Evidence |
|---|---|---|
| Acknowledging before the file is durable | **Refuted** | MEASURED code: the child prints `durable N` only after `service.WhenDurable(rev).Wait()` (PersistenceChecks.cs:199-200). `WhenDurable` completes only once `durableRevision >= rev` (SaveStore.cs:176-186). `durableRevision` is raised and waiters are released only after `WriteEnvelope` has returned (SaveStore.cs:606-621). In `WriteEnvelope`, the temp file is fsynced (`Flush(flushToDisk:true)`, :440) before the replace (:442). MEASURED runs: `SHORT` (file present, but survived < lastDurable) = 0 in 72 before-build iterations and 72 after-build iterations. |
| Rename/replace race on Windows | **Confirmed root cause** | MEASURED code: `File.Replace(temporary, path, path + ".previous")` (SaveStore.cs:442) is Win32 ReplaceFile. It renames the save to `.previous`, then renames the temp file onto the save. A kill between the two leaves no save. `Load` then returns an empty `SaveState` (SaveStore.cs:397 `if (!File.Exists(path)) return new SaveState();`), and the next write persists that empty state. MEASURED runs: **37 of 37** before-build failures were at the failing line, and each carried the exact signature `MISSING lastDurable>0 files=*.tmp, career.json.lock, career.json.previous`. In all 37, the tmp file was 285 to 2583 bytes larger than `.previous`, i.e. it was the next version. No other failure shape occurred. |
| Temp-file handling | **Not a cause; a secondary hazard** | MEASURED code: `OpenDeferred` deletes every `<save>.*.tmp` (SaveStore.cs:465-466) before `Load`. After an interrupted replace, that deletion also erased the only evidence of the interruption. A write-through `Load` leaves it in place. The fix restores the save before that deletion and removes the stale tmp after restoring. |

The earlier readings were wrong:
- E8 (docs/original-client-play.md:610) read the failure as "killed before the first save".
- e27 test-audit B6 read it as "timing".

The `killsBeforeFirstSave` branch was never taken. MEASURED (logs/m*.log): 0 in every iteration that printed its details, 35 before and 72 after. The 37 failed iterations print no details JSON, but in each of them the failing branch carried the replace signature.

**Do not apply `work/codex/test-fixes/runs-timing.patch`.** That file is clue data. It relabels this check as timing-sensitive, which would hide the data-loss bug.

## The fix (0001)

0001 is a superset of `work/e27/lanes/runs-flake/FINAL/01-savestore-interrupted-replace.patch` (sha256 e2038dbe…), which diagnosed the same bug independently. It keeps all of FINAL/01:
- `RecoverInterruptedReplace()` is called first in `Load`, in both modes and always under the `.lock` file. `OpenDeferred` also calls it before deleting stale tmp files.
- It acts only on one signature: no save, a `.previous`, and at least one `<save>.*.tmp`.
- It copies `.previous` to a `.restore` file, fsyncs it, then does a plain `File.Move` onto the absent name. `.previous` is kept.
- `CrashKills` counts `killsBetweenReplaceRenames` and requires `survived >= lastDurable` after the restore.
- New deterministic check: `load_restores_a_save_left_between_the_two_renames_of_file_replace`.

This lane adds:
- **Leftover restore copies:** `<save>.*.restore` files left by a kill during an earlier restore are deleted, and only while the save is absent, so the hot load path is unchanged.
- **Stale tmp files:** once the save is restored, the unacknowledged `<save>.*.tmp` files of the interrupted write are deleted. Before, a write-through reader kept the signature on disk, and a later deliberate removal of the save would then have been undone.
- **Check extension:** the write-through restore leaves 0 tmp files, and a planted `.restore` leftover is cleaned while the save still loads with the acknowledged value.

Restoring `.previous` rather than the newer tmp file is correct, because the tmp version was never acknowledged (see the first row of the table). Operation receipts make replays idempotent (CrashKills replay, PersistenceChecks.cs:263-267).

## Repro counts (scratch; each iteration = the full 20-kill-round check)

The scratch trees came from `git -c core.autocrlf=false archive HEAD`.
- before = HEAD plus instrumentation.
- after = 0001 plus the same instrumentation (`scratch-harness/instrument.py.txt`). The instrumentation adds a `CRASH_REPEAT` loop and the MISSING/SHORT/WINDOW lines.

The cwd was each scratch tree, and the stack paths in the logs confirm the scratch copy was the one tested. 4 before and 4 after instances ran in parallel, interleaved. Ambient machine load came from other lanes (no burner of mine). Average CPU:
- m1: 67 % over 9 samples, 23:49:23-23:52:30.
- m2: 69 % over 10 samples, 23:53:38-23:56:10.

The m1-load.log sampler kept running after m1 ended, so its later lines overlap m2 and the full run. They are excluded above.

| Batch | Build | Iterations | Failed | Window hits (restored) | SHORT |
|---|---|---|---|---|---|
| m1 | before | 40 | **22** (5/5/8/4) | n/a (all 22 = signature) | 0 |
| m1 | after (first draft: `.restore` cleanup before the existence test; otherwise identical) | 40 | **0** | 36 | 0 |
| m2 | before | 32 | **15** (4/6/3/2) | n/a (all 15 = signature) | 0 |
| m2 | after (final 0001 code, `diff` equal to the patch's SaveStore.cs) | 32 | **0** | 23 | 0 |
| total | before / after | 72 / 72 | **37 / 0** | — / 59 | 0 / 0 |

On the after build, the deterministic check also ran once per iteration: 72/72 pass.

One single-instance smoke run per build passed (logs/smoke-*.log).

Full Runs.Checks, uninstrumented after build, one run (logs/full-after.log): **38 passed, 0 failed, exit 0**. That is 37 plus the new check. The scratch tree had HEAD config/, docs/ and data/jobs, plus a copy of evidence/client/creation/tc-hairstyle-acquisition.json.

Build: work/engine_route/dotnet with the given env vars, `-c Release -m:1`, private `--artifacts-path` per tree. 0 warnings, 0 errors.

`git apply --check` passes from the repo root for 0001 against the current tree. 0001 was also applied to a fresh `git archive HEAD` copy, and the result is `diff -r` identical to the tested `after/` tree. 0001b applies on a scratch copy of HEAD+FINAL/01, and the result is `diff -r` identical to HEAD+0001.

## 4. Same pattern elsewhere (OPEN; not patched: outside this lane's write scope)

- `work/original-client-run/chara_lobby.py:226-237` `CharaStore.save` (MEASURED code; not run):
  - It does `os.replace(path, path + '.previous')` and then `os.replace(tmp, path)`. That is the same two-step window, and there is no fsync.
  - The constructor (:212-224) treats a missing file as a new store, seeds the legacy record, and saves.
  - INFERRED: a kill between the two replaces makes the next start show only the legacy character. The second save after that overwrites `.previous` with the fresh store, and the lobby characters are lost.
- `chara_lobby.py:105-114` `read_careers` (MEASURED code; not run):
  - It reads the .NET careers.json with no lock and returns `{}` on `OSError`.
  - INFERRED: during the normal (no-kill) two-rename window it can see no careers, and the lobby list then shows defaults. The window is very short.
  - A complete fix would be a single-rename write. For example, hard-link the old save as `.previous`, then `File.Move(tmp, path, overwrite: true)`, so the name is never absent. This would change the hot write path, so it is not in 0001. OPEN.
- Power loss: ReplaceFile gives no documented flush of the rename metadata before the acknowledgement. A kill test cannot measure that. OPEN, no claim either way.
- Real saves, read-only listing today: `state/original-client` and `state/original-client-runs` each have careers.json, `.previous` and `.lock`, and no `.tmp`/`.restore`. Neither is in the signature now. MEASURED (ls). Whether a past player-facing reset came from this bug: OPEN.

## What I ran / did not run

Ran, all in scratchpad `bdw-e27/` outside the repo:
- git archive and builds
- the CRASH_REPEAT batches m1 and m2
- the smoke runs
- one full Runs.Checks

Did not run:
- run-suites.sh or tools/suite/run.py
- the game, listeners, any server, or a CPU burner

Nothing in state/ was copied. I killed no processes except the test's own children, which the check starts and kills itself.

Docs note for the writer: docs/server-v31.md:105 and docs/run-system-v31.md:72 describe the replace as atomic. Text fix: "two renames; load restores `.previous`".
