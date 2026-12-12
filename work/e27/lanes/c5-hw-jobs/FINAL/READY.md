# c5-hw-jobs FINAL (2026-12-12, regenerated at HEAD 39ef0c3f)

## Verdict
ready-data-only. The review said "integrate". The lane adds an inert inventory plus checkers, `register: []`, and no hooks.
FINAL/ supersedes the lane-root patch; apply only FINAL/c5-hw-jobs.patch.

## Version chosen
- Codex alternative in work/codex/takeover2: none.
- The lane's own inventory is the value source. It was rebuilt at the current HEAD with `build_hwjobs.py`.
  - The rebuilt data is identical to the reviewed patch (built at 58ece803).
  - Only the recorded `"head"` string changed, in the files that carry it.
- Codex `expansion-handoff/job-quests` is used as a clue only.
  - Its id sets agree: 166 HW job ids, and 45 MCH/DRK/AST expansion-1 ids (42 chain quests plus 3 lead-ins).
  - Its `proposals/new-job-definitions.json` is NOT merged for MCH/DRK/AST. That would be a second inventory for the same ids.
  - Its `job-eligibility` rule extension (AcceptBlockForNativeJob) is rules code, not an inventory, and is left to an owner/integrator decision.

## Files the patch adds (FINAL/c5-hw-jobs.patch, LF, 117 new files, modifies nothing)
- data/original-client/quests/e27-hw-jobs/<id>.json x98: 95 held draft definitions plus 3 lead-ins (67645, 67646, 67659). All are marked `registered:false, enabled:false, "do not load"`.
- data/original-client/quests/e27-hw-jobs/register.json (copy in FINAL/), check_hw_jobs.py, test_check_hw_jobs.py.
- data/original-client/e27-hw-abilities/{PLD,MNK,WAR,DRG,BRD,WHM,BLM,SMN,SCH,NIN,MCH,DRK,AST}.json, index.json, check_hw_abilities.py, test_check_hw_abilities.py.

## Hooks the integrator must add
None. No code in the lane needs a hook, and there is no HOOKS.md.

## Switch
None. Nothing reads either folder, and the checker re-asserts that by grepping src/, tools/ and work/original-client-run.

## Playable after integration
0, since the register is empty by design.

What the content still needs:
- **要改, data work only (2):** 67213 若隱若現的希望 (WAR) and 67227 騎士的誓言 (DRG).
  - Each needs an e25d step decode and a level-cap decision above Lv50.
  - Each needs a live measurement of its inferred scene order.
  - Both sit behind unserved predecessors (66132/66124/66122 and 67226).
- **先留 93 drafts.** Their blockers are:
  - the e25d definition (95);
  - the EVENT_ACTION and EObj interaction decode (74 and 40);
  - event enemies and BNpcName binding (43);
  - quest-battle capability (39);
  - level cap (69);
  - scene map (47);
  - MCH/DRK/AST job modelling, since `ClassJobIds` stops at 30 (42).
- **Other held groups:**
  - 3 lead-ins: job not modelled;
  - 55 crafter/gatherer quests: no producer model;
  - 6 BLU quests: the limited job is pending.
- **Abilities:** 135 rows. 15 are present in the catalog or kit, as data presence only; 120 have no rule code. Combat behaviour was not measured.

## Checks run
- Re-check at HEAD 26eea7f6 and 54c880c4: `git apply --check FINAL/c5-hw-jobs.patch` from the repo root: OK. HEAD moved during this work; since 39ef0c3f only tools/suite/ changed (new suite files); none of them mentions these lane folders (git grep at HEAD), and data/, src/ and work/original-client-run are unchanged.
- `build_hwjobs.py <scratch>` at HEAD 39ef0c3f:
  - 166 HW ids, 95 definitions, 3 lead-ins, 13 owned elsewhere, 55 crafter/gatherer, 6 limited;
  - sheet mismatch {};
  - Codex id comparison: 0 only-in-codex and 0 only-in-ours, for both sets.
- `make_patch.py` produced 117 files. The diff against the old patch is only the "head" lines.
- `git apply --check FINAL/c5-hw-jobs.patch` from the repo root: OK.
- Scratch tree: `git archive HEAD` of data/ tools/ src/ work/e25d/tools and the tracked work/original-client-run, plus copies of the untracked data/story/quests and jobquests. The FINAL patch was really applied there.
  - check_hw_jobs.py: OK, 98 drafts, 要改 = [67213, 67227].
  - check_hw_abilities.py: OK, 13 jobs, 135 rows.
  - test_check_hw_jobs.py: baseline PASS, 10/10 mutations caught.
  - test_check_hw_abilities.py: baseline PASS, 10/10 mutations caught.
- My own spot-check against the TC sheets:
  - 10 random draft quest names equal Quest Column0 verbatim: 67247, 67223, 67258, 67594, 67209, 67212, 67563, 67216, 67253, 67570.
  - 5 random AST action names equal Action Column0: 3606, 3613, 37018, 3599, 3600.
- Not run: .NET, game, server, run-suites.sh, check_enemy_names.py (no enemy name is bound).

## Conflicts with other lanes
I scanned every work/e27/lanes patch and FINAL patch for quest-definition files with the same ids.
- **67645, 67646, 67659:** these are the only overlaps. The current c5-hw-optional patch also carries them as mirrors.
  - Resolution: this lane keeps them as job-chain lead-ins, and c5-hw-optional/FINAL drops them.
  - WAVE5-SUMMARY item 31 says this lane does not define them. That is wrong: the patch does carry `e27-hw-jobs/67645|67646|67659.json`.
  - The ids are also in Codex job-quests `proposals/new-job-definitions.json`, which is not in HEAD's data tree. Do not merge that file as well.
- **Register scan:** a Python pass over every other lane's register.json (lane root, FINAL/ and stage) and every quest-definition `questId` in other lane patches found no other definer of the 98 ids.
- **First quests owned by other lanes (no second file here):** 65771, 66121, 67207, 67214, 67225, 67249, 67255, 67562, 67568, 67636, 67574, 67606, 67616.

