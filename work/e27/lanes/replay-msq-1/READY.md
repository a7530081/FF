# READY: replay-msq-1

**Verdict: ready as data plus an engineering checker.** Inert: 77 new files, nothing existing edited or referenced.

- Switch: none. The files do nothing until a walker reads `tests/fixtures/e28-replay/msq-1/`.
- Unblocks: per-quest assertion for the first 72 2.0 main-story quests (orders 1-72) by tool-walker / replay-real-host, in the same format as `msq-2`.
- Apply: `git apply work/e27/lanes/replay-msq-1/replay-msq-1.patch` (checked with `git apply --check`, passes).
- Conflicts: none by path with replay-msq-2 (own folder `msq-1`, own tool names `*_msq1.py`). A later walker lane that creates `tests/fixtures/e28-replay/` files of its own does not collide unless it reuses these names.
- Known limits: see STATUS (7 steps without a completing action, 1 unnamed event enemy, 8 quests whose unmerged lane overlays differ). No client behaviour is claimed.
