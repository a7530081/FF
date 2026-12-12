# Review c5-shb-jobs (read-only)
Verdict: integrate (inert data only; re-run `git apply --check` at integration time).
- Patch applies (rc 0 at HEAD b0bd7137); all 81 new files are under data/original-client/quests/e27-shb-jobs/ and data/original-client/e27-shb-abilities/; no true registered/enabled flags; register empty; no absolute user paths; no network/process code in the patch (git subprocess only in the out-of-patch builder).
- Spot-check: 17 names (AST/BLM/WHM actions and traits, PLD/GNB/DNC/BLU quests, 重劈, 黃金鬥士) found in local TC-derived data/jobs/generated and data/story. Checkers assert via exit/raise with mutation tests.
- Notes: overlap with c5-shb-optional (7 draft ids) is declared; integrate only this lane's set. Quests registered: 0, so it is data only. Combat implements 4 of 91 actions; STATUS.md says so honestly.
