# Review gap-data-6 (read-only)
Verdict: integrate-after-fix (minor).
- git apply --check OK; 13 NEW files only, all under data/original-client/quests/e27-gap-data-6/; nothing registered in shared lists (inert); all quests stay closed.
- Spot-check vs local TC exd (11 quests): quest names verbatim; ENpcResident names for 17 actors verbatim (1034221 empty as claimed); Level rows for 5589315/4259227/1673081/4264514/4250774/4074126 match territory/type/object; BNpcName 1177/3118/3185 verbatim; headScene ids exist in data/story/scenes for all 11 quests.
- Checker has 38 assertion paths (bad()), mutation-tested per STATUS; STATUS.md is candid (CANDIDATE/OPEN, nothing run live, enemy-name check not run).
- Fixes: (1) two absolute D:/Download/... paths (a ref string in 65684 data and EXD constant in checker) - make relative/configurable; (2) integrator must resolve overlaps with gap-cap-4 (65798/65993/69398), gap-data-4 (69398), gap-unlock-1 (66060) and the 75 vs 85-entry partition mismatch with gap-data-4; (3) scenes/<id>.json maps not regenerated; run check_enemy_names.py after merge.
