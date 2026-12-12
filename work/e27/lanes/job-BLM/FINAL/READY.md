# job-BLM READY

**Verdict: ready-data-only** (inert; register.json `register: []`; all 9 quests closed).
**Version chosen:** ours (no work/codex/takeover2/job-BLM). REVIEW.md: "integrate", no must-fix; the minor note (checker hard-codes the read-only TC sheet path, skipped when absent) kept as project convention.
**Patch:** `FINAL/job-BLM.patch` (regenerated against HEAD e8c0de7e from a scratch tree; identical to `0001-job-BLM-quest-definitions-and-checker.patch` except full-length index lines) sha256 a73f864ce77af84c02036c666bfae82b8af1e167fcfcf55565c47cafd44951e7; `FINAL/register.json` = the register inside the patch. No HOOKS.md.

## Files the patch adds (11)
data/original-client/quests/e27-job-BLM/{65889,66609,66610,66611,66612,66613,66614,66659,67214}.json, data/original-client/quests/e27-job-BLM/register.json, tools/e27/check_job_blm.py

## Hooks / switch
- Switch: none; nothing reads the folder (re-checked at e8c0de7e).
- Hooks needed only to make the chain playable: quest-battle served on the front (QB43 for 65889 and the THM chain QB40-42 below it, QB73 66612, QB74 66614), eobj-interact and event-enemies (66609 66610 66611 66613), instance-duty (66659), the job-unlock grant for 66609 (黑魔道士之證, QuestRewardOther 16 / soul crystal 4548; no rules hook). If a quest becomes registerable: copy the top-level record without the `e27` key.

## Quests it would make playable (now: 0)
| quest | blocked by | live measurement still needed |
|---|---|---|
| 65889 膽小之人的勇氣 | event-enemies, quest-battle QB43; previous 65888 (QB42) closed | QB43 entry/waves |
| 66609 罪人的低語，命運的神諭 (job unlock) | eobj-interact, event-enemies; chain | job change after completion, unlockParams 60/10/94/1207 |
| 66610 66611 66613 | eobj-interact, event-enemies; BNpcBase 182 / 1935 / 1936 unnamed (left unbound) | real BNpcName on screen, order-dp scenes |
| 66612 66614 | eobj-interact, quest-battle QB73 / QB74 | QB entry, scene order |
| 66659 復甦的上古武器（星塵杖） | instance-duty (6 duties), 66241 untyped | duty flow |
| 67214 塵封的禁書，黑色的秘術 | prerequisite 66614 unreachable | none of its own; **already in playable.json**: do not merge it again |
Potential: 9 once quest-battle, eobj-interact, event-enemies and instance-duty are served and measured; 0 from this patch alone.

## Checks run (2026-12-12)
- `git apply --check` from the repo root on FINAL/job-BLM.patch: OK; applied in a fresh scratch git repo outside the project (11 files).
- `tools/e27/check_job_blm.py --root D:/Download/remake --data <scratch>/data/original-client/quests/e27-job-BLM --names`: **PASS**, registered [], 11 kill rows equal the TC BNpcName sheet; bodies equal definitions-e25d.json at HEAD; served set re-read from ClientQuests.cs (unchanged: cutscene, guild-join, hand-over, scene-zone-move).
- After integration run it with no `--data`.
- Not run: run-suites, game, servers, .NET.

## Conflicts with other lanes
- **duty-2.patch also adds these exact 11 files** (byte-identical copies, verified by applying both in scratch). Whichever applies second fails with "already exists". Owner: job-BLM (gap-data-1/4/5/6, gap-order-1/3/6, gap-cap-4 registers cite job-BLM as `covered`). Apply job-BLM, then duty-2 with
  `git apply --exclude='data/original-client/quests/e27-job-BLM/*' --exclude='tools/e27/check_job_blm.py' work/e27/lanes/duty-2/duty-2.patch` (checked: `--check` passes on top of job-BLM).
- 67214 is already listed in playable.json (c5-hw-jobs register also notes it); this file is data only.
- No other register lists these ids as its own.
