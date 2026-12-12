# bug-deferred-writer: hooks

There are no one-line hooks to add. `0001-product-fix.patch` changes the two call sites directly:
- `SaveStore.Load` calls `RecoverInterruptedReplace()` first.
- `SaveStore.OpenDeferred` calls it before it deletes stale `.tmp` files.

The new check is registered inside the same patch: `PersistenceChecks.Run` gains the line
`check("load_restores_a_save_left_between_the_two_renames_of_file_replace", () => InterruptedReplace(project));`

Apply exactly ONE of these, from the repo root:
- `git apply work/e27/lanes/bug-deferred-writer/0001-product-fix.patch` if `work/e27/lanes/runs-flake/FINAL/01-savestore-interrupted-replace.patch` has NOT been applied yet. 0001 is a superset of FINAL/01 and replaces it.
- `git apply work/e27/lanes/bug-deferred-writer/0001b-delta-on-top-of-runs-flake-FINAL-01.patch` if FINAL/01 is already in the tree.

After applying, run Runs.Checks once. Expect 38 checks: the existing 37 plus `load_restores_a_save_left_between_the_two_renames_of_file_replace`.

Not hooks, but the integrator should know these (none of them are in this lane's patch):
- `work/original-client-run/chara_lobby.py:105-114` `read_careers` opens careers.json with no lock and returns `{}` on `OSError`. It can briefly see "no careers" during the normal two-rename window, without any kill. See STATUS.md section 4.
- `work/original-client-run/chara_lobby.py:226-237` `CharaStore.save` does the same two-step rotation in Python. It has no fsync and no restore on load, and the constructor at :212-224 seeds a fresh store when the file is missing. See STATUS.md section 4.
- docs/server-v31.md:105 and docs/run-system-v31.md:72 call File.Replace an "atomic replace". The same documentation note was already given by the runs-flake lane.
