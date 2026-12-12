# doh-ARM FINAL (HEAD f61df076)

Verdict: **ready-data-only** (23 inert files; nothing registered; engineering checks only)

Version chosen: **ours** (no work/codex/takeover2/doh-ARM). Changes vs the lane patch: none in content; regenerated against HEAD f61df076 (still new files only). REVIEW.md verdict was `integrate`; its open point (5 item names the reviewer had not verified) is closed below.
- 鑄甲匠 vs 甲冑師: KEEP ours (local ClassJob row 10 = 甲冑師; the lane label 鑄甲匠 occurs nowhere locally).
- 65722 stays `conditional`, not registered: KEEP ours (absent from playable.json and guild-join-results.json; state after joining undefined).

## Files the patch adds (FINAL/doh-ARM.patch, sha256 2b901cbc3e73ebbad59d443bcaaa77e76a61d84eccab2f3bb74ccdf739bed594; 23 new files)
- data/original-client/quests/e27-doh-ARM/{65722,65809,65810..65820,67574}.json (14 closed definitions), register.json (register = []; 65722 conditional), items.json, codex-compare.json
- tools/e27-doh-arm/{_arm_data,_sheets,build_arm,check_doh_arm,codex_compare,test_check_doh_arm}.py
register.json is inside the patch; no separate HOOKS.md. Lane-only: stage/ (source copy of the patched tree).
Tool environment: E27_ARM_ROOT (repo root when the tools run outside it), E27_ARM_DATA for tests; sheets read from the default read-only install path in _sheets.py.

## Hooks the integrator must add: none. Switch: none (nothing loads the folder; every definition is tier closed).

## Makes playable: 0 quests.
Chain 65722 如何加入甲冑師行會 -> 65809 赫・納恩薩首席造船師 (Lv1, CLASSJOB 10 unlock) -> 65810..65820 (Lv1-50 deliverables, HQ from 65815 on) and 67574 魯莽的男子漢 (蒼天, out of the 2.0 line, OPEN note only). Needed: ARM in ClassJobIds/CategoryJobs (adapt-crafting-gathering HOOKS A1/A2), class unlock (B1, live gear-change capture), inventory hand-over with count/HQ/materia (B2 + NpcTrade carrier M2 live; materia args for 65814 and 65820 meaning OPEN), crafting with HQ (B4; CompleteNormal is NQ only), gathering (B5; 7 leaf materials have no TC-verified source). 65722/65809 are the only candidates for an early guild-join + intro registration (adapt-crafting-gathering A-reg lists ARM 65722 / 65809); here 65722 is conditional and 65809 is a class-unlock quest, so it would hand out rewards only. Integrator decision, not done here.

## Checks run (scratch only; main tree untouched)
- `git apply --check --whitespace=error-all` from the repo root: OK. Real apply into an empty scratch git repo: OK.
- check_doh_arm.py --root repo --data <applied copy>: issues 0, registered [], 14 quests (notes: codex coverage gaps 6).
- unittest discover in the applied copy: 6 tests OK (incl. forced registration of 65812 and a tampered name must fail).
- Own spot check vs the installed Item sheet (26 ids, names verbatim, identical to what STATUS/items.json record): the five names the reviewer could not check, 2680 黃銅開面盔, 2231 青銅小圓盾, 2236 黑鐵重盾, 3096 白鋼鏈甲, 2502 白鋼煎鍋, plus 5056 青銅錠, 2226 青銅重盾, 5071 青銅板, 5058 白鋼錠, 3149 秘銀胸甲, 3861 秘銀戰靴, 2830 加固騎兵頭盔, 3868 秘銀鎖甲靴, 3203 鈷鐵鎖子鎧.
- Not run: .NET, any game/server, run-suites.

## Conflicts with other lanes
No shared file path (23 unique, rechecked after sibling FINAL folders landed). No other lane ships definition files for these ids, but adapt-crafting-gathering's stage1.json also lists 65722, 65809, 65810, 65811, 65812. c5-hw-jobs STATUS explicitly leaves 67574 to doh-ARM; side-lanoscea lists 65722 as owned by doh-ARM; adapt-crafting-gathering HOOKS lists ARM 65722/65809 as candidate pair using this lane's definitions. No id collisions.

## Integration order and dependencies (WAVE2-SUMMARY.md section 2 group 4 and 7; adapt-crafting-gathering FINAL)
- Group 4 order: sys-crafting, sys-gathering, then the doh-* lanes. WAVE2's hold "merge data only, register nothing until the producer-class model is decided" is lifted by the owner decision (crafting/gathering as in the original, server judges) and the adapt-crafting-gathering lane (HOOKS A1/A2 give ClassJobIds 8-18 and the 11 CategoryJobs; B1-B5 stay blocked, switch OF_DOH). Until A1/A2 exist, any combat class could take these quests, so keep `register` empty.
- Group 7 (open-materia) comes before any quest here that carries melded materia (BSM 65832/65838, ARM 65814/65820; the meld field decides the materia parameters).
- adapt-crafting-gathering `data/original-client/systems/doh-stage1/stage1.json` (new file, different path) re-derives the Lv1/5/10 hand-over requirements for the same quests: ARM 65722, 65809, 65810, 65811, 65812. Compared item id / count / filter with this lane's requirements: 65810 5056 x1 NQ_OR_HQ, 65811 2226 x3 NQ_AND_HQ, 65812 5071 x12 NQ_OR_HQ are identical in item, count and filter; stage1 reads 65811 as 3 (count from the Lua), consistent with this lane's count 3 (its OPEN note about the trade-row quantity 1 vs 3 stays a live question). 65722/65809 carry no items in both (65809 classJobParam 10). No mismatch.
