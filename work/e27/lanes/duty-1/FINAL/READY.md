# duty-1 FINAL

Verdict: **ready-data-only**. The data is default-off and needs no hooks. These are engineering checks only; nothing has been seen in the client.

Version chosen: **ours**. work/codex/takeover2 has no folder for this lane, and no wave STATUS table names it (grep). work/codex/arr-base/11-instance-duty and 15-duty-coverage were not opened. The fixes from REVIEW.md are applied.

## Patch
`FINAL/duty-1.patch` (sha256 4c49d92df6460135dacc9d32725c952061249381d336176221cbde53e0469b48, against HEAD f61df076, LF only, 8 new files, nothing else touched):
- data/original-client/duties/e27-1/{6,8,11,15,57,58}.json. The data is byte-identical to the lane's duty-1.patch.
- tools/e27/check_duty_bosses.py. Fixed: TABLES = $E27_EXD or the install path. The duty tcName is checked against ContentFinderCondition Column0, and the entry quest tcName against Quest Column0.
- tests/E27Duty1/test_duty_bosses.py. Two negative tests were added (wrong duty name, wrong quest name), for 8 tests in total.

## Hooks the integrator must add
None. Nothing reads `duties/e27-1/`: DutyHost and ClientDuties read only `duties/index.json` and the `cfc-<n>.json` files it names, and no recursive enumeration of duties/ was found. The path is not git-ignored: `.gitignore:173` re-includes `duties/**/*.json`, and tools/ and tests/ are not ignored. No suite auto-discovers `tests/E27Duty1`. Note for the integrator: these tests need the installed TC sheets, or $E27_EXD pointing at a copy.

## Switch
None. The in-file flags `registered:false`, `completion.registrable:false` and `finalDeathBinding:null` are enforced by the checker.

## What it would make playable
0 after integration. The data supplements the existing tracked `duties/cfc-{6,8,11,15,57,58}.json` with the final-boss binding. Every death-to-clear trigger is OPEN.

| CFC | duty (quest, clear seq) | boss (BNpcName) | state | still needs |
|---|---|---|---|---|
| 6 | 名門府邸靜語莊園 (66337 達爾坦庫爾家的悲劇, [2]) | 422 阿芒迪娜女士, base 14504 | BOUND-CANDIDATE | live: final actor Name/Base/spawn id at death, and the quest step change |
| 11 | 對龍城塞石衛塔 (66488 石衛塔霸主, [3]) | 1680 足枷冰龍, base 1455 | BOUND-CANDIDATE | the same live measurement |
| 57 | 泰坦討伐戰 (66393 憤怒土神泰坦, [2]) | 1801 泰坦, base 246 | CANDIDATE | live name and base confirmation |
| 58 | 迦樓羅討伐戰 (66055 暴虐風神迦樓羅, [2]) | 1644 迦樓羅, base 239 | CANDIDATE | live name and base confirmation |
| 8 | 休養勝地布雷福洛克斯野營地 (66368 布雷福洛克斯的乳酪, [3]) | 1279 阿傑特 | OPEN (held) | base unknown (428/429/989/14533) |
| 15 | 神兵要塞帝國南方堡 (69409 南方堡死戰, [2]) | 2118 莉維亞・薩斯・尤尼烏斯 | OPEN (held) | multi-stage; terminal actor unproven |

Capability needed by all six: instance-duty (death -> duty clear -> quest step, clear banner and sound, coffers, exit, return reward). WAVE3 lists this as waiting-capability instance-duty. STATUS.md asks for the live measurement on 8 first.

## Current HEAD (f61df076) duty path, read from the source
`duties/index.json` lists only CFC 4, 2, 3, 56, 66 and 1, so DutyHost cannot enter any duty in this lane yet. DutyHost (src/Reimagined.OriginalFront/DutyHost.cs) does not spawn monsters or bosses in instance territories. It marks a boss down only through the test aid `duty clear` or an `event boss-down {bnpcName}` op, matched against the cfc-N.json `bosses` list. DutyQuestResults (src/Reimagined.Runs/DutyQuestResults.cs) loads `duties/result-contracts/*.json` into a dictionary keyed by CFC alone, and a duplicate CFC throws. So each duty still needs: an index.json entry, boss spawning in the instance, a live final-death -> boss-down signal, and the clear presentation (banner, sound, coffers, exit, return reward).
Tracked `cfc-6/8/11.json` already list final bosses 422, 1279 and 1680, matching this lane's names; the bosses lists for 15, 57 and 58 are empty.

## Checks run (scratch outside the repo; the main tree was not touched)
- `git apply --check FINAL/duty-1.patch` from the repo root: OK.
- The patch was applied alone onto a `git archive HEAD` subset (data/original-client, tools, tests). Checker: 6 checked, 0 issues. Tests: 8/8 OK.
- All four duty lanes were applied together: same results. The job-BLM patch still applies on top.
- An independent name spot-check read the sheets directly: 6/6 boss names, 6/6 CFC names and 6/6 quest names verbatim.
- With E27_EXD set to a missing folder, the checker exits 1, so the override takes effect.
- Not run: .NET, any server, the game, run-suites, check_enemy_names.py (which does not read duties/).
- The log is in FINAL/verify.log, which covers all four lanes.

## Conflicts with other lanes
- None defines the same files. CFC 57 and 58 appear in job-SMN only as references to `duties/cfc-57/58.json`, not as redefinitions. CFC 8 and 58 appear in gap-cap-1, and 58 in gap-cap-4, as references.
- duty-3 binds the same BNpcName rows 1801 泰坦 and 1644 迦樓羅 for different CFCs (60, 61) with different bases (247 and 242 vs 246 and 239). These are separate duties, so the ids do not collide.
- c5-sys-weather-time lists every CFC in a weather lookup table. That is not a duty definition.
