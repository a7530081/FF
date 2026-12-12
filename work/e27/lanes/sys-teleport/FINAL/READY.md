# sys-teleport FINAL (2026-12-12, base HEAD 26eea7f6)

## Verdict
superseded-by wire-teleport

Both lanes implement the same rule (an aethernet jump must start in the territory of the source shard, else `wrong-source-territory`). wire-teleport does it with new files only, under switch `OF_E27_TELEPORT`, and WAVE4-SUMMARY.md picks it. sys-teleport needs an edit to RunService.Travel.cs (ref patch) plus a TravelHost.cs edit, under switch `OF_AETHERNET_VALIDATE_SOURCE`. Integrate at most one of the two. Keep this folder as a fallback. The lane's own review is in ../REVIEW.md.

## Codex version
Not used. work/codex/takeover2/sys-teleport/proposal.patch adds data/original-client/e27-sys-teleport/source-pairs.json (454 directed pairs).

I recomputed it from aetherytes.json and it is correct: 454 pairs, the same set, 0 field mismatches, 302 cross-territory pairs, missingArrival [62-69, 89].

I still did not take it, because it is a derived copy of aetherytes.json that nothing reads. It would drift if aetherytes.json changed, and the checker already reports the same facts live.

## Files the patch adds (sys-teleport-0001.patch, sha256 9802b84a...1f447)
- data/original-client/e27-sys-teleport/check_sys_teleport.py
- data/original-client/e27-sys-teleport/register.json (status changed to "SUPERSEDED ... fallback only")

ref-default-off-teleport.patch (sha256 b762f04c...aa1d) EDITS src/Reimagined.Runs/RunService.Travel.cs (adds the `Aethernet(..., bool validateSource)` overload) and tests/Reimagined.Travel.Checks/Program.cs (+4 assertions). It is a reference, not part of the new-file set.

## Hooks the integrator must add (only if chosen instead of wire-teleport)
1. Apply ref-default-off-teleport.patch.
2. TravelHost.cs `"aethernet" => runs.Aethernet(op(what), I("from"), I("to"), c)` must pass `validateSource: Environment.GetEnvironmentVariable("OF_AETHERNET_VALIDATE_SOURCE") == "1"`.
3. Add `OF_AETHERNET_VALIDATE_SOURCE` to the unset list in work/e14/run-suites.sh.

## Switch
`OF_AETHERNET_VALIDATE_SOURCE` (PROPOSED, host, default unset = off).

## Playable after integration
0 quests, duties or items. Teleport and aethernet are already live. This is a validation guard only. Still needed:
- Live: the value of ctx.Territory at aethernet use (opening, duty, right after a zone line). A stale value would refuse a legal jump, so keep the switch off until it is measured.
- Live: the Teleport action (Action 5) unlock, and the client's fee display compared with teleport-fee-v1.

## Checks run (scratch `git archive HEAD` tree outside the repo; venv python -I -B -X utf8; bundled dotnet with a private artifacts path)
- `git apply --check` from the repo root: both FINAL patches rc 0.
- check_sys_teleport.py on the patched scratch tree: 5/5 PASS, rc 0. The INFO lines show 302 cross pairs, group 4 as a singleton, and no arrival for 62-69 and 89.
- Travel.Checks with the ref patch applied: **31/31 PASS**.
- Codex source-pairs.json was recomputed and matches.
- NOT run: TravelHost hook compile, OriginalFront self-test, run-suites.sh, the client.

All of these are engineering checks only.

## Conflicts with other lanes
- wire-teleport: same refusal code `wrong-source-territory`. Mutually exclusive.
- open-aetheryte (FINAL ready-data-only) reads the same aetherytes.json rows but defines no switch and no refusal. No id conflict.
- No other register.json defines `OF_AETHERNET_VALIDATE_SOURCE` or `OF_E27_TELEPORT` (grep of work/e27/lanes).
