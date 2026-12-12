# runs-flake FINAL (2026-12-12, against HEAD 26eea7f6)

## Verdict
**ready**. Apply all three patches. Per patch (details in `../REVIEW.md`):
- **01 ready.** Product fix in SaveStore.cs, no switch. The lock discipline was verified in code.
- **02 ready, compiled only.** It has never been executed anywhere. Run Server.Checks story first on integration.
- **03 ready.** Test-only. The known `cpu-mean-only` limitation is described in REVIEW.

## Version chosen
- There is no Codex takeover2 version (`work/codex/takeover2/runs-flake` is absent).
- `work/codex/test-fixes/runs-timing.patch` was rejected. It relabels the crash-kill check as timing-sensitive, which would hide the data-loss bug that 01 fixes.
- The patch content is the lane's own. I regenerated it from a scratch apply on HEAD with LF line endings. The +/- lines are identical to the lane patches. The lane patches carried CRLF content and failed on the LF blobs.
- The lane's STATUS was written against base f2baac1.
- Neither WAVE*-SUMMARY.md file has a row for this lane.

## Files the patches change (none are new files)
| Patch | sha256 | Files |
|---|---|---|
| `01-savestore-interrupted-replace.patch` | e2038dbe...c8db | `src/Reimagined.Runs/SaveStore.cs` (adds `RecoverInterruptedReplace`, called from `Load` and from `OpenDeferred` before stale tmp files are deleted)<br>`tests/Reimagined.Runs.Checks/PersistenceChecks.cs` (new check `load_restores_a_save_left_between_the_two_renames_of_file_replace`; CrashKills counts `killsBetweenReplaceRenames`) |
| `02-story-quest-spawn-kill-sampling.patch` | 7bb89ab7...46fd | `tests/Reimagined.Server.Checks/StoryChecks.cs` |
| `03-combat-totorak-tick-timing.patch` | bf2fcee6...1cda | `tests/Reimagined.Combat.Checks/TerritoryChecks.cs` |

`git apply --check` passes from the repo root for each patch alone and for all three together.

The `scratch-totorak-driver.*.txt` files are the scratch-only driver used below. They are not part of any patch.

## Hooks the integrator must add
None. The patches edit the call sites directly.

Separate documentation change for the writer: docs/server-v31.md:105 and docs/run-system-v31.md:72 call File.Replace an "atomic replace". It is two renames, and Load now restores `.previous`.

## Switch
None. 01 is inert unless a specific three-file signature is on disk: no save, a `.previous`, and a `<save>.*.tmp`. Before this patch, that same state lost the whole save on the next write.

## What it would make playable
**0 quests.** What it adds:
- Save durability: a crash between the two renames no longer resets the career.
- Two suite flakes are removed.

Live measurement still open: has any real save been found in that state? A read-only listing today shows that `state/original-client` and `state/original-client-runs` both have `careers.json`, `.previous` and `.lock`, and no `.tmp`. So neither save is in the signature now.

## Checks run
Scratch tree from `git -c core.autocrlf=false archive HEAD` (src, tests, config, docs, data/jobs, plus a copy of `evidence/client/creation/tc-hairstyle-acquisition.json`), built with work/engine_route/dotnet and a private `--artifacts-path`. Each check ran once, with no CPU burner and no parallel stress, because the live session is running.

| Check | Result |
|---|---|
| Build Runs.Checks, Server.Checks, Combat.Checks with all three patches | 0 warnings, 0 errors |
| Runs.Checks, full suite, once | **38/38 pass** (37 plus the new check). The new check logged 2 `[save-store] … restored from career.json.previous.` lines. `killsBetweenReplaceRenames` was 0 this run, because the window is only hit under load. |
| Toto-Rak tick check: patched TerritoryChecks.cs through the scratch driver, catalog from scratch, pack and config read in place from the repo (read-only), 5 iterations | **5/5 pass**. All judged `wall-mean-and-p99`. Pack mean 0.10-0.16 ms, p99 0.22-0.49 ms, CPU share 0.91-1.04. |
| Load and failure-rate numbers (before 13/65 failed, after 0/65; HEAD 3/20 vs patch 0/20) | From the lane's earlier runs: `../logs/*.log` and `../STATUS.md`. Not repeated here. |

Not run:
- **Server.Checks StoryChecks (02):** compiled only. It reads `state/conversion-cache/field-hunts` (StoryChecks.cs:36, verified), which may not be copied to scratch, and it writes evidence/ into the project root (StoryChecks.cs:1363-1367). Running it in-process is possible without a listener (`FFXIV_SERVER_CHECKS_ONLY_STORY=1 FFXIV_SERVER_CHECKS_IN_PROCESS_ONLY=1`; otherwise Program.cs:110 starts a server). That needs a project root that may be written.
- run-suites.sh.

## Conflicts with other lanes
None. No patch under `work/e27/lanes/*` (including `FINAL/`) or `work/codex/takeover2/*` touches these four files (grep).
