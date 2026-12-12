# duty-2 FINAL

Verdict: **ready-data-only**. The data is default-off and needs no hooks. These are engineering checks only; nothing has been seen in the client.

Version chosen: **ours**. work/codex/takeover2 has no folder for this lane, and no wave STATUS table names it (grep). work/codex/arr-base/11-instance-duty and 15-duty-coverage were not opened. The fixes from REVIEW.md (written this pass) are applied.

## Patch
`FINAL/duty-2.patch` (sha256 480b815c43f0e99ce4fe5c94a8ebccb446bbf1739e349519d8852499bc50f732, against HEAD f61df076, LF only, 8 new files):
- data/original-client/duties/e27-2/cfc-{16,27,32,72,77,830}.json. The data is byte-identical to the lane patch.
- tools/job_audit/check_duty_bosses_e27_2.py. Fixed: TABLES = $E27_EXD or the build_job_trials default. The duty tcName is checked against ContentFinderCondition Column0, and the unlock quest name against Quest Column0.
- tests/E27Duty2/test_e27_2.py. One negative test was added, for 8 in total.
- REMOVED from the lane patch: the 11 job-BLM files (`data/original-client/quests/e27-job-BLM/*` and `tools/e27/check_job_blm.py`). They are byte-identical to the job-BLM lane's patch, and that lane owns them. The lane patch would have collided with job-BLM; FINAL does not, and job-BLM's patch still applies on top.

## Hooks the integrator must add
None. Nothing reads `duties/e27-2/`, because loaders go through `duties/index.json`. The files are named cfc-N.json only inside the subfolder, and no recursive enumeration exists. The paths are not git-ignored. Do NOT rename these files: duty2x-b's register refers to `data/original-client/duties/e27-2/cfc-27.json` by path. The tests need the installed TC sheets, or $E27_EXD pointing at a copy.

## Switch
None. The in-file flags `registration.enabled/registered:false`, `completion.enabled:false` and `finalDeathBinding:null` are enforced by the checker.

## What it would make playable
0 after integration. The data supplements the tracked `duties/cfc-{16,27,32,72,77,830}.json`, and every death-to-clear trigger is OPEN.

| CFC | duty (unlock quest) | boss | state | still needs |
|---|---|---|---|---|
| 16 | 最終決戰天幕魔導城 (70058 超越幻想，究極武器) | 2136 蓋烏斯・范・巴艾薩, body 14453 candidate | registered-inert | live final actor and quest seq 2 change |
| 27 | 凜冽洞天披雪大冰壁 (65611 別有洞天) | 3044 芬里爾, body 14713 candidate | registered-inert | live final actor and seq 4 |
| 32 | 幻龍殘骸密約之塔 (65902 前往密約之塔) | 3374 幻龍米德加爾特 (candidate), body 14634 | registered-inert | live final actor; nameplate text (may show ???) |
| 77 | 真 拉姆殲滅戰 (69421 制裁之雷) | 2832 拉姆 (candidate), body 2987 | registered-inert | live final actor and seq 5 |
| 72 | 真 利維坦殲滅戰 (66897 決戰利姆薩・羅敏薩) | name 2550 vs 2505 conflict | held | live name row and body (2663/2695) |
| 830 | 究極武器破壞作戰 (70058) | 2137 究極武器, body 14587/14592 | held | live terminal body; the clear may be a scripted end |

Capability needed by all six: instance-duty (death -> clear -> quest step, banner and sound, coffers, exit, return reward).

## Current HEAD (f61df076) duty path, read from the source
`duties/index.json` lists only CFC 4, 2, 3, 56, 66 and 1, so DutyHost cannot enter any duty in this lane yet. DutyHost (src/Reimagined.OriginalFront/DutyHost.cs) does not spawn monsters or bosses in instance territories. It marks a boss down only through the test aid `duty clear` or an `event boss-down {bnpcName}` op, matched against the cfc-N.json `bosses` list. DutyQuestResults (src/Reimagined.Runs/DutyQuestResults.cs) loads `duties/result-contracts/*.json` into a dictionary keyed by CFC alone, and a duplicate CFC throws. So each duty still needs: an index.json entry, boss spawning in the instance, a live final-death -> boss-down signal, and the clear presentation (banner, sound, coffers, exit, return reward).
The tracked cfc-16/27/32/72/77/830.json all have empty `bosses` lists; this lane's boss binding is the only one.

## Checks run (scratch outside the repo)
- `git apply --check FINAL/duty-2.patch` from the repo root: OK.
- The patch was applied alone onto a `git archive HEAD` subset. Checker: 6 duties, 0 issues, including the cross-check with the tracked cfc files. Tests: 8/8 OK.
- All four duty lanes applied together: same results.
- An independent name spot-check read the sheets directly: 6/6 boss, 6/6 CFC and 6/6 quest names verbatim.
- With E27_EXD set to a missing folder, the checker exits 1.
- Not run: .NET, server, game, run-suites.
- The log is in FINAL/verify.log.

## Conflicts with other lanes
- c5-ew-duties excludes CFC 16 and 830 as "already defined in duties/cfc-16/830.json". That is consistent with this lane, and there is no redefinition.
- duty2x-b depends on the path `e27-2/cfc-27.json` (see above).
- gap-data-6 mentions 16, and gap-cap-2 mentions 72, as references only. c5-hw-optional, c5-shb-optional and msq2x-24-25 mention 27, 32, 72 and 77 as references or lookups. c5-sys-weather-time is a weather lookup table. None of them defines the same files or ids.
- job-BLM: file overlap removed (see above). gap-cap-4 lists 66612 as "covered by duty-2 and job-BLM". After this fix, only job-BLM covers it.
- gap-cap-1/2/4 hold quest definitions closed on instance-duty (for example 66368, 66055, 65620, 65899, 69409). They depend on the same capability; they are not duty definitions and do not conflict.
