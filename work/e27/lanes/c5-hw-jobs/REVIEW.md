# Review of c5-hw-jobs (read-only, no suites run)
Verdict: integrate (nit: checkers default HW_EXD to the install path D:/Download/FINAL FANTASY XIV TC/...; env-overridable, read-only, no private data).
- git apply --check OK; 117 new files, 0 modifications, all under data/original-client/quests/e27-hw-jobs and data/original-client/e27-hw-abilities; no other lane patch touches them; no register entries, no hooks, no src changes (inert).
- No network code; subprocess only runs the lane's own checker in tests. 16 random names (actions, quests, enemies) all found in local sheet-derived data; checkers re-read Action/Quest sheets and mutation suites assert; STATUS.md is honest (static data only, 0 registered, 120 abilities unimplemented). Codex used as clue only; no multi-human content.
- Note for integrator: do not also merge Codex job-quests data for MCH/DRK/AST (duplicate inventory).
