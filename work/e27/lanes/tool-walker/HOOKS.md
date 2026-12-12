# tool-walker: hooks for the integrator

The patch only adds new files under tools/claude/walk_arr/. It edits no existing file.

**No hook is required.** The walker is a standalone tool. It never runs unless someone calls it with a built DLL. No suite globs tools/claude/walk_arr/: the front suites only glob `work/original-client-run/test_*.py`, and the checker is named check_walk_arr.py.

Optional one-line hooks, each a single added line:

1. `tools/claude/README.md`, as a new list line:
   `- walk_arr/: offline 2.0 chain walker over the real rules host (engineering only); see walk_arr/README.md`
2. If a suite should run the fake-host checks, which need no dotnet, no socket and no process, add this line to the suite's Python list:
   `work/original-client-study/venv/Scripts/python.exe -I -B -X utf8 tools/claude/walk_arr/check_walk_arr.py`
