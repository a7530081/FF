# Review c5-sb-jobs (read-only)
Verdict: integrate (optional nit below).
- Patch: `git apply --check` OK; applied to scratch repo: 110 new files, 0 modifications, all under data/original-client/quests/e27-sb-jobs and data/original-client/e27-sb-abilities.
- Inert: register.quests empty, all definitions registered:false/enabled:false; nothing reads the folders.
- Checker re-run on applied tree: PASS; --negative 12 mutations all caught (asserts sheet names/levels/recast, blockers, no registered quest).
- Spot-check: 12 quest names (e.g. 成為赤魔道士, 影隱忍法帖, 漆黑的巨龍) and BLM actions (魔紋步, 超雷電, 三連詠唱, 穢濁) are TC text; checker verifies NPC/Action/Trait names against the installed sheets. Enemy names left OPEN, none invented.
- No network/process code beyond a read-only `git` call in the builder (not a test). No multi-human features. STATUS.md matches (150 = 89 files + 61 held; 接0/要改3/先留147).
- Nit: install path D:/Download/FINAL FANTASY XIV TC appears in a docstring and an installedBuild string (no user name/private data); acceptable, could be made relative.
- Note: tracks Codex job-quests as clue only; do not also merge Codex job-quests.patch for these ids.
