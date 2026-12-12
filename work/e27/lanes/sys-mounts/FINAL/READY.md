# READY: sys-mounts

Verdict: superseded-by wire-mounts-minions (behaviour). The patch is still safe to apply as an inert reference library, but no integration is needed for any behaviour.
Codex version chosen: none for this lane's patch (no takeover2 folder). Codex's work/codex/systems/handoff/default-off/mounts.patch (shared Travel.cs Water overload) is the alternative that wire-mounts-minions deliberately does not use; `git apply --check` of it at HEAD 26eea7f6 is OK, but it reports passengers only, while wire-mounts-minions also reports own-mount members. Choosing between them is the integrator's call; recommendation: wire-mounts-minions.
Patch: FINAL/sys-mounts-final.patch (LF, against HEAD 26eea7f6). `git apply --check`: OK.

## Why superseded
814 mount, ACS 903 unlock, CT 101 -> AC 930 + ACS 915 are already wired (TravelHost/travel_flow). The only missing behaviour (Water swim release, own-mount members on dismount) is implemented by wire-mounts-minions with a 13/13 harness. mount_rules.py has no caller and is not imported by it.

## Fix applied
- Trailing whitespace in test_mount_rules.py removed; CRLF normalised to LF. No logic change.

## Files the patch adds (4, under tools/systems_pack/mounts/)
mount_rules.py, test_mount_rules.py, register.json, ENTRY-SPEC.md. Nothing existing edited.

## Hooks / switches
No hooks. Switches OF_MOUNTS and OF_WATER_RELEASE_PARTY_MOUNTS (default off). wire-mounts-minions uses OF_E27_MOUNTS_MINIONS, so no name clash.

## Playable after integration
0 (quests 0, duties 0, items 0). Needs live: swim-while-mounted client expectation (CT 608), AC 930 from an NPC member releasing a pillion seat.

## Checks run (scratch, real apply)
- test_mount_rules.py 5/5 OK.
- Sheet checks: Mount has 451 rows; Order column (i16 @0x42, col 29) gives rows 2,3 = -1, 4 = 1, 5 = 2, 6 = 3, 55 = 38 exactly as docs/original-client-travel-packets.md:152; max Order 326 (0x146) <= 0x147; Companion 568 rows. Doc lines 41,42,80,92,113,114,139,152,161,172,176 read and match the helper comments.
- Not run: .NET Travel.Checks, client, front.

## Conflicts
- wire-mounts-minions (overlap named in its register.json; no shared files). Codex default-off mounts.patch edits RunService.Travel.cs; applying it AND wire-mounts-minions both change Water behaviour, so pick one.
