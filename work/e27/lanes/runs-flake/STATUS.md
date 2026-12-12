# E27 lane runs-flake: STATUS

Patch lane. Nothing in the main tree was changed. Everything is in this folder: 3 patches, `logs/`, and this file.
Base: HEAD f2baac1. All four target files were unmodified in the working tree when checked (`git diff --quiet HEAD` passed for each).
`git apply --check` passes for each patch on its own and for all three together (run from the repo root at the end of the lane).

| Patch | Files | Kind |
|---|---|---|
| 01-savestore-interrupted-replace.patch | src/Reimagined.Runs/SaveStore.cs, tests/Reimagined.Runs.Checks/PersistenceChecks.cs | **Product bug fix** (save durability) + new deterministic check |
| 02-story-quest-spawn-kill-sampling.patch | tests/Reimagined.Server.Checks/StoryChecks.cs | Test-only: fixes a sampling race in the check |
| 03-combat-totorak-tick-timing.patch | tests/Reimagined.Combat.Checks/TerritoryChecks.cs | Test-only: measures contention instead of assuming none |

## 1. Runs `deferred_writer_survives_process_kills_mid_write_and_replays_operations_once`: real durability bug

**Root cause (MEASURED):** `SaveStore.WriteEnvelope` (SaveStore.cs:442) uses `File.Replace(temporary, path, path + ".previous")`, which calls Win32 ReplaceFile. ReplaceFile is not one atomic step. It renames the save to `.previous`, then renames the temporary file to the save. A kill between those two renames leaves:
- no `career.json`,
- the last durable version as `career.json.previous`,
- the new, fully written `career.json.<guid>.tmp`.

The next `Load` (SaveStore.cs:397, `if (!File.Exists(path)) return new SaveState();`) then **started from an empty state**. For the authority that means a whole save silently replaced by an empty one on the next write.

The test caught this at PersistenceChecks.cs:252 (`True(lastDurable == 0)` inside the "file missing" branch). Every failure recorded in the repo is at that line (stack line 252 → 323 → 20): e14/suites, e19/suites-final, e20/suites, e22/suites-main, e25b/suites, e26/w-hittiming (5 logs), e26/w-live2, e26/w-testplay, and e27/codex-round2-dotnet. The E8 note in docs/original-client-play.md §7 said this branch meant "killed before the first save" and listed "the File.Replace window" as a theoretical cause that was not observed. The scratch reproduction now shows the File.Replace window is the actual cause. It is not a test-timing problem.

Directory listings from the instrumented baseline, taken at the failing round (logs/before-*.log, 13 of 13 failures):
`MISSING round=13 lastDurable=2490 files=*.tmp(2066947),career.json.lock(0),career.json.previous(2066660)`
In every failure, the file was missing while `.previous` and a `.tmp` existed, and `lastDurable` was greater than 0.

**Fix (patch 01):** I added `SaveStore.RecoverInterruptedReplace()`. It is called at the top of `Load` (both modes, always under the lock file) and in `OpenDeferred` *before* stale `.tmp` files are deleted, because the tmp file is part of the signature.
- It acts only on the exact signature: no save, a `.previous`, and at least one `<save>.*.tmp`.
- It copies `.previous` to `<save>.<guid>.restore`, fsyncs, then does a plain `File.Move` onto the absent name. That is atomic and leaves `.previous` intact.
- It logs one `[save-store] … restored from career.json.previous.` line to stderr.
- It restores `.previous` rather than the newer tmp. Waiters are released only after `WriteEnvelope` returns (SaveStore.cs:606-621), so `.previous` already holds every acknowledged revision. The tmp file was never acknowledged.
- A save deleted together with its tmp files is **not** resurrected. The new check covers this case.

**Switch:** there is no switch. The code is inert unless that three-file signature is on disk, and before this patch that state lost the whole save. If the writer wants a kill switch anyway, the natural place is an env check at the top of `RecoverInterruptedReplace`. I did not add one because default-off would leave the data-loss path open.

**Tests in the patch:**
- New check `load_restores_a_save_left_between_the_two_renames_of_file_replace`. It builds the between-renames state by hand, so the restore is exercised on every run instead of only when a timed kill happens to land in the window. It covers the deferred owner, the write-through reader, and the deliberate-removal negative case. It also asserts that no `.tmp`/`.restore` files are left behind.
- `CrashKills`: a missing file plus `.previous` is now counted as `killsBetweenReplaceRenames` (reported in details) and must then load with `survived >= lastDurable` through the restore. The old "before first save" branch is unchanged.

**Do not apply `work/codex/test-fixes/runs-timing.patch`** (data/clue, not applied). It reclassifies this check as "known-timing-sensitive", which would hide the data-loss bug above.

### Reproduction numbers (scratch builds from HEAD, single check repeated; each iteration = 20 kill rounds)
Before = HEAD + instrumentation. After = HEAD + patch 01 + the same instrumentation. "Load" means a 40-process Python CPU burner (32 logical cores) for the first 480 s, plus 3 more instances of the same check running in parallel. That matches what run-suites does when suites overlap.

| Build | Condition | Iterations | Failed | Kills in the replace window |
|---|---|---|---|---|
| before | idle, single instance | 25 | **0** | 0 |
| before | load (burner + 3 parallel) | 20 + 15 + 15 + 15 = 65 | **13** (7/1/3/2) | 13 (all failures) |
| after | same load setup | 20 + 15 + 15 + 15 = 65 | **0** | 11 kills hit the window (5/2/2/2), all restored and loaded with survived ≥ lastDurable |

Also ran on the after build: the new deterministic check, once per instance (4/4 pass), and all 7 PersistenceChecks once (7/7 pass). `receipt_retention_migrates_a_copy_of_the_real_save…` returned its "skipped: careers.json absent" object, because the scratch project has no state/.
Logs: logs/before-idle.log, before-load.log, before-par{1,2,3}.log, after-load.log, after-par{1,2,3}.log. The after logs have one more ITER line for the deterministic check.

## 2. Server `story_quest_layer_enemies_spawn_on_their_step_and_their_kills_count` (patch 02, test-only)

**Root cause (INFERRED from code; not run):** the check counts a kill by reading `fields.MonsterState_(...) == "Dead"` after the fight loop ends (StoryChecks.cs:694-695). Meanwhile:
- `StoryQuestHost.Tick` calls `fields.SetQuestSpawns` at 1 Hz, when `tick % (ArrivalTickInterval*10) == 0`, i.e. every 60 ticks (StoryQuestHost.cs:13, 56-59).
- Once the third kill completes the step, `SetQuestSpawns` removes every non-engaged quest monster, dead ones included, from `QuestMonsters` and `ById` (FieldWorld.QuestSpawns.cs:27-33).
- `InCombat` drops in the same tick as the kill (FieldWorld.cs:1650-1654).

So when the last kill lands on a tick that is a multiple of 60, `fields.Tick` kills the monster and `story.Tick` removes it in the same `Tick()` call. `MonsterState_` then returns null, which gives exactly the recorded `Killed 2 quest 銀礦爬蟲, counted 3` (work/e26/s3/logs/run-Server-run1.log:80). The fight outcome varies per run because the field nonce is fresh each run (E8 note), so the chance is about 1/60 per run. The removal itself is correct product behaviour, and the check requires it at StoryChecks.cs:703.

**Fix:** deaths are sampled inside the check's local `Tick()`, between `fields.Tick` and `story.Tick`, into a set limited to the three placed ids. A monster already killed while fighting next to an earlier one is skipped, because it may already have been removed and `MonsterPosition(...)!` would throw. Requirements are unchanged: `killed == 3 && counted == 3`, monsters removed afterwards, objective 瓦林.

**Run:** I compiled Server.Checks with the patch against HEAD sources in scratch (0 warnings, 0 errors). I did **not** run it, because StoryChecks writes evidence/server/msq-step-runtime.json into the project (StoryChecks.cs:1363-1367), and this lane may not write the main tree. OPEN: before/after failure rates. To measure them, run Server.Checks repeatedly with a project root whose evidence/ folder may be written.

## 3. Combat `territory_totorak_four_player_tick_stays_well_under_two_ms` (patch 03, test-only)

**Root cause (MEASURED as load-dependence; not a race):** this is a wall-clock micro-benchmark. Samples include time the measuring thread spent preempted.
- Across 58 recorded runs in work/**, pack p99 is typically 0.37-0.57 ms. The two recorded failures were p99 1.200 ms (mean 0.183) and an A* best-of-3 at 2.209 ms, both during overlapping suite runs.
- In scratch, under a 40-process burner, the HEAD check showed p99 7.2-8.9 ms in every attempt while the machine was saturated.

**Fix:**
- Each attempt also reads the thread's own CPU time (kernel32 GetThreadTimes; NaN off Windows, which disables the control). CPU share = CPU / wall.
- Attempts with share ≥ 0.9 are judged exactly as before: mean < 0.5 and p99 < 1.0 on wall clock. The lowest-p99 attempt of up to 3 fresh worlds (after a GC) is used.
- If **every** attempt was preempted, p99 is not judged. The mean is judged on CPU time (< 0.5 ms), and `tickCost.packJudgedOn = "cpu-mean-only"` is recorded, never presented as a p99 pass.
- The A* best-of repeat count goes from 3 to 5.
- All attempts (p99, mean, cpuMean, cpuShare) are recorded in `tickCost`.

**Numbers** (harness = the same TerritoryChecks.cs plus a small driver that runs only this check against the repo's data and pack read-only; logs/cb-*.log, cb2-*.log):

| Build | Condition | Iterations | Failed |
|---|---|---|---|
| HEAD | "idle" (other lanes active on the machine) | 30 | 2 |
| HEAD | 40-proc burner (mostly after it ended) | 30 | 1 |
| first draft (min-of-3 only) | idle / burner | 30 / 30 | 0 / 9 (all attempts at p99 7-9 ms) |
| patch 03 (final) | current shared machine, interleaved with HEAD | 20 (HEAD: 20) | **0** (HEAD: **3**), 3 of 20 judged cpu-mean-only |

CPU share over 52 attempts: min 0.63, median 0.95, max 1.14. A value above 1 is GetThreadTimes clock-tick granularity (about 15.6 ms on about 270-450 ms of CPU per attempt). OPEN: share values on a truly idle machine. If they sit below 0.9, p99 would rarely be judged. `packAttempts[].cpuShare` in evidence shows this directly. I did not run the final patch under the 40-process burner.

## What I ran
- Scratch only: `C:\Users\a7530081\AppData\Local\Temp\claude\s\190163945200\scratchpad\runsflake-e27\`. Sources came from `git archive HEAD` (read-only). I built with work/engine_route/dotnet using the given env vars and `-m:1`, with private `--artifacts-path` dirs. No state/ was copied. The Combat harness reads the pack under state/conversion-cache in place, read-only.
- Not run: run-suites.sh, any server, listener or game, the full Runs/Combat/Server suites (they write evidence/ into the project), Server.Checks itself, tools/job_audit/check_enemy_names.py (no spawn/name data touched).
- The CPU burner was my own Python script, which ran for a fixed time and ended by itself. No other processes were touched.
- One note: a parallel lane deleted a shared `scratchpad/art-before` folder mid-run. After that, all work moved to the unique `runsflake-e27` subfolder. The numbers above come only from that folder.

## Questions only a live session / writer can answer
1. Writer: apply patch 01 before the next full-suite run, then rerun Runs.Checks. Expect 38 checks (37 + the new one), with `killsBetweenReplaceRenames` showing up occasionally in details.
2. Live: has any real save (state/original-client, state/original-client-runs) ever been found with no careers.json, only `.previous` plus `.tmp`? If a player-facing reset ever happened after a crash, this is the likely cause. OPEN; I did not inspect state/.
3. docs/server-v31.md:105 and docs/run-system-v31.md:72 describe File.Replace as an "atomic replace". They should say that it is two renames and that load restores `.previous`. That is the writer's documentation change; I did not edit any docs.
4. Server.Checks before/after rates for patch 02 (see §2).
