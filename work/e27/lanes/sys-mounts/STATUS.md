# sys-mounts lane STATUS

NOT queued for integration. Default-off (OF_MOUNTS, OF_WATER_RELEASE_PARTY_MOUNTS), new files only; no shared list edited.

## Deliverable
- sys-mounts.patch (git apply --check from repo root: see result in final report; new files only): tools/systems_pack/mounts/{mount_rules.py, test_mount_rules.py, register.json, ENTRY-SPEC.md}.
- mount_rules.py: pure helpers (mount-order bitmask, Mount 814 payload, ACS 903, dismount AC930+ACS915 steps, Water-swim mirror); every function raises PermissionError unless OF_MOUNTS=1. No caller.
- The real behaviour fix (Water releasePartyMounts) is Codex's work/codex/systems/handoff/default-off/mounts.patch; it edits shared Travel.cs/Travel.Checks so it is only referenced, not copied. `git apply --check` on it from repo root: OK (HEAD a02f1a7).

## Evidence
- MEASURED: RunService.Travel.cs:338-344 (main swim does not clear CompanionMounts/report released); TravelHost.cs:50,121; travel-packets.md lines 41-42,80,92,113-114,139,152,172-180; store_flow.py:50-51,266-273 (minion flow exists).
- INFERRED: AI party members rarely mounted (recruited per content), so benefit is small.
- OPEN: client behaviour of everything (no live run); territory mount gate location in client; minion visible state; Mount/Companion sheet counts (451/568) quoted from Codex spec, not re-measured.

## Ran
- test_mount_rules.py via project venv python -I -B -X utf8 on a scratch-free staged copy: 5/5 OK. git apply --check on lane patch and Codex default-off mounts.patch.
## Could not run
- .NET Travel.Checks (requires merging the Codex patch into a scratch copy; not done), check-minions.py, any client/front.

## Must exist first
teleport default-off patch then mounts default-off patch; TravelHost flag pass-through; front consumer for `released`; live check of 814/915/930 sequence.
