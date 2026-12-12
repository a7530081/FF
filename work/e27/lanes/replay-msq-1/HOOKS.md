# HOOKS: replay-msq-1

None required. The patch adds 77 new files and edits nothing; no existing file references them (`test_inert` in the unit test checks that src/ and work/original-client-run do not mention the folder).

Optional one-liners for an integrator:
- A walker (tool-walker / replay-real-host) reads `tests/fixtures/e28-replay/msq-1/index.json`, then each `<questId>.json`, with the same code as for `msq-2`.
- Regression gate: `work/original-client-study/venv/Scripts/python.exe -I -B -X utf8 tools/e28_replay/check_msq1.py --root . --rebuild` (exit 0 = pass; reads only, writes a temp dir).
- Unit test: `.../python.exe -I -B -X utf8 tools/e28_replay/test_check_msq1.py` (the file name is not `test_*.py` inside `work/original-client-run`, so run-suites.sh does not glob it).
