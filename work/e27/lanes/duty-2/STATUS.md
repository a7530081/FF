# e27 lane duty-2

Selection: the 17 candidates in the order of work/e26/plan/duty-bosses.md section 3 are 6, 8, 57, 11, 58, 15, 16, 830, 27, 32, 72, 77, 79, 59, 60, 61, 84. "Middle six" taken as positions 7-12 (16, 830, 27, 32, 72, 77), assuming a 6/6/5 split. If the intended split is 5/6/6 (positions 6-11: 15, 16, 830, 27, 32, 72) then cfc-15 is missing here and cfc-77 is surplus; ask the orchestrator.

## Patch
`duty-2.patch` (new files only, `git apply --check` passes at repo root, 0 hunks touch existing files):
- data/original-client/duties/e27-2/cfc-{16,27,32,72,77,830}.json: registration + completion data. Every file has enabled=false, registered=false, finalDeathBinding=null, completion.requires = final-boss-death OPEN. Nothing reads these files; inert until a writer registers them.
- tools/job_audit/check_duty_bosses_e27_2.py: name verbatim vs BNpcName Column0, base vs BNpcBase (ModelChara Column3, rank Column10), helper ModelChara 480 rejection, default-off, party arithmetic, cross-check with cfc-N.json when present.
- tests/E27Duty2/test_e27_2.py: 7 tests (clean pass, held states, helper/phantom/name/enabled/conflict negatives).

## Per duty
- 16 蓋烏斯・范・巴艾薩 2136 confirmed (ContentTodo 32915), body 14453 candidate, 4 players, sync 50, quest 70058 seq2. registered-inert. Phantom 11285 bases 14454/14455 (same ModelChara 3572, rank 0) and 410/1441/2032/9020 rejected.
- 27 芬里爾 3044 confirmed (ObjectiveEnd 6804), body 14713 candidate. registered-inert. Quest 65611 seq4.
- 32 幻龍米德加爾特 3374 candidate, body 14634. registered-inert. Quest 65902 seq3.
- 77 拉姆 2832 candidate, body 2987 (2988 helper rejected). 8 players. registered-inert. Quest 69421 seq5.
- 72 利維坦: HELD. Name 2550 vs 2505 conflict, bodies 2663/2695 identical rows.
- 830 究極武器 2137 confirmed name: HELD. Bodies 14587/14592 (14592 INFERRED terminal), clear may be scripted end.

## Evidence labels
MEASURED: sheet names/base/ModelChara/rank (re-read by the checker), cfc-N.json sheet values, result-contracts. INFERRED: terminal body choices, role order, cutscene meaning, INSTANCEDUNGEON# as unlock. OPEN: every death-to-clear trigger (no local source), placement (0 native; observation/legacy only), arrival PopRange, chest/clear-image/exit/return flow for all six (layout markers only; 830 coffer markers duplicate the 1044 rows and were dropped), 32 nameplate may show ???.

## Run
- git apply --check on repo root: OK. Applied into a scratch copy (only build_job_trials.py + local_excel.py copied): 7/7 tests pass, checker 0 issues for 6 duties, plus cross-check against the main-tree cfc files: 0 issues.
- Not run: any game, server, dotnet, run-suites, check_enemy_names.py (does not cover these files).
- Dependency: data files are self-contained; the checker's cfc cross-check is optional (cfc files are untracked in the writer tree).

## Live questions
Final actor Name/Base/spawn id at death and quest step change per duty (72 and 830 first); 32 nameplate text; 830 clear timing; chest/exit/return flow; 72 live name row.
