# Review: c5-sb-optional (read-only review)

Verdict: integrate (optional nit below).

- `git apply --check` OK. The patch adds 45 new files, all under data/original-client/quests/e27-sb-optional/. It modifies nothing else.
- The lane is inert: 0 quests registered, the 20 drafts are `registered:false` and `enabled:false`, and the data files are not loaded. The 20 draft definitions are not enabled by anything.
- The patch has no network or process code (check.py imports json, sys, re, glob, math, pathlib). It contains no user-home paths or private data.
- The only absolute path is the TC install path in the `installedBuild` string of register.json and inventory.json. It is a read-only reference, so this is a nit.
- Spot-check: 14 sampled quest names matched the Quest sheet verbatim, including names with a leading space. The 14 issuer names matched ENpcResident verbatim.
- Nothing was copied from work/codex. STATUS marks the Codex optional list 要改 and does not apply it. Other lanes own the reward and system rules, so this lane carries only blockers.
- Nothing multi-human. STATUS is honest: no client play and no server were run, and the data is labelled engineering only.
- Not verified: I did not run check.py or test_check.py (no suites). I rely on STATUS for the 27/27 result, with 24 negative mutations.
- Nit: `edit*.py` in the lane folder are scratch files from HEAD. They are not in the patch and can be dropped.
