# READY: gap-order-5 (2026-12-12, HEAD 875044fd)

## Verdict
**ready-data-only.** Inert proposal data; 0 quests resolved, 0 playable after integration. Weakest evidence of the four lanes (solver, not content reading).

## Codex version
**None.** `work/codex/takeover2/gap-order-5/` does not exist. Ours is used unchanged. No REVIEW.md existed; I did the review (below).

## Files the patch adds (8, nothing edited)
Under `data/original-client/quests/e27-gap-order-5/`: `register.json`, `65771.json`, `65960.json`, `66064.json`, `scenes/65771.json`, `scenes/65960.json`, `scenes/66064.json`, `check_gap_order5.py`.
`FINAL/gap-order-5.patch` byte-identical to `gap-order-5.patch` (SHA-256 ebffa8bf0f1cf30648f0bf07d733659397592c2d78cbaa8b1694ffbc8c70bda7); applies at HEAD 875044fd. `FINAL/register.json` is the copy of the register inside the patch (taken from the scratch apply). Solver / builder scripts stay in the lane folder (not in the patch).

## Fixes applied
None possible without rerunning the solver; recorded as hooks instead. Review findings: (1) the label `e27-static-pin` is unknown to the loaders and ranks 0 (`scene_flow.py` line 94 `rank.get(label, 0)`), so it must be mapped by the integrator (HOOKS H1); (2) solver validation is leave-one-out on join/structure rows: 692 of 702 pinned right (98.6%), 10 wrong, 7 of the misses are sequence-255 events; EObj pins have no leave-one-out and rest on K1/K3 only; (3) 66064 changes 22 of 29 pinned heads against the old DP head.

## Hooks the integrator must add
None to merge as data; see `FINAL/HOOKS.md` (H1 label mapping to rank 1, H2 OVERRIDES in `build_scenes.py`, H3 scripts not in patch).

## Switch
None. No loader reads `e27-gap-order-5`.

## Quests / duties / items made playable
**0.** Partial pins: 65771 3/6 rows (needs cutscene + eobj-interact; seq 3-5 EObj rows open), 65960 6/7 (eobj-interact; seq 2 EObj row open), 66064 29/33 (cutscene + eobj-interact; seq 2, 3, 5, 7 rows open). 11 quests OPEN with a shortest live measurement in STATUS.md; 15 covered by other lanes (verified: each has a `<id>.json` in the named lane patch). Every quest also needs an unserved capability (eobj-interact is not in SUPPORTED_CAPABILITIES).

## Checks I ran (scratch outside the tree, autocrlf false)
- `git apply --check` at HEAD 875044fd: OK; real apply in scratch: OK (8 files).
- `check_gap_order5.py --root D:/Download/remake --lane-dir <scratch lane folder>`: 14 quests (15 covered by other lanes), 38 pinned rows, 0 issues, sheets read.
- Own sheet check: 24 unique NPC/EObj refs against ENpcResident / EObjName: 0 mismatches.
- Coverage claims: 15 covered ids each found as `<id>.json` in the named lane patches (65613 gap-data-5, 65849 class-MRD, 65889 job-BLM/duty-2, 66103, 66422/66477 gap-cap-4, 66586, 66598, 66609, 66617, 66634, 66726 gap-data-1, 67060 gap-unlock-1, 69398, 70127).
- Tamper run of my own: set one pinned `headScene` in a scratch copy of 66064.json to 999: the checker reports 2 issues (scene 999 not in the decoded script; playPlan does not start at the head).
- Not run: validate_loo.py again (long solver run; the shipped validate_loo.json is the lane's claim).

## Conflicts with other lanes defining the same ids
None for 65771, 65960, 66064: no other lane patch defines these ids (65771 is only in c5-hw-jobs `alreadyInRepo`/`ownedElsewhere` lists as already in definitions-e25d; 66064 is mentioned in msq-a STATUS, and 66053 / 66280 / 66282 main-line gaps are not touched here).

## Line endings (checked)
Repo is autocrlf=true with CRLF data. FINAL patch applied in scratch under autocrlf=true and false; `check_gap_order5.py` gave 14 quests, 38 pinned rows, 0 issues in both.
