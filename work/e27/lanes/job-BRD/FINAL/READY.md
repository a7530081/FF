# job-BRD READY

**Verdict: ready-data-only** (inert; register.json `enabled:false`, `register: []`, 11 held).
**Version chosen:** ours (no work/codex/takeover2/job-BRD). There was no REVIEW.md; the review was done in this pass (job-BRD/REVIEW.md: integrate, no must-fix).
**Patch:** `FINAL/job-BRD.patch` (regenerated against HEAD e8c0de7e from a scratch tree; identical to `job-BRD.patch` except full-length index lines) sha256 99dda33584cefebaefe7b898bb017bcf36b879961590f78d953f8f0357b6e7a0; `FINAL/register.json` = the register inside the patch. No HOOKS.md. The quest json are CRLF (like most of data/original-client/quests): apply without `--whitespace=error`.

## Files the patch adds (14)
data/original-client/quests/e27-job-BRD/{65606,65607,65612,66621,66622,66623,66624,66625,66626,66661,67249}.json, data/original-client/quests/e27-job-BRD/register.json, tools/e27-job-brd/build_job_brd.py, tools/e27-job-brd/check_job_brd.py

## Hooks / switch
- Switch: none; nothing reads the folder (re-checked at e8c0de7e).
- Hooks needed only for play: eobj-interact (65606 65607 65612 66621 66624 66625 66626 66661), quest-battle (QB 2-5, 77, 78), event-enemies (66622 66623 67249), instance-duty (66661), the job grant for 66621 (吟遊詩人之證 item 4546, QuestRewardOther 14; ClassAdvance.cs has no hook), a placement for 桑松 1014208 (67249). When a capability is served, rerun build_job_brd.py; quests with an empty `missing` move to `register`; merge the record without `e27`.
- Builder/checker read `evidence/jobs/quest-gates-applied.json`, which is gitignored (present locally).

## Quests it would make playable (now: 0)
| quest | missing | live measurement still needed |
|---|---|---|
| 66621 詩與弓交織的旋律 (job unlock) | eobj-interact | EObj 被盜的貨箱 has no Level position; scene order steps 2-4; job change display |
| 66625 渴求淨罪之地 | eobj-interact | 4 舊麻袋 interactions |
| 65606 65607 65612 66624 66626 | eobj-interact, quest-battle | QB entry and waves |
| 66622 66623 | event-enemies | kill counts; 徘徊之魂 2051 pairing T3 INFERRED |
| 67249 一路向西 | event-enemies | 古橡樹妖 4074 pairing T3 INFERRED; 桑松 placement |
| 66661 復甦的上古武器（月神之弓） | eobj-interact, instance-duty | 6 duties, 66241 not indexed |
Potential: 11 after those capabilities and measurements; 0 from this patch alone.

## Checks run (2026-12-12)
- `git apply --check` from the repo root on FINAL/job-BRD.patch: OK; applied in a fresh scratch git repo outside the project (14 files).
- `check_job_brd.py --root D:/Download/remake --lane-dir <scratch copy>`: **OK (11 quests, register=0, held=11)**.
- `build_job_brd.py --root D:/Download/remake --out <scratch>`: byte-identical to the patch files at HEAD.
- Mutation: 66622 name changed in a scratch copy: checker FAILED (2 messages), rc 1.
- Independent sheet spot check (own script, TC Quest / ENpcResident / Action / BNpcName / Item): 11 quest names + levels, 66241, 5 NPC, 6 actions, 2 BNpcName, item 4546: 0 mismatches.
- Not run: run-suites, game, servers, .NET.

## Conflicts with other lanes
- No other patch defines these ids. gap-order-1 (65606), gap-cap-4 (65607 66622), gap-order-4 (65612), gap-cap-2 (66624), gap-order-3 (66625), gap-cap-3 (66626) list them only as `covered` by job-BRD; c5-hw-jobs lists 67249 as an inventory row. No collision.
