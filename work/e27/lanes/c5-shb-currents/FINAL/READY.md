# READY c5-shb-currents

- **Verdict:** ready-data-only.
- **Version chosen:** ours (this lane). There is no `work/codex/takeover2/c5-shb-currents`. Codex `expansion-handoff/flight-currents` stays clue data: its native.json agrees for all 6 zones and its patch is not applied.
- **Patch:** `FINAL/c5-shb-currents-final.patch` (sha256 7ed0a552…), regenerated with `build_shb_currents.py`. `git apply --check` from the repo root OK at HEAD 147766fd.
- **Files added (2, new only):**
  - `data/original-client/e27-shb-currents/shb-currents.json`
  - `data/original-client/e27-shb-currents/check_shb_currents.py`
- **Change vs the reviewed patch:**
  - New `mountGate` block: sheet quest 66060 kept verbatim, route quest 70058, marked PROPOSAL.
  - Rule text updated, and checker checks plus 1 mutation added for the gate.
  - `laneMentions` refreshed: the 24 non-MSQ quests are now seen in c5-shb-optional, and the MSQ ones in x-shb-1/2/3.
  - Line endings fixed to LF. The builder now writes with `newline='\n'`.
  - No sheet-derived value changed.
- **Switch:** none. Data only: `register.json` enabled=false, registered=false, and nothing reads the folder.
- **Hooks the integrator must add before this does anything** (none of them exists; they belong to a flight rule lane or the integrator):
  1. Put territories 813-818 in `data/original-client/travel/territories.json` (today `inTravelCatalog369=false`), with NPC data for each.
  2. A flight-unlock rule reading this file. The proposal is per-zone all-of: 5 quest currents completed plus 4 wells attuned.
  3. Mount gate: satisfy MountFlyingCondition row 2 (sheet 66060, retired) via 70058. This is the same decision as c5-hw-currents H1 and needs owner confirmation.
  4. PlayerSetup aether-current bits, with bit = current - 0x2B0000.
  5. Well interaction through the eobj-interact capability, at the Level type-45 positions given here.
- **Playable after integration:** 0. Nothing is made playable.
  - The 54 currents (30 quest, 24 field) in 6 zones each still need: a served territory (813-818), the eobj-interact capability for the wells, and the quests themselves.
  - Six of the quests are MSQ (68840, 69157, 68856, 69179, 68876, 69189) and belong to the x-shb lanes. 68840 has no lane.
  - The other 24 are inventory-only in c5-shb-optional and are defined nowhere.
  - The live measurements are listed in STATUS.md, "Shortest live measurement": flight after 3 of 4 versus 4 of 4 wells, a PlayerSetup byte dump, and the well EObj spawn.
- **Checks run (scratch, real `git apply` of FINAL onto a `git archive HEAD` tree, outside the repo):**
  - `check_shb_currents.py`: `replay cases 96 sheets True fails 0`, with Codex native.json copied in for the comparison (0 differences).
  - Mutation run (Level id +1 and gate name changed): 4 FAIL, exit 1.
  - Independent `local_excel` spot-check: 10/10 entries plus both gate quest names. See ../REVIEW.md.
- **Conflicts with other lanes:**
  - No other lane patch adds these paths, and no lane register or patch defines AetherCurrent ids 2818218-2818297 (scripted scan of all lanes' `register*.json` and `+++ b/` paths).
  - c5-sb-currents, c5-hw-currents, c5-ew-currents and c5-dt-currents use the same schema for other ExVersions, with no overlap.
  - Dependency, not a conflict: the c5-hw-currents H1 decision (66060 -> 70058) must be taken the same way for every expansion.
