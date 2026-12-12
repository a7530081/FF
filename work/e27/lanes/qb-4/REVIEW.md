# Review: lane qb-4 (2026-12-12, read-only)

Verdict: **integrate**

## Checks
- `git apply --check work/e27/lanes/qb-4/qb-4.patch` from repo root: exit 0. 27 `--- /dev/null` hunks, all new files: `data/original-client/quest-battles/e27-4/qb-{76..86,89..101}.json` (24), `e27-4/register.json`, `tools/quest-battles/e27_4/{build,check}.py`. No existing file edited.
- Inert: no file under src/tools/data references `e27-4`; every battle `status: closed`, `instanceMode.enemiesSpawn: false`, `register.playable: []`, 0 `bound` rows.
- No network/process code (no socket/subprocess/urllib/http/os.system/Popen in the patch).
- Paths: no user-home paths or private data. The only absolute path is the read-only TC install sheet dir `D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd` (in build.py `TC_EXD` and in evidencePaths). Same convention is already committed in 33 data files (e.g. data/jobs/rotations/*.json), so acceptable.
- Names verbatim: applied the patch into a scratch repo and read BNpcName.Singular independently via `work/quest-data/common.py` + `state/test-work/story-schemas/BNpcName.yml`. 16 distinct candidate ids sampled across QB76-86, all match exactly (e.g. 2104 紅蓮之楔, 2211 黑色召喚士, 1451 光靈, 1650 提燈怪流浪者, 104 鳥人敏捷戰士, 1417 賽蓮, 1402 伊弗利特-艾基, 2199 被魅惑的領航員, 1885 沒落的海盜槍術士, 174 守衛軍狼, 1927 古代橡樹妖, 1971 冰磧魔像). The sampled enemies' Level rows are Type 9 with Object == the file's bnpcBaseId.
- Values cited: QuestBattle.LevelSync matched the sheet for all 24. TimeLimit is 30 for all 24 in the sheet and in the files, and the unit is labelled INFERRED. Victory/defeat/timeout is labelled 改編. Start/prompt gaps are OPEN. Nothing invented was found.
- Checker asserts real things: split membership, file set, closed/spawn flags, candidate text == TC sheet, Level Type/Territory/Object, TerritoryType<->CFC cross-ref, LevelSync, register == union of bindings; exit 1 on any issue. STATUS reports a negative test.
- STATUS.md honesty: it separates what ran (build/check, scratch apply) from what did not (check_enemy_names.py, .NET, client, LGB lookup) and lists live-session questions. Consistent with what I found.

## Integration notes (not blockers)
- Overlap: lane qb-3 states its part is QB52-QB75 (same 25/24/24/24 rule), so QB76-77 exist only in this lane. There is no duplicate and no gap.
- Schema drift between lanes: qb-4 adds `name.candidateBnpcNameId`/`candidateTextTC`, while qb-3 uses the spec section 5 row fields. The integrator should normalise both lanes before appending `bindingsForInstanceBindingsJson` to `instance-bindings.json`.
- QB90-101 (272 placements) have no name source. They stay open until L-5 or the LGB lookup.
