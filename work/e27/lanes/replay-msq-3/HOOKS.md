# HOOKS replay-msq-3

The patch adds 104 new files and edits nothing. It needs no hook to be inert: nothing in src/ or work/original-client-run/ reads `tests/fixtures/e28-replay/` or `tools/replay-msq-3/`.

Optional one-line hooks for the integrator:

1. Checker in a suite (any shell runner; do not add to run-suites.sh unless wanted):
   `work/original-client-study/venv/Scripts/python.exe -I -B -X utf8 tools/replay-msq-3/check_fixtures.py --repo-root .`
   Exit 0 = fixtures are consistent with the catalogue and `data/story`. Tests: `... -m unittest discover -s tools/replay-msq-3 -p test_fixtures.py` (about 7 s, offline).
2. Walker consumers (tool-walker / replay-real-host) load a fixture with `json.load` and may import `check_fixtures` (`op_key`, `walk`, `perfect_run`). One line: `sys.path.insert(0, "tools/replay-msq-3"); import check_fixtures`.
3. After the writer or any lane changes `definitions-e25d.json`, `playable.json` or a quest definition in the range, regenerate: `build_fixtures.py --repo-root . --out <empty scratch> --lanes work/e27/lanes`, then copy over `tests/fixtures/e28-replay`. `REPLAY_MSQ3_REBUILD=1` in the test run reports staleness.
