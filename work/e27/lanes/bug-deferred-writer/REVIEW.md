# Review: bug-deferred-writer (read-only review)

Verdict: **integrate** (apply exactly one of 0001 or 0001b; conflicts with runs-flake FINAL/01).

- Applies: `git apply --check 0001-product-fix.patch` OK on current tree. 0001b fails on HEAD as expected (it needs FINAL/01 first); not re-verified on top of FINAL/01.
- Scope: product fix is allowed for this lane. Touches only src/Reimagined.Runs/SaveStore.cs and tests/Reimagined.Runs.Checks/PersistenceChecks.cs.
- Default-off: not switchable, deliberately. Hot path (save exists) costs one File.Exists; restore only on exact signature (no save + .previous + .tmp). Justified for a data-loss bug.
- Paths/network: no absolute user paths, no network in the patch; stderr log line only.
- Names/web values: none (no TC names, no web-sourced values), so the TC spot-check does not apply.
- Tests assert: new deterministic InterruptedReplace check (Equal/True on restored value, tmp/restore cleanup, no resurrection of a deliberately removed save); CrashKills now requires survived >= lastDurable after restore. The test is not relaxed.
- STATUS honesty: claims are labelled MEASURED/INFERRED/OPEN. Logs present (before 37/72 failed, after 0/72; full Runs.Checks 38 passed). I did not rerun suites; I checked that the logs exist and that the patch hash starts d0559641 as claimed.
- Notes: `Directory.EnumerateFiles(folder, name + ".*.restore")` deletes leftovers only when the save is absent. Do not apply work/codex/test-fixes/runs-timing.patch. chara_lobby.py has the same rename pattern and is not fixed here (OPEN).
