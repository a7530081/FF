# Review job-SMN (read-only)
Verdict: integrate.
- `git apply --check` OK; 15 new files only (11 quest json, index, register, tools/e27-job-SMN generator, tests/e27-job-SMN checker); no existing file touched, playable.json unchanged.
- Inert: nothing reads the data folder; register.json `register: []`, 11 held.
- No absolute paths, URLs, sockets; only subprocess is the checker invoking its own generator via sys.executable (local, deterministic regen compare).
- Names: all 186 name/title strings in the quest files found verbatim in class-ACN-SMN-SCH / definitions-e25d / coverage-arr-e25d / quest-battles / duties data (substring check, 0 missing). QB enemy names labelled "reference candidate only".
- Values copied from sheet-derived files; checker asserts name/level/previous/issuer/receiver/steps/reward/EXP/items/capabilities/held-vs-register and byte-identical regeneration.
- STATUS.md honest: static only, checker run on scratch, nothing run in client/server. I did not re-run the checker (read-only rule).
- Minor note: reward/QB-duty files cfc-56..61 etc. live in untracked data/original-client/duties; checker needs those present in the tree (some are still untracked in git status).
