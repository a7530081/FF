# duty-3 lane: CFC 79, 59, 60, 61, 84 (last five in work/e26/plan/duty-bosses.md section 3 table order)

Patch: `duty-3.patch` (new files only; `git apply --check` from repo root passes against HEAD f2baac1 with the writer's tree as of 2026-12-12).

## Files (all NEW)
- data/original-client/duties/e27-3/cfc-{79,59,60,61,84}.json: registration + completion-condition data (party size, roles, level sync, time limit, unlock quest and its requirements, boss name/base/model binding, rejected helpers, observed adds, clear sequence, win BGM, chest markers, exit object, rewards, OPEN list).
- tools/duty_audit/check_e27_3_duties.py: checker (BNpcName text verbatim from the TC sheet via tools/job_audit/local_excel.read_sheet, same rule as check_enemy_names.py; BNpcBase -> ModelChara -> model path; helper = ModelChara 480; cross-check with duties/cfc-N.json and result-contracts/N.json; inert-state invariants; `--selftest` = 6 negative controls).
- tests/Duty3E27/test_e27_3.py: unittest wrapper.

## Switches
Nothing reads these files yet. Every file says registered=false, clear.finalDeathBinding=null, clear.trigger="OPEN"; the checker fails if that changes. Nothing is wired into the front or the .NET rules.

## Per duty (MEASURED = TC sheet row / local file; INFERRED; OPEN)
| CFC | Boss row | Base (candidate) | Clear sequence | Verdict |
|---|---|---|---|---|
| 79 真 濕婆殲滅戰 / 377 | 2994 濕婆 (text also on 9353, not observed here) | 3100 (MC 312, rank 2); helpers 3105/3106/3107 (MC 480) rejected | [4] from result-contracts/79.json (quest 65620 todo 3 completesSeq 4, territory 377: MEASURED in quest projection) | name candidate, trigger OPEN |
| 59 真 伊弗利特殲滅戰 / 292 | 1185 伊弗利特 (also 9288) | 209 (MC 304); helper 434 | [] OPEN: 65899 lists 59/60/61 only as Quest.InstanceContent, no result row | closed |
| 60 真 泰坦殲滅戰 / 293 | 1801 泰坦 (also 8350) | 247 (MC 306); helper 434; 1802 泰坦的核心 is not terminal | [] OPEN (as 59) | closed |
| 61 真 迦樓羅殲滅戰 / 294 | 1644 迦樓羅 (also 7893, 9287) | 242 (MC 303); helpers 1571/1572; adds 1645-1649 | [] OPEN (as 59) | closed |
| 84 那布里亞勒斯討伐戰 / 426 | 3287 那布里亞勒斯 (unique text, name CONFIRMED) | 3649 (MC 547); helper 434 | [3] from result-contracts/84.json (65905 todo 2, 5010000, territory 426; 5020000 rows excluded) | base candidate, trigger OPEN |

Common (from the cfc files, sheet values): 8 players, 2 tank/2 healer/2 melee/2 ranged (order INFERRED), level 50, sync 50, 60 min, undersized allowed, no DawnContent row (entry via Duty Finder or quest; AI party recruited and released). Entry requirement = unlock quest + its `requirements` (previous quest, class level 50) copied from data/story/msq/quests/<id>.json (59/60/61 share quest 65899).

Chest/exit/clear flow: win BGM 18 and chest markers/exit object copied with their original tiers; 84 has no chest marker and 59/61 no observed exit object (kept OPEN); clear image/cutscene row INFERRED; coffer distribution and returned-reward receipt are not wired. Placement is observation_cluster only (0 native BattleNPC placements, per Codex native audit); legacy placement ids quoted from duty-bosses.md, not re-read.

## Ran
- In a scratch copy outside the repo (Python venv `-I -B -X utf8`): checker 5 files, 0 issues; `--selftest` 6/6 negative controls detected; unittest 3/3 OK. `git apply --check` OK (writes nothing).
- Not run: .NET, any server, the game, run-suites, the repo-wide check_enemy_names.py (it does not scan duties/).

## Not claimed / for a live session
1. Final actor Name/Base/spawn id at death and the quest-step change in the same session, per duty (79 3100 vs helpers; 84 which arena holds 3649).
2. 59/60/61: what ends the fight and whether anything advances (no quest row); must not advance 65899.
3. Client nameplate shows the sheet name; clear image/sound, chest, exit, return reward.
4. Whether the loader should later skip `duties/e27-3/` (it is not named cfc-N.json so index loaders keyed on that pattern should ignore it; unchecked).
