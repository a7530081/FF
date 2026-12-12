# Lane duty-1 STATUS (2026-12-12)

Duties (first six in work/e26/plan/duty-bosses.md order): CFC 6 (1040), 8 (1041), 57 (1046), 11 (1042), 58 (1047), 15 (1043).

## Patch
`duty-1.patch` (8 new files, `git apply --check` from repo root: passes). Nothing in the main tree was touched.
- `data/original-client/duties/e27-1/{6,8,57,11,58,15}.json`: duty facts (party size, roles, level, level sync, time limit, unlock quest), final-boss BNpcName binding, base/placement evidence kept apart, quest-step clear sequence copied from `result-contracts/N.json`, presentation flow (win BGM, banner icon, coffer markers, exit object), explicit OPEN list.
- `tools/e27/check_duty_bosses.py`: checker (displayed name == BNpcName Column0 of the bound row, same rule as tools/job_audit/check_enemy_names.py; base exists, rank 2, not a ModelChara 480 helper; placement instance ids exist in the repo encounter file; consistent with result-contracts; registered/finalDeathBinding stay off).
- `tests/E27Duty1/test_duty_bosses.py`: 6 tests (current data passes; default-off; OPEN holds; 3 negative cases).

## Switches
All inert: every file has `registered:false`, `completion.registrable:false`, `finalDeathBinding:null`. Nothing reads the folder yet.

## Result per duty
| CFC | name row | status | base | note |
|---|---|---|---|---|
| 6 | 422 阿芒迪娜女士 | BOUND-CANDIDATE | 14504 (observed, MC 18 rank 2) | legacy 255 same model; placement 3632938 legacy tier |
| 11 | 1680 足枷冰龍 | BOUND-CANDIDATE | 1455 (MC 231 rank 2) | 1456/434/9020 rejected for death credit |
| 57 | 1801 泰坦 | CANDIDATE | 246 (MC 306 rank 2) | name chosen by text/observation; 434 helper |
| 58 | 1644 迦樓羅 | CANDIDATE | 239 (MC 303 rank 2) | 1570 helper |
| 8 | 1279 阿傑特 | OPEN (hold) | none chosen | 428/429/989/14533 all candidates |
| 15 | 2118 莉維亞・薩斯・尤尼烏斯 | OPEN (hold) | 14542 candidate only | multi-stage, terminal actor/phase unproven |

## Evidence labels
- MEASURED (run this session): BNpcName 422/1279/1801/1680/1644/2118 texts; BNpcBase to ModelChara and rank for 14504, 255, 14533, 428, 429, 989, 246, 434, 1455, 1456, 239, 1570, 14542, 1438, 2027; InstanceContent Column38 for rows 6/8/11 = 422/1279/1680; placement instance ids present in spawns/encounters/{1040,1041,1042,1043,1046,1047}.json.
- NEW FINDING vs duty-bosses.md section 2.5: InstanceContent Column38 is NOT 0 for 57 and 58 (6089, 6910). They resolve to unrelated BNpcName texts (保鑣; 直言不諱 赫羅德里克), so for trials Column38 is not a boss link. Names for 57/58 stay candidate.
- INFERRED: terminal bases, legacy placements for 7.3, renumbered bases.
- OPEN: death -> duty clear trigger (all six); ilvl requirements (not read, not rescanned); entrance arrival position; clear banner row/duration per duty; chest loot table and distribution; exit flow; whether the nameplate shows the sheet name.

## Run
- `work/original-client-study/venv/Scripts/python.exe -I -B -X utf8 tests/E27Duty1/test_duty_bosses.py` in a scratch tree holding the patch files, local_excel.py and copies of the six encounter files and six result contracts: 6 tests OK. Checker: 6 checked, 0 issues.
- Not run: any .NET build, game, server, run-suites, or tools/job_audit/check_enemy_names.py itself (it does not read data/original-client/duties; this checker is the equivalent). Not applied to the main tree, so the in-repo run is untested.

## Live-session questions
Final authoritative actor Name/Base/spawn id at death and quest step change for each duty (8 first); client nameplate text; clear banner/sound/chest/exit/return reward sequence; whether Duty Support lists these duties.
