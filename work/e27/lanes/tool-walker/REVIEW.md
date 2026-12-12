# REVIEW: tool-walker (read-only review)

Verdict: **integrate**

- Applies: `git apply --check tool-walker.patch` passes. The patch adds 6 new files only, all under tools/claude/walk_arr/. No existing file is edited.
- Inert/default-off: no hook is required (HOOKS.md). Without --dll or WALK_ARR_DLL the walker prints SKIP and exits 0. The checker uses a fake host.
- Paths and network: no absolute user paths found in the patch. The only socket use is 127.0.0.1 (hostlink.py). The only rmtree calls are on tempfile.mkdtemp directories.
- Names verbatim (spot-check 5 of 10; the rest are mostly ids and class abbreviations): 歡迎來到海洋之都, 大霸王樹下, 追蹤可疑者, 其名為屈伊伯龍男爵 and 冒險者入門 are all in data/original-client/quests/coverage-arr-e25c.json and coverage-arr-e25d.json. The quest ids 65643, 66086, 65981 and 69389 each have a local quest file.
- Web values: none were used (STATUS). Findings are labelled MEASURED, INFERRED or OPEN.
- Tests: the checker has 16 assert/check sites (K1-K4, W1-W9, R1) and the lane reports 14/14. I did not run it, as instructed.
- STATUS honesty: good. It says it is engineering only, lists what was not run, and says the baseline was run against HEAD c40df4f4 with the writer's uncommitted data present.
- Minor, no fix needed: the --live checker mode is unrun, and the all-on profile and --no-aids against the real host are unrun. The walker answers every intent with a confirm, which STATUS flags as an inferred client behaviour.
