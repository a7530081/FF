# REVIEW xdef-sb-1 (read-only review, 2026-12-13)

Verdict: integrate (data only, after blk-npcs-sb is applied first).

## Checked
- `git apply --check xdef-sb-1.patch` from repo root: OK. sha256 matches READY.md (e24f85a1...).
- 85 `diff --git` entries, all `new file mode 100644`, all under `data/original-client/quests/e28-xdef-sb-1/`; nothing existing edited.
- Inert: no code reads the folder, no register hook; HOOKS.md says so and check.py scans top-level front/rules code for references.
- No absolute user paths or user names in added lines (the only regex hit was an `assert rc == 1, f"...:\n..."` string).
- Spot-check of 12 quests (67982 67984 67986 67990 67998 68003 68005 68007 68010 68015 68016 68490): name, level, previous and issuer/receiver ENpc id and TC name equal data/story/msq/chain.json and data/story/quests/quests/<id>.json (local-sheet derived). Kill bindings 68015 8029 -> BNpcName 6721 凶猛的牛鬼, 68490 7447 -> 5700, 7450 -> 5703 carry nameStatus bound-text-macro with the Quest sheet TODO text row as evidence.
- Counts recomputed from the patch: 11 quests with an empty open list; open items 221 = scene-pin-open 198, step-completion-open 11, kill-name-open 7, quest-battle-data 3, kill-placement-open 2. Matches STATUS.
- Nothing invented: unknown data is left as open items. Unbound kill names stay unbound. Inferred values (21 level-less NPC targets, zone-arrival capability, journal key mapping) are labelled INFERRED. Community observations are labelled reference-derived. No web page used (STATUS says so).
- Tests: test_check.py plants 16 mistakes and asserts each is caught (`assert rc == 1`); check.py validates against chain, sheets and NPC tables.
- STATUS is honest: states nothing was played, and what was not run (.NET, suites, check_enemy_names.py).

## Caveats (not blockers)
- Not independently re-read from the raw TC EXD sheets; checked against the repo's derived story records, which the builder also reads. Potencies, recasts and unlock levels do not apply to this lane (quest data only).
- I did not execute check.py or test_check.py (no-suites rule); results are the lane's own claim.
- `npcTable.status = ok` claims need blk-npcs-sb applied first; blk-npcs-shb/ew/hw also write npcs/612, 621, 635 (pick one per file).
- Run tools/job_audit/check_enemy_names.py after merge (lane did not).
- 68498 is double-listed by x-sb-3 and x-sb-4, outside this slice; the lane records it.
