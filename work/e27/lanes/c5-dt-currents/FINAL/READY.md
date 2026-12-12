# READY: c5-dt-currents (2026-12-12)

**Verdict: ready-data-only**

## Version chosen
- Codex version: none. There is no `work/codex/takeover2/c5-dt-currents/`, and no takeover2 wave or waves45 STATUS names this lane.
- Ours is used, with the WAVE5 66060 item applied at the proposal level.
- Codex `expansion-handoff/flight-currents` is clue data only. Its native.json agrees with ours for all 6 zones (current, quest, EObj, Level), and the checker compares the two. Its CurrentFlight.cs and config edits are not taken: they would be a second rule set and they edit existing source.

## Fix applied (WAVE5 0.4, "66060 mount gate")
- **The sheet value is kept.** It is MEASURED: MountFlyingCondition row 2 = 66060, and the checker asserts it.
- **New `mountGate` record in dt-currents.json.**
  - MEASURED in the Quest sheet: 66060 and 70058 have the same name, 超越幻想，究極武器.
  - MEASURED in `data/story/msq/chain.json`: 66060 is not in the chain and 70058 is.
  - MEASURED in `data/story/quests/quests/66060.json`: its issuer, ENpcResident 1034221, has an empty name and no placement.
  - INFERRED, from WAVE3 and c5-hw-currents H1: 66060 is a retired variant that is never offered.
  - PROPOSAL, owner to confirm, not applied: the server satisfies the flying-mount gate with 70058.
- **Checker additions.**
  - It re-derives the record from the sheets and chain.json.
  - It requires the proposal to stay labelled PROPOSAL.
  - It reports whether the Codex and flight-e17 comparisons actually ran, so they can no longer be skipped silently.
- **Codex 66060 item.** Ours is kept and Codex's is not taken. The ARR set 19 zone gate (70058) belongs to c5-hw-currents H1, which is not this lane.

## Patch
`c5-dt-currents.patch` was rebuilt with `src/build_dt_currents.py` (the FINAL builder copy: an `--out` argument is required and it adds `mountGate`).
- `git apply --check` from the repo root: OK.
- It adds 2 new files:
  - `data/original-client/e27-dt-currents/dt-currents.json`
  - `data/original-client/e27-dt-currents/check_dt_currents.py`
- Other differences from the lane's old json:
  - `laneMentions` now also lists c5-dt-optional for the 24 non-MSQ quests, plus a WAVE4-SUMMARY text hit.
  - This is INFERRED text search; a mention is not a definition.
- `register.json` is updated: mountGate, and who defines the quest currents.

## Hooks the integrator must add (only to make DT flight playable; none are needed to apply the data)
1. Add territories 1187-1192 to the travel catalog. They are not in `travel/territories.json` (MEASURED, `inTravelCatalog369=false`), so `travel unlock-flight 1187` has no entry.
2. Add a per-zone unlock rule for sets 26-31. The proposal is: all 5 quest currents and all 10 field currents of that zone, with the mount gate satisfied through 70058. There is one rule set, in the existing flight code; Codex CurrentFlight.cs is not used in parallel.
3. Make the 60 field 風脈泉 interactable. This needs the eobj-interact capability: EObj with Level type 45 at the recorded positions.
4. Send the PlayerSetup aether-current bits (bit = current - 0x2B0000) only after a live dump confirms them.

Switch: none. Nothing reads the data.

## Playable after integration: 0
None of the 6 zones (1187 奧闊帕恰山, 1188 克扎瑪烏卡濕地, 1189 亞克特爾樹海, 1190 夏勞尼荒野, 1191 遺產之地, 1192 憶想之地) can open flight yet. Each one needs:
- the hooks above;
- NPC and territory data for the zone;
- all 5 of its quest currents to be playable. The 6 MSQ currents (70431, 70424, 70445, 70461, 70480, 70494) are owned or held by x-dt-1/2/3. The 24 non-MSQ quests are only inert 先留 drafts in c5-dt-optional.

Live measurements still needed:
1. In 1187, with 70058 done, complete 9 of the 10 wells and then the 10th, to see when flight appears.
2. A PlayerSetup byte dump after one quest current and after one well.
3. Whether the well needs the EObj spawned.
4. Whether the flying mount accepts 70058 in place of 66060.

## Checks run
Python venv `-I -B -X utf8`. The scratch copy is `git archive HEAD data src tools work/codex/expansion-handoff/flight-currents/native.json`, outside the repo.
- **Build.** `build_dt_currents.py --out <scratch>` gives 6 zones of 5 quest + 10 field currents each.
- **Real apply in scratch, then `check_dt_currents.py`.** Output: `replay cases 132 sheets True codex True flight-e17 True fails 0`.
- **Mutations.** Each was caught with the stated message:
  - sheetQuestInMsqChain=True gives "mountGate chain membership";
  - sameNameQuests=[66060] gives "record", "chain" and "names vs Quest sheet";
  - removing the PROPOSAL label is caught;
  - Level id +1 gives "level 2818404" and "codex differs 1187".
- **Names.** All 36 entries were checked in the earlier review (0 mismatches). The checker re-derives every PlaceName, Quest and EObj row from the sheets on each run (`sheets True`).

## Conflicts with other lanes
- **Path conflicts:** none. No other lane writes `e27-dt-currents`.
- **Same ids, complementary:**
  - x-dt-1 defines 70431 and 70424, and x-dt-3 defines 70480 and 70494. These quests grant the currents.
  - x-dt-2 holds 70445 and 70461 without definition files: 70445 needs instance-duty (CFC 829), and 70461 needs eobj-interact and event-enemies (x-dt-2 STATUS table rows 66 and 67 area).
  - c5-dt-optional has inert drafts for the 24 non-MSQ current quests.
- **Shared prerequisite with c5-hw-currents, c5-sb-currents, c5-shb-currents and c5-ew-currents:** the 66060 to 70058 mount-gate decision. Decide it once, for all expansions.

## Final recheck
At HEAD 147766fd, `git apply --check` passed for all four c5-dt FINAL patches. Since f61df076 only `work/codex/` has changed. All four FINAL patches were applied together in one scratch tree and every lane checker passed there: currents fails 0, optional FAIL 0, jobs 0 problems, duties 0 issues.

## Notes for the integrator
- **`laneMentions` is volatile.** In `dt-currents.json` it is a text-search snapshot of `work/e27/lanes`. It already counts `WAVE4-SUMMARY.md` as a lane, and it will change on any rebuild now that the FINAL folders exist. The checker does not assert it, so read a rebuild diff confined to `laneMentions` as no data change.
- **The lane-root `STATUS.md` is superseded where it differs from this file.** In particular, the 24 non-MSQ quests do have inert drafts in c5-dt-optional, and the mount gate is now recorded with a proposal to satisfy it through 70058.
