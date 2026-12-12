# Review: lane qb-1 (QB2..QB26)

Date 2026-12-12. Read-only review. Nothing was run in the main tree other than `git apply --check`. The patch was applied into an empty scratch git repo, and the files were read from there.

## Verdict: integrate

## Checks

- Applies: `git apply --check work/e27/lanes/qb-1/qb-1.patch` gave rc 0 against the current HEAD ba05409. STATUS.md names f2baac1, so the patch also applies on a later HEAD.
- Files: 28, all `new file`. They are 25 `qb-<id>.json` files plus `register.json` under `data/original-client/quest-battles/e27-1/`, and `build_e27_1.py` and `check_e27_1.py` under `tools/quest-battles/e27_1/`. No existing file is touched.
- Inert:
  - All 25 battles have `status: closed` and `gate.spawnable: false`. Every enemy has `bnpcNameId: null`, `displayName: null`, and none is `bound`. I checked this independently.
  - Quests.Checks reads only top-level numeric stems (Program.cs:773, `Directory.GetFiles` + `int.TryParse`).
  - No other src/tools code enumerates `quest-battles/` subfolders. QuestBattles.cs and ClientQuests.cs load `<id>.json`, and check_enemy_names.py reads `data/story/msq/quest-battles.json`.
- Private data and network:
  - There are no user-profile paths. The only absolute path is the TC `named_tables/exd` path, the same constant as `work/quest-data/common.py:15` (repo convention). It also appears in evidencePaths.
  - There is no socket, subprocess, urllib or http code. The generator writes only to the required `--out` folder (`mkdir` at line 94). The checker writes nothing.
- Names verbatim: I wrote my own spot-check, independent of the lane checker, using `work/quest-data/common.rd`. It found 0 mismatches:
  - Every distinct `nameCandidate.bnpcNameId` (about 90 ids) against BNpcName Column0, e.g. 30 = 泥土魔像.
  - All 25 `territory.placeName` values against PlaceName, e.g. 54 = 黑衣森林中央林區.
  - All 9 eventNpcs `nameTC` values against ENpcResident Singular: 伊維因, 庫普魯・叩波, 阿爾迪斯, 阿特比爾姆, 維斯坦, 銅刃團衛兵, and the two empty Singulars 1002956/1002953, which are verbatim.
- Values:
  - Every enemy and ally Level row matched the TC Level sheet's Type and Object.
  - QuestBattle TimeLimit and LevelSync matched for all 25.
  - The minutes unit, the start row, the host field and the win text are labelled INFERRED. Waves, victory and defeat are labelled 改編/OPEN. I saw no unlabelled invented values.
- Tests: the checker `--selftest` mutates the data in memory in 8 ways and expects each to be rejected, e.g. a name id on a candidate, a display name, bound without evidence, or a spawnable closed battle. I read this code but did not run it.
- STATUS.md: honest. It states what ran (generator into scratch, checker, apply --check) and what did not (check_enemy_names.py, the .NET suites, the LGB BNPC lookup), and it lists the live-session questions.

## Nits (no fix needed before integration)

1. STATUS.md names HEAD f2baac1, but the current HEAD is ba05409. The patch still applies.
2. If the coordinator splits 24/24/24/25, QB26 may duplicate lane qb-2. The integrator should keep one copy.
3. After merging, the integrator should run `check_e27_1.py --selftest`, and later check_enemy_names.py once a consumer makes the rows playable.
