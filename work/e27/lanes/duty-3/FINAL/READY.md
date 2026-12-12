# duty-3 FINAL

Verdict: **ready-data-only**. The data is default-off and needs no hooks. These are engineering checks only; nothing has been seen in the client.

Version chosen: **ours**. work/codex/takeover2 has no folder for this lane, and no wave STATUS table names it (grep). work/codex/arr-base/11-instance-duty and 15-duty-coverage were not opened. The fixes from REVIEW.md (written this pass) are applied.

## Patch
`FINAL/duty-3.patch` (sha256 83ac477017e3a3d25d9b60d2dbc2390aac467326329648afd31235a81cc65bb0, against HEAD f61df076, LF only, 7 new files):
- data/original-client/duties/e27-3/cfc-{59,60,61,79,84}.json. The data is byte-identical to the lane patch.
- tools/duty_audit/check_e27_3_duties.py. Fixed: TABLES = $E27_EXD or the install path. The duty tcName, the unlock quest name and the previous-quest names are checked against ContentFinderCondition and Quest Column0. A 7th negative control was added.
- tests/Duty3E27/test_e27_3.py. It now expects 7 negative controls.

## Hooks the integrator must add
None. Nothing reads `duties/e27-3/`: loaders use `duties/index.json`, and there is no recursive enumeration. The paths are not git-ignored. The tests need the installed TC sheets, or $E27_EXD.

## Switch
None. The in-file flags `registered=false`, `clear.finalDeathBinding=null` and `clear.trigger="OPEN"` are enforced by the checker.

## What it would make playable
0 after integration. The data supplements the tracked `duties/cfc-{59,60,61,79,84}.json`.

| CFC | duty (unlock quest) | boss | clear seq | still needs |
|---|---|---|---|---|
| 79 | 真 濕婆殲滅戰 (65620 冷若霜雪的冰神濕婆) | 2994 濕婆 (candidate), base 3100 | [4] | live final actor (3100 vs helpers) and step change |
| 84 | 那布里亞勒斯討伐戰 (65905 迎戰尊嚴王) | 3287 那布里亞勒斯 (name confirmed), base 3649 candidate | [3] | live: which arena actor holds 3649; step change |
| 59 | 真 伊弗利特殲滅戰 (65899 艾奧傑亞的支柱) | 1185 伊弗利特, base 209 | [] OPEN | what ends the fight; must NOT advance 65899 |
| 60 | 真 泰坦殲滅戰 (65899) | 1801 泰坦, base 247 | [] OPEN | same as 59 |
| 61 | 真 迦樓羅殲滅戰 (65899) | 1644 迦樓羅, base 242 | [] OPEN | same as 59 |

Capability needed by all five: instance-duty (death -> clear -> step, banner and sound, coffers, exit, return reward). 84 has no chest marker, and 59 and 61 have no observed exit object.

## Current HEAD (f61df076) duty path, read from the source
`duties/index.json` lists only CFC 4, 2, 3, 56, 66 and 1, so DutyHost cannot enter any duty in this lane yet. DutyHost (src/Reimagined.OriginalFront/DutyHost.cs) does not spawn monsters or bosses in instance territories. It marks a boss down only through the test aid `duty clear` or an `event boss-down {bnpcName}` op, matched against the cfc-N.json `bosses` list. DutyQuestResults (src/Reimagined.Runs/DutyQuestResults.cs) loads `duties/result-contracts/*.json` into a dictionary keyed by CFC alone, and a duplicate CFC throws. So each duty still needs: an index.json entry, boss spawning in the instance, a live final-death -> boss-down signal, and the clear presentation (banner, sound, coffers, exit, return reward).
The tracked cfc-59/60/61/79/84.json all have empty `bosses` lists; this lane's boss binding is the only one.

## Checks run (scratch outside the repo)
- `git apply --check FINAL/duty-3.patch` from the repo root: OK.
- The patch was applied alone onto a `git archive HEAD` subset. Checker: 5 files, 0 issues. `--selftest`: 7/7 negative controls detected. Unittest: 3/3 OK.
- All four duty lanes applied together: same results.
- Independent spot-check: 27/27 BNpcName pairs, 5/5 CFC names and 10/10 quest names verbatim.
- With E27_EXD set to a missing folder, the checker exits 1.
- Not run: .NET, server, game, run-suites.
- The log is in FINAL/verify.log.

## Conflicts with other lanes
- **CFC 60**: c5-hw-duties `crossExpansionCredit` gives CFC 60 -> quest 67881 呼喚土神之聲 clear step [67881, 8]. x-hw-4 also references cfc-60.
- **CFC 59**: c5-sb-duties `crossExpansionCredit` gives CFC 59 -> quest 68025 豪神須佐之男 (sequence []).
- Both are compatible with this lane's empty 59 and 60 sequences as data. A result registry keyed by CFC alone (DutyQuestResults, WAVE5 "CFC 60 撞鍵") cannot hold an ARR result and an HW or SB result together. The binding must be keyed by (CFC, quest) when it is wired.
- duty-1 binds the same BNpcName rows 1801 and 1644 for CFC 57 and 58 with different bases (246 and 239). These are separate duties, so the ids do not collide.
- gap-cap-2 and gap-cap-4 hold quest definitions (65620, 65899 and others) closed on instance-duty. They share the capability dependency and are not duty definitions.
- The job lanes (BLM, BRD, MNK, PLD, SCH, SMN, WAR), gap-cap-2, gap-cap-3 (cfc-84 reference), gap-cap-4, msq2x-24-25 and x-sb-2 mention 59, 60, 61, 79 and 84 as references only. c5-sys-weather-time is a lookup table. None redefines these files.
