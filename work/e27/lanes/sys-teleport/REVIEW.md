# REVIEW: sys-teleport (2026-12-12, HEAD 26eea7f6; written because none existed)

**Verdict: superseded-by wire-teleport.** The lane is otherwise sound, and its files work as a fallback.

| Check | Result |
|---|---|
| Applies cleanly | `git apply --check` rc 0 for both sys-teleport-0001.patch and ref-default-off-teleport.patch at HEAD (unpiped). |
| New files only | 0001: yes, 2 new files under data/original-client/e27-sys-teleport/. ref-default-off-teleport.patch EDITS RunService.Travel.cs and Travel.Checks/Program.cs. It is a reference, not part of the new-file set. |
| Inert / default off | 0001: nothing reads either file. Ref patch: the old 4-argument `Aethernet` delegates with `validateSource:false`, so behaviour stays the same until a caller passes true. No caller does. |
| Names verbatim | The lane adds no display names. It uses ids and territories from data/original-client/travel/aetherytes.json only. All 68 rows of that file were already checked against the TC Aetheryte and PlaceName sheets by the wire-teleport and open-aetheryte reviews, so no new spot-check was needed here. |
| Nothing invented | The switch name `OF_AETHERNET_VALIDATE_SOURCE` is labelled PROPOSED. The TownLocation fallback when `ctx.Territory==0` is an implementation choice. wire-teleport passes through instead. |
| Tests assert something | The checker asserts counts (68 / 27) and routing strings. The ref patch adds 4 Travel.Checks assertions: refusal reason, position preserved, valid source accepted, and the old caller unchanged. |
| Run here (scratch HEAD tree, outside repo) | Checker: all 5 PASS, and the INFO lines match STATUS (302 cross pairs, singleton group 4, no arrival for 62-69 and 89). With the ref patch applied, Travel.Checks reports **31/31 PASS** (bundled dotnet, private artifacts path). |
| Absolute paths / network / process | None. |

## Why superseded
wire-teleport implements the same `wrong-source-territory` refusal as a host guard. It uses new files only (E27/TeleportWire.cs), with switch `OF_E27_TELEPORT`. WAVE4-SUMMARY.md picks wire-teleport, and both lanes say to integrate only one.

## Fix applied in FINAL
register.json `status` now says that the lane is superseded and is a fallback only. The old text listed requirements that would mislead an integrator who had already chosen wire-teleport.
