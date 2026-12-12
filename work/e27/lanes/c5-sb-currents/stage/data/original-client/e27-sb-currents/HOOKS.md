# e27-sb-currents hooks (all OPTIONAL, default-off; nothing here is applied by the patch)

Data file: `data/original-client/e27-sb-currents/sb-currents.json` (NEW). Nobody reads it until a hook below is added.

## H1 (data, existing shared file; needs an owner decision, see STATUS.md D1)
`data/original-client/travel/territories.json` (369 ARR rows): add rows for 612 613 614 620 621 622 (TerritoryType ExVersion 2, mount allowed, IntendedUse 1)
and give them npcs/spawns files. Until then `TravelCatalog` has no territory for these zones, `FlightUnlock.Field()` is false and flight can never open there,
whatever the aether-current data says. Do not add a `milestones."7".."12"` entry to `flight-e17.json`: no sheet-linked single quest exists for those sets.

## H2 (code, rules; needs H1 and a persisted per-character attuned-current set)
`FlightUnlock.MilestoneZones` (src/Reimagined.Runs/ClientTravel.cs) has only whole-set quest milestones. Per-zone rule for sets 7-12 =
"every current of the set done": quest slots = quest id in the character's completed set, field slots = current id in the attuned set.
Reference model (pure data, tested): `opens()` in `check_sb_currents.py`. The C# version is the Codex proposal `CurrentFlight.cs` (left as 先留; one rule only).

## H3 (front, only after H1/H2; every hook default-off)
`flight_front.py` / PlayerSetup (MEASURED-STATIC from the exe, work/lane-flight/flight_packets.py): current bitmap at +0x99F (56 B), bit index = AetherCurrent row - 0x2B0000
(`bit` field of every current in sb-currents.json). Comp-flag set s (7..12): s<=8 -> byte +0xA2 bit (s-1) (sets 7, 8); s>=9 -> +0x99C byte (s-9)>>3 bit (s-9)&7 (sets 9-12).
Per-current attune notice: ACS 164 via `acs_aether_current(row, set, zone_complete, can_fly_now)`; the ScreenImage value is OPEN.
Whether the client reads these bits for the six zones (and whether it also needs InitZone flag 0x10) is the OPEN item U-F1 in docs/original-client-play.md.
