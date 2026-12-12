# tool-walker: READY

**Verdict: READY** as an engineering tool, with its baseline.
- Patch: `tool-walker.patch` (new files only, `git apply --check` passes, checker 14/14).
- Baseline: `baseline.md`, against HEAD c40df4f4.

**Switch.** None in the product. The walker runs only when called with a built DLL (`--dll` or `WALK_ARR_DLL`); otherwise it prints SKIP and exits 0. Profiles are `--profile live3` (default), `all-on` and `default`. `--no-aids` stops at the first break.

**What it unblocks.**
- A repeatable, data-driven gap list for "all of 2.0 playable". Each run reads the catalogue the host loaded (`<state>/quest-trial/playable.json` or `playable.json`) and the target lists from msq-arr.json and class-*.json, so new registrations show up with no walker change.
- First normal-flow breaks by city: Limsa 65643 not registered; Ul'dah 66086 quest battle not served; Gridania 65981 not registered.
- EXP shortfall per level gate.
- Kill-step stalls.
- The job-change gap.
- Travel legs without a zone-line or teleport route.

**Conflicts.**
- No file overlaps with replay-real-host: that lane adds tests/Reimagined.ReplayHost and work/original-client-run/*. This lane adds only tools/claude/walk_arr/*.
- It does not use replay-real-host's stdio host. It starts the unmodified `Reimagined.OriginalFront` on an ephemeral loopback port.
- No suite globs `tools/claude/walk_arr`.
- The optional hooks are in HOOKS.md.

**Limits.**
- Host protocol only. The front, markers and proximity are not exercised, and nothing is client evidence.
- The walker answers every intent with a confirm. That is INFERRED client behaviour.
- A full run takes about 55 min wall time with 8 parallel hosts.
