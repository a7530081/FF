# REVIEW c5-dt-jobs (read-only review)

Verdict: **integrate**

- `git apply --check` OK. 72 new files, 0 deletions; all under `data/original-client/quests/e27-dt-jobs/`, `data/original-client/e27-dt-abilities/`, `tools/original-client/quests/e27_dt_jobs/`.
- Inert: `register.quests` empty, drafts `registered=false enabled=false`, no hook, nothing reads the data.
- No absolute user paths or private data. The only process code is `test_check.py` running `check.py` with the local Python (no network).
- Names: 180/180 ability names equal `data/jobs/generated/*/actions.json` (0 mismatches, 0 missing). Quest names 70358, 70360, 70363, 70367, 70368, 70376 and 70384 were found verbatim in `data/original-client/catalogue/job-quests.json`, `data/story/scenes/<id>.json` or `data/jobs/job-quests.json`. Genre and category names were also read from the drafts. Enemy names are left open and none are invented.
- No second rule set: abilities are a table only, and no value was taken from `work/codex` (only an id cross-check). No multi-human features.
- Checker and tests assert (`sys.exit` on problems, 16 mutations rejected, as claimed by the lane). I did not re-run them.
- STATUS.md is honest: engineering data only, 0 of 180 implemented, quests 接 0 / 要改 7 / 先留 40.
- Minor, non-blocking: the 7 名 在 要改 still carry the blockers listed. The quest-name check relied on grep, not the Quest sheet itself.
