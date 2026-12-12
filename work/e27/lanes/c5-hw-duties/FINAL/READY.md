# c5-hw-duties FINAL (2026-12-12, HEAD f61df076)

## Verdict
ready-data-only. The review verdict was "integrate". The one must-fix from the WAVE5 cross-lane findings, the off-by-one in `replay()`, is fixed here.
FINAL/ supersedes the lane-root patch; apply only FINAL/c5-hw-duties.patch.

## Version chosen
- **Codex alternative in work/codex/takeover2:** none.
- **Codex `work/codex/hw-base/03-duty-results` and `duty-candidates`:** this lane supersedes them, unchanged from the lane decision.
  - Reasons: every file there has `bosses: []`, they embed private paths, and they would be a second rule set under proposals/hw-duties.
  - Do not apply them as well.
  - The 14 clear steps they list agree with this lane's steps.
- **Fix taken from the c5-dt-duties / c5-ew-duties finding:** `replay()` now credits while the quest is AT `completesSeq` and moves it to the next todo's seq.
  - Before the fix it credited from `completesSeq - 1`.
  - MEASURED: in 67153, 67170, 67205 and 67890 the 5010000 listener is in `objectives.sequences` seq = `completesSeq`, and 5020000 is in the following seq.
  - `src/Reimagined.Runs/DutyQuestResults.cs` accepts `Sequences.Contains(progress.Seq)`.
  - The `clearSequence` numbers were already right and are unchanged.

## Changes against the reviewed patch (only the checker and the test; the 9 cfc files and register.json are byte-identical)
- `check_e27_hw.py`:
  - `replay()` uses the new `next_seq()`: the postResult step of the same quest at todoIndex + 1.
  - `check()` now verifies that next seq against `data/story/msq/quests/<id>.json` todos.
  - Added mutation "next-seq" (selftest is now 11).
- `test_e27_hw.py`:
  - The replay test starts at `completesSeq`, expects the quest at the next todo seq, and expects no credit at -1 or +1.
  - The 67205 test checks no cross-credit. CFC 38 credits only at s3 (moves to 4). CFC 90 credits only at s5 (moves to 6). Neither credits at s4.
  - Sanity: with the old `-1` rule put back, 2 tests FAIL.

## Files the patch adds (FINAL/c5-hw-duties.patch, LF, 12 new files under data/original-client/duties/e27-hw/, modifies nothing)
- cfc-37.json, cfc-39.json, cfc-34.json, cfc-31.json, cfc-38.json, cfc-90.json, cfc-171.json, cfc-182.json, cfc-219.json
- register.json (copy in FINAL/)
- check_e27_hw.py
- test_e27_hw.py

## Hooks the integrator must add
None for the data, which is inert. To make any duty live, the integrator must do these things:
1. **Key `DutyQuestResults` by (cfc, quest).** Today `contracts.Add(cfc, ...)` would throw on a second CFC 60 contract. This is needed before the HW credit for CFC 60 / quest 67881 seq 8 (register.json `crossExpansionCredit`) can sit beside ARR 65899.
2. **Write a result contract per duty.** `DutyQuestResults` reads `cfc / territory / quest / clearSequence / objectives[{result, territories, seq}]`. These cfc files are the e27 duty-lane shape, not that contract shape; they supply the values for it.
3. **Add the duty to `duties/index.json`** only after a live death record has set `finalDeathBinding`.

## Switch
None. The checker fails if any of these change: `registered:false`, `enabled:false`, `completion.enabled:false`, `finalDeathBinding:null`, placement `OPEN`.

## Playable after integration
0.

Bound candidates (9) and what each still needs:
- **37, 39, 34, 31, 38, 90, 171, 182, 219:**
  - the instance-duty capability on the local server (entry, arrival PopRange, boss spawn);
  - one live death record per duty (BNpcName, BNpcBase, spawn id) plus the quest stage change;
  - the clear image and sound, chest, exit and return-reward flow;
  - recruited AI companions by role.
- **Held, need one death record each to choose the terminal body:** 86 (3764/4609/4917), 169 (5855/5856), 88 (core vs 俾斯麥), 141 (Calca/Brina/Calcabrina).
- **Solo quest battles, need the scripted solo-battle capability:** 167, 194, 222.
- **34:** the final boss's live nameplate (3642 聖騎士沙里貝爾 vs 4142 殘忍無情 沙里貝爾).

## Checks run
- Re-check at HEAD 26eea7f6 and 54c880c4: `git apply --check FINAL/c5-hw-duties.patch` from the repo root: OK. HEAD moved during this work; since 39ef0c3f only tools/suite/ changed (new suite files); none of them mentions these lane folders (git grep at HEAD), and data/, src/ and work/original-client-run are unchanged.
- `git apply --check FINAL/c5-hw-duties.patch` from the repo root: OK.
- Scratch tree: `git archive HEAD` of data/ tools/ src/, plus copies of the untracked story folders. The FINAL patch was really applied there.
  - `check_e27_hw.py --selftest`: 9 files, sheets read, 0 issues, 11/11 mutations detected.
  - `test_e27_hw.py`: 6/6 OK.
- Names: the existing REVIEW.md verified them verbatim. That covers 20 BNpcName, 19 BNpcBase, 17 CFC and 4 quest names. The checker re-reads BNpcName, BNpcBase and InstanceContent from the TC sheets on every run.
- Not run: .NET, game, server, run-suites.sh, check_enemy_names.py. That tool does not scan duties/; the checker applies the same name rule.

## Conflicts with other lanes
- **CFC ids:** no other lane register.json or patch defines any of these CFC ids (37, 39, 34, 31, 38, 90, 171, 182, 219, 86, 169, 88, 141, 167, 194, 222), and no other lane writes duties/e27-hw/.
- **x-hw-4:** its patch names 67775, 67885 and 67894 only as prerequisites or blocked quests, not as duty definitions. It treats CFC 171 as a closed instance-duty blocker. These are compatible.
- **CFC 60:** ARR `duties/cfc-60.json` already exists, so this lane writes no second file. See hook 1.
- **c5-sb-duties:** it has the same `replay()` off-by-one, which is not fixed here because it is outside this lane. c5-dt-duties and c5-ew-duties already use the corrected rule, and this lane now matches them.

