# READY: sys-gathering (2026-12-12, checked at HEAD 4dbd7f33)

## Verdict
**ready** as an inert typed library and data file. Reason it stays in: `wire-gathering` does not compile without it (CS0246 on GatherPoint / GatherMember / GatherVisit / GatheringJournal, WAVE4 item 5), and `adapt-crafting-gathering` explicitly takes its node-validation order and default-off shape and does not replace the types. It makes **nothing playable**; every gathering path is closed even with the switch on until a yield and remaining-uses source exists (see below).

## Codex version
**None** as a competing version: `work/codex/takeover2/sys-gathering/` does not exist. The rules file inside the patch is Codex's gathering pack, unchanged (as the lane states); the gate file is ours. Kept as is. `FINAL/gathering-default-off.patch` is byte-identical to the lane patch (sha256 69eae234bc286526e769189bd38f0b2783a349991047fe282ab321afa717c896) and applies at the current HEAD.

## Decisions against the Codex / adapt material
- Keep GatheringRules.Open validation (territory, tool type, special node refused, one attempt). adapt-crafting-gathering reaches the same ordering.
- Keep: `points.json` (3 points) as the test fixture only. The 379-point table is `adapt-crafting-gathering` `stage1.json`; the integrator should feed `GatherPoint` from that table when `wire-gathering` B5 glue is written, not extend `points.json`.
- adapt noted that doh-WVR point 4 and doh-FSH FSH-3 misuse `DohDolJobIndex` as the gathering type. That is not in this lane: its `Type` values come from GatheringPointBase.GatheringType (verified by the wire-gathering review: base 11 type 2, 30013 territory 148).

## Fixes applied
None required (REVIEW: no fixes). The two REVIEW notes were checked: the main-tree build with TreatWarningsAsErrors is fine (below); Resolve's unchecked quantity upper bound is by design resolver-owned (`YieldSource` null means every open and select is refused).

## Files the patch adds (6)
`src/Reimagined.Runs/GatheringRules.cs`, `src/Reimagined.Runs/GatheringGate.cs` (these two compile into the shipping Runs assembly), `tests/Reimagined.Gathering.Checks/Program.cs` and `.csproj`, `data/original-client/systems/gathering/points.json` and `register.json` (`enabled:false`).

## Hooks the integrator must add (all remain, none is in the patch)
1. Node placement table and instance spawn (host) giving a verified instance id, territory, tool type, remaining; front sends a kind-6 actor or confirms client-local nodes (live question U1).
2. Equipped job and tool check source (GatheringType vs MIN/BTN/FSH).
3. An authoritative resolver for quantity and remaining (`YieldSource`, `RemainingSource`); `adapt-crafting-gathering` `IDohValues` is the intended supplier (its B5), not written.
4. SaveStore slot: GatherVisit and GatheringJournal committed in the same transaction as ClientInventory; new visit id per reconnect.
5. Front verbs and packets for open, select, result, close (none documented).
6. Host reads `OF_GATHER` and routes through `GatheringGate`; add `tests/Reimagined.Gathering.Checks` to `work/e14/run-suites.sh` (not done, forbidden here).

## Switch
`OF_GATHER=1` (proposed name, shared with wire-gathering). Unset or any other value: `gathering-disabled`, visit untouched.

## What it would make playable
**0** (library only, no caller). Needs before any gathering works: hooks 1 to 6, handler type and window scene measured live (wire-gathering O1 to O7), yield and rate samples.

## Checks run (scratch outside the repo: `git archive` of HEAD src/Reimagined.Runs and items data, the patch applied, private artifacts path, dotnet from work/engine_route)
- `git apply --check` from the repo root: OK; real apply in an empty scratch repo: OK.
- `dotnet build tests/Reimagined.Gathering.Checks -c Release` (TreatWarningsAsErrors true): 0 warnings, 0 errors. Run: **GATHERING CHECKS 17/17**.
- Name check against TC Item sheet: all 7 item ids in points.json (3, 4, 5050, 5380, 5396, 5509, 28766 are the ones this lane lists) match; I re-read the 7 item ids of the data via local_excel, 0 mismatches.
- Not run: the shipping build tree, run-suites.sh, anything live.

## Conflicts with other lanes
- No path collision with any lane patch. Type names `GatherVisit` also exist in `Reimagined.Doh` (adapt-crafting-gathering, a different namespace), no clash. wire-gathering needs this lane first (apply order in its HOOKS.md).
