# HOOKS c5-shb-duties (none applied; integrator steps)

The patch adds data only. These steps are needed before any ShB duty can credit a quest. All of them stay closed until a live death record exists (STATUS.md OPEN 1).

1. **Registration.** Add the chosen `duties/e27-shb/cfc-<id>.json` to `data/original-client/duties/index.json`. DutyCatalog reads only that index and the files it names. Set `registration.enabled/registered` and `completion.enabled` only together with step 3.
2. **Result contract shape.** `src/Reimagined.Runs/DutyQuestResults.cs` loads files with top-level `cfc`, `territory`, `quest`, an int array `clearSequence` and `objectives[{result:5010000, territories, seq}]`. The e27-shb files keep `completion.clearSequence` as objects. Convert them per (cfc, quest) using `acceptedAtSeq`:
   - its value is the seq the quest is at when the clear is accepted;
   - it equals `objectives.sequences` for the 5010000 listener, MEASURED;
   - this is the same reading as `DutyQuestResults` (`Sequences.Contains(progress.Seq)`).

   Today nothing in `src/` constructs `DutyQuestResults` (grep: no caller). So this is a new wiring, not an edit to live behaviour.
3. **Key.** `DutyQuestResults` keys contracts by CFC only (`Dictionary<int, Contract>`). Use the (cfc, quest) key decided for all expansion lanes (WAVE5-SUMMARY 0.4). No ShB CFC collides with another lane's id today (scripted scan), and both shared quests carry two different CFCs: 69179 (659 at seq 3, 666 at seq 5) and 69190 (652 at seq 7, 687 at seq 9).
4. **Final death binding.** Fill `completion.finalDeathBinding` only from a live record of the dying actor's BNpcName and BNpcBase. The death-credit rule's offline reference is `check_e27_shb.py replay()`: it accepts at `acceptedAtSeq` and moves the quest to `advancesToSeq`.
5. **Enemy-name check.** Extend `tools/job_audit/check_enemy_names.py` to `data/original-client/duties/` when any duty is registered. Until then the lane checker does the verbatim BNpcName check.
6. **Suite switch list.** Not needed: the lane has no `OF_*` switch.
