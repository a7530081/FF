# READY: gap-order-6 (2026-12-12, HEAD 875044fd)

## Verdict
**ready-data-only.** Inert proposal data; `servable` is empty, 0 quests playable after integration. The wave note "integrate-after-fix, fix truncated" was searched for and not recoverable (places searched: WAVE3-SUMMARY.md lines 10, 76, 81, 95; work/codex/PROGRESS.md and REPORT.md (only: 8 quests, 41 rows, no confidence raised); work/codex/takeover2/gap-order-6/STATUS.md; work/e27/*.md and work/e27/lanes/*.md; no work/codex/wave*/ folder exists); I reviewed the lane myself (below) and found no must-fix in the patch itself. Definition files keep the e25d confidence, so nothing here is rank-promoted.

## Codex version
**No.** `work/codex/takeover2/gap-order-6/` is an audit-only patch (one evidence JSON under `data/original-client/proposals/takeover2/gap-order-6/`, inert). Per point: its 41 candidate rows / 8 candidate quests / 9 open match our register, keep ours; its `verify.py` still reproduces `audit.json` at the current tree (I ran it read-only: 8 candidate quests, 41 rows, 9 open), a useful independent check but it adds no data to take, so it is not part of FINAL. Its own status says "OPEN, do not clear gates"; our files do not clear any capability gate either.

## Files the patch adds (10, nothing edited)
Under `data/original-client/quests/e27-gap-order-6/`: `register.json`, `check_gap_order_6.py`, and definition files `65605 65901 66003 66384 66446 66522 67096 69401`. `build_gap_order6.py` stays in the lane folder.
`FINAL/gap-order-6.patch` byte-identical to `gap-order-6.patch` (SHA-256 f4351ab97525ab7a33c26bee3bdb2d94723744806430b7fdeaead8284362faba); applies at HEAD 875044fd.

## Hooks the integrator must add
None to merge as data; see `FINAL/HOOKS.md` (H1 confidence stays as in e25d, promotion needs a live pass; H2 67096 is also defined by side-shroud; H3 / H4 notes).

## Switch
None. No loader reads `e27-gap-order-6`.

## Quests / duties / items made playable
**0.** Order reason cleared (static) for 8, each still needs capabilities: 65605 eobj-interact; 65901 eobj-interact + hand-over; 66003 eobj-interact; 66384 eobj-interact; 66446 event-enemies (gate text: kill requirement OPEN, event enemies + talk target K2); 66522 eobj-interact + event-enemies + scene-zone-move; 67096 eobj-interact (also not an MSQ/class/job quest: groups `unlock:mounts`); 69401 eobj-interact + event-enemies + hand-over. 9 stay OPEN (65682 65792 65884 65962 65992 66080 66318 66488 66883) with a shortest live measurement in STATUS.md; 11 covered by other lanes (verified: each has a `<id>.json` in the named lane patch). Whether the client sends the EObj event for a bare handler is unmeasured and affects all EObj quests.

## Checks I ran (scratch outside the tree, autocrlf false)
- `git apply --check` at HEAD 875044fd: OK; real apply in scratch: OK (10 files).
- `check_gap_order_6.py D:/Download/remake` run from the applied scratch folder (register and definitions from scratch, data from repo): quests 28, errors 0, sheets read (no SKIPPED note).
- Tamper run of my own: changed one `headScene` in a scratch copy of 66446.json: the checker reports 1 error (definition differs from definitions-e25d beyond e27 keys). The lane's own mutation tests are claims I did not rerun.
- Own sheet check: 46 unique NPC/EObj refs against ENpcResident / EObjName: 0 mismatches. Scene content spot checks (65605 scenes 4/12/17 = 離開了 / 又離開了 / 再次離開了; 69401 scene 10 NPC dialog; 66522 scene 3 popup and scene 5 pipe echo) match the claims.
- Coverage: 11 covered ids each found as `<id>.json` in the named lane patch. Not verifiable by patch grep: `alsoDefinedBy` for 65792 and 65992 (gap-data-6) and 65682 (gap-cap-4, gap-data-5): no `<id>.json` for 65792 / 65992 appears in any lane patch (may be staged elsewhere); these three are order-open and ship no definition here, so no effect.

## Conflicts with other lanes defining the same ids
- 67096: three lanes touch it: `side-shroud` ships a 67096.json (its REVIEW says merge only one definition per quest), `open-chocobo` registers it (its register.json lists it; its STATUS says scene map order-dp), and `arr-quest-status-v2.json` names gap-order-6 as definitionLane. Recommended single owner: open-chocobo registers the quest; this lane contributes the order evidence (all five EObj handlers bare = equivalent). If open-chocobo is not integrated, use this lane's file, not side-shroud's.
- 66522: appears in gap-cap-1 FINAL register only as a `previous` link, no duplicate definition.
- 65605, 65901: mentioned in msq2x-24-25 / msq-c / c5-arr-post STATUS only, no definition files elsewhere.

## Line endings (checked)
Repo is autocrlf=true with CRLF data. FINAL patch applied in scratch under autocrlf=true and false; `check_gap_order_6.py` gave quests 28, errors 0 in both. `FINAL/register.json` is the copy from the applied patch (the lane-folder copy has the same content with CRLF line ends).
