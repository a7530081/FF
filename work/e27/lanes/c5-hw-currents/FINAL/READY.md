# c5-hw-currents FINAL (2026-12-12, HEAD f61df076)

## Verdict
ready-data-only
FINAL/ supersedes the lane-root patch; apply only FINAL/c5-hw-currents.patch.

The lane had no REVIEW.md, so I did the review here (see Checks). It adds inert data plus an offline model. Nothing in src/ or the front reads it.

## Version chosen
- Codex alternative: none (no work/codex/takeover2/c5-hw-currents).
- Kept from the lane's earlier decision: the Codex arr-flight finding on set 19 (zone gate 70058, mount gate 66060). It is only a documented hook (H1), not applied. Both ids were re-read from the sheets.
- Not adopted: Codex flight-currents code or patch. It targets a different base and uses its own config/travel/flight.json.

## Files the patch adds (FINAL/c5-hw-currents.patch, LF, 5 new files, modifies nothing)
- data/original-client/e27-hw-currents/build_hw_currents.py
- data/original-client/e27-hw-currents/check_hw_currents.py
- data/original-client/e27-hw-currents/hw-currents.json
- data/original-client/e27-hw-currents/register.json (copy in FINAL/)
- data/original-client/e27-hw-currents/HOOKS.md (copy in FINAL/)

The patch was regenerated with LF line endings (the earlier patch carried CRLF); the content is otherwise identical.

## Hooks the integrator must add
None are needed for the data. All hooks are optional and default-off (HOOKS.md):
- **H1 (owner decision D1):** flight-e17.json `milestones."19".quest` 66060 -> 70058. Keep the mount gate at 66060.
- **H2:** a per-zone "every slot done" rule in FlightUnlock. It needs:
  - an attuned-current set on the character;
  - the 風脈泉 interaction;
  - territories 397-402 served.
- **H3:** PlayerSetup aether-current bits. Their index is OPEN, so no hook is proposed.

## Switch
None. The data is inert by construction.

## Playable after integration
0.

The table covers 6 zones: 30 quest currents and 20 field currents, sets 1-6, territories 397-402. Each still needs the following:
- **Territories 397-402:** served territory data (travel/territories.json, npcs, spawns). None exists at HEAD.
- **20 field 風脈泉:** an EObj interaction capability, plus a live capture of the attune event/ACS packets.
- **30 quest currents:** the quests themselves. The 10 MSQ ones are still unregistered in x-hw-1/2/3. The 20 side quests are defined by no lane.
- **Flight in HW:** a live measurement of whether the client flies with InitZone flag 0x10 and the 66060 bit and no PlayerSetup current bits (STATUS "Shortest live measurement").

## Checks run
- Re-check at HEAD 26eea7f6 and 54c880c4: `git apply --check FINAL/c5-hw-currents.patch` from the repo root: OK. HEAD moved during this work; since 39ef0c3f only tools/suite/ changed (new suite files); none of them mentions these lane folders (git grep at HEAD), and data/, src/ and work/original-client-run are unchanged.
- Review, names verbatim against the installed TC sheets (tools/job_audit/local_excel):
  - 32/32 quest names in hw-currents.json equal Quest Column0: the 30 currents plus 66060 and 70058.
  - EObjName 風脈泉 checked on 5 EObj rows.
  - TerritoryType 397-402 Column9 -> PlaceName equals the six zone names.
  - AetherCurrentCompFlgSet 1-6 slots -> AetherCurrent.Column0 quest ids equal the lane table exactly: set 1 67144/67280/67295/67296/67647, ... set 6 67204/67200-67203. Field counts are 4/4/4/4/4/0.
- `git apply --check FINAL/c5-hw-currents.patch` from the repo root: OK.
- Scratch tree: `git archive HEAD` of data/ tools/ src/ plus copies of the untracked data/story/quests, jobquests and quests-index.json. I applied the FINAL patch for real there.
  - `check_hw_currents.py`: OK 100 checks. The 6 Codex-clue comparisons are skipped because work/codex is absent in scratch.
  - The same checker run read-only against the real repo: OK 106 checks.
- Mutation in scratch: quest 67280 -> 67281 makes the checker FAIL, as expected.
- Inertness: `grep -rl e27-hw-currents src tools work/original-client-run` finds nothing.
- Without the untracked data/story/quests copy, the "fresh build" check FAILs because `decodedScript` turns false. The integrator's tree must keep that local folder.
- Not run: .NET, game, server, run-suites.sh.

## Conflicts with other lanes
- **c5-ew-currents FINAL register.json `mountGateProposal`:** it changes the MOUNT gate 66060 -> 70058. This lane changes only the ARR zone milestone (H1) and keeps the mount gate at 66060, which is the MountFlyingCondition row 2 sheet value.
  - These are two different rules for the same id; the owner or integrator must pick one.
  - WAVE5-SUMMARY item 28 also asks the sb/shb/dt currents lanes to replace 66060.
- **c5-hw-optional:**
  - It defines 67647 冰雪廢堡暮衛塔 as a duty-unlock quest. Here 67647 is only a set-1 quest-current table entry, not a definition. That is compatible: optional owns the quest, and this table refers to it.
  - Its "風脈泉-only, owned by c5-hw-currents" list contains 67326 軍火小偷, 67333 棘手的大傢伙, 67364 這藏著一隻莫古利！ and 67410 戰旗所述的夕陽. None of them is an AetherCurrent quest in the 7.3 sheet (MEASURED), so this lane does not own them and they are orphaned.
  - The real current quests 67328, 67334, 67365 and 67437 are not in optional's list.
  - No lane defines any of these 8 quests.
  - The cause is that two local sources disagree, and both readings are MEASURED:
    - the TC-derived projection `data/story/quests/quests/<id>.json` records otherReward 風脈泉 for 67326/67333/67364/67410 (the raw Quest column was not re-read here);
    - AetherCurrent.Column0 links 67328/67334/67365/67437 (and the other 26).
  - This table follows AetherCurrent. Which quest really attunes the current in the 7.3 client is OPEN and needs a live check.
- **x-hw-1/2/3:** they own the 10 MSQ current quests. There is no overlap in files.

