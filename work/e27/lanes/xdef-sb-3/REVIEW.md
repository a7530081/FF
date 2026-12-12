# REVIEW xdef-sb-3 (read-only review, 2026-12-13)

Verdict: integrate-after-fix (minor, none blocking data).

## Checks
- Applies: `git apply --check` OK; also applied into an empty scratch repo (outside the project). 
- New files only: 85 `new file mode`, 0 deletes/renames/edits, all under `data/original-client/quests/e28-xdef-sb-3/` (44 top-level incl. register.json, check.py, test_check.py; 41 scenes). Nothing outside data/.
- Inert: register `registered/enabled/live` false; no recursive loader found in `src/Reimagined.Runs` or `work/original-client-run/*.py` (only fixed-path reads). Needs blk-npcs-sb applied first (HOOKS.md says so).
- Absolute user paths: no `C:/Users`, no username. One default `D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd` in check.py (read-only install path, overridable by `--exd` / env). Minor: prefer repo-relative or env-only.
- Spot-checks vs local data (data/story/quests/quests/<id>.json, built from installed TC sheets): all 41 quest names match; issuer id/name/Level row and receiver id match for all 41 (0 mismatches); levels equal classJobLevel for 12 sampled (68052 66, 68056 67, 68075 68, 68082 69, 68089 70 ...); NPC names (飛燕, 其日娜, 阿爾菲諾, 伐折羅, 莉瑟, 勞班, 梅・娜格, 阿莉塞, 皮平) are verbatim TC rows. No potencies/recasts/unlock levels apply (quest data only).
- Web-informed parts: STATUS says web not used; AkuTrack observation binding (8 kill names) is labelled reference tier, nameplate check OPEN; IsAcceptEvent pin rule and EObj containment/proximity labelled INFERRED. Honest.
- Nothing invented: unknown scene pins (67), kill names (12), EObj placements (2), duty bosses (2) are left as explicit open items instead of guessed.
- Tests: test_check.py runs real data plus ~40 in-memory mutations (name, level, previous, issuer/target names, Level row, scene pins, kill names, capabilities, slice ids) and each must be reported; real asserts. I did not run them (no suites rule).
- STATUS honest: states nothing played, no .NET, no check_enemy_names.py, measured against a dirty working tree.

## Issues to fix / note
1. 68498 is defined by both this lane and xdef-sb-4 (floor vs divmod slicing mismatch). Integrate only one copy; this lane's has the receiver as EObj. Resolve the slice boundary mismatch when integrating sb-4.
2. Remove or relativise the hard-coded D:/ default in check.py.
3. Before integration, rerun check.py/test_check.py after blk-npcs-sb is applied, and run `tools/job_audit/check_enemy_names.py` once any kill binding is consumed; 8 AkuTrack-bound names are international-client observations, not verified TC nameplates.
4. 23 of 41 quests carry open items (83); "READY" means data-only, not playable.
