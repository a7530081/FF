# e27-hw-currents hooks (all OPTIONAL, default-off; nothing here is applied by the patch)

Data file: `data/original-client/e27-hw-currents/hw-currents.json` (NEW). It is read by nobody until a hook below is added.

## H1 (data, one-line change in an EXISTING shared file; only when set 19 should follow the sheet)
`data/original-client/travel/flight-e17.json` `milestones."19"`: change `"quest": 66060` to `"quest": 70058`
(`questName` stays `超越幻想，究極武器`). Reason: AetherCurrent 2818308 (the only current of set 19) has Quest 70058 (MEASURED);
70058 is in `data/story/msq/chain.json`, 66060 is not (MEASURED), so the current milestone 66060 can never complete through the
project's main-scenario data. Keep `mounts.*.flyQuest = 66060` (MountFlyingCondition row 2, MEASURED) for the mount gate and for the 503 bit.
Owner decision D1. Consequence of NOT doing it: ARR flight opens only through `travel unlock-flight`, `OF_FLIGHT_TEST_ZONES`, or a character that really completed 66060.

## H2 (code, rules; needs HW territories served first)
`FlightUnlock.MilestoneZones` (src/Reimagined.Runs/ClientTravel.cs) has only whole-set quest milestones. A per-zone rule for sets 1-6 is
"every slot of the set done": quest slots = quest id in the character's completed set, field slots = current id in an attuned set.
Reference model (pure data, tested): `opens()` in `check_hw_currents.py`. Not wired; needs (a) a persisted attuned-current set on the
character, (b) the 風脈泉 interaction, (c) territories 397-402 in `travel/territories.json`.

## H3 (front)
`work/original-client-run/flight_front.py` / PlayerSetup aether-current bitmask: no hook proposed. Which bit index the client reads for sets 1-6 and
for each AetherCurrent row is OPEN (docs/original-client-play.md U-F1); requires the live measurement in STATUS.md.
