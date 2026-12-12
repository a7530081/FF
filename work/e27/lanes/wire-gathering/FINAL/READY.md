# wire-gathering FINAL (2026-12-12, base HEAD 26eea7f6)

## Verdict
ready

This depends on sys-gathering being integrated first. The patch adds new files only, is default-off and is inert until the hooks are added. Even with every switch set, every open is refused `remaining-unverified` and every select `yield-unverified`, because RemainingSource and YieldSource are null.

## Codex version
Yes, Codex's version was used for the code patch, merged with our STATUS.
- **Patch: Codex's.** work/codex/takeover2/wire-gathering/proposal.patch has the same content as ours apart from one doc comment, `FSH (釣魚)` -> `FSH (漁師)`. I checked the comment against TC ClassJob 18, which reads 漁師. FINAL/wire-gathering.patch is regenerated from it against HEAD 26eea7f6 plus sys-gathering, and its added lines are identical to Codex's.
- **STATUS: merged, ours kept.** Codex's STATUS.redacted.md replaces the whole "Exactly what I ran" heading line with a sentence. I kept our heading and replaced only the path with `<scratchpad>/wg`, in ../STATUS.md.
- **hooks-reference: ours, regenerated.** Codex dropped it. The old copy failed `git apply --check` (Program.cs:97, HEAD drift), so FINAL/hooks-reference.patch was regenerated at 26eea7f6.

## Fixes applied
1. REVIEW fix 1 (required): STATUS.md no longer contains the absolute user scratch path.
2. REVIEW nit 2: the 漁師 comment (via Codex's patch).
3. Found here: P1 is now a guarded import, and P2/P3 test `e27g is not None`. See FINAL/HOOKS.md. Without the guard, a missing event_packets.py would crash the front at import time (MEASURED: `ModuleNotFoundError`). `harness/apply_hooks.py` was added to the lane.

## Files the patch adds (FINAL/wire-gathering.patch, sha256 e79731fc...7edb)
- src/Reimagined.OriginalFront/E27/GatheringWireChecks.cs
- src/Reimagined.OriginalFront/E27/GatheringWireHost.cs
- work/original-client-run/e27_gathering_test_wire.py
- work/original-client-run/e27_gathering_wire.py

FINAL/hooks-reference.patch (sha256 ba9312be...81be) is reference only. It edits Program.cs and bridge_front.py.

## Hooks the integrator must add
- H1-H4 in Program.cs and P1-P3 in bridge_front.py, by anchor text (FINAL/HOOKS.md).
- Suite runner entries and unset switches (FINAL/HOOKS.md).
- Prerequisite: sys-gathering's gathering-default-off.patch.

## Switches
- `OF_GATHER=1` (host attach and front; the sys-gathering GatheringGate name).
- `OF_GATHER_HANDLER_TYPE`, `OF_GATHER_SCENE` and `OF_GATHER_SELECT_MAP` (front). Their values are OPEN, and unset means closed.

All default unset = off.

## Playable after integration
0 quests, duties or items. No gathering node can be used. Still needed:
- Capability: a selectable MIN / BTN career. ClientQuests.ClassJobIds lacks BTN; adapt-crafting-gathering A1 adds it.
- Capability: a verified uses source and a success/yield source (RemainingSource / YieldSource). There is no local source today.
- Live O1: whether a node click sends 766, with which handler type and target form. Use the OF_SCENE_PROBE=1 tap as BTN near GatheringPoint 30013 in territory 148.
- Live O5/O6: the window scene and the return param layout.
- Live O7: whether nodes are client-placed or need ObjectSpawn.
- Live O8/O9: GatheringLog 936 and respawn timing.

Downstream, the doh-BTN / doh-MIN gathering quests would consume this once it works.

## Checks run (scratch `git archive HEAD` tree outside the repo; bundled dotnet with a private artifacts path; venv python -I -B -X utf8)
- `git apply --check` from the repo root: FINAL/wire-gathering.patch rc 0. Together with sys-gathering's patch: rc 0.
- A real apply in scratch of sys-gathering, then wire-gathering, then the hooks: OK. The hooks-reference patch also gives rc 0 after the two patches.
- OriginalFront build, gathering hooks only: 0 warnings, 0 errors (TreatWarningsAsErrors).
- OriginalFront build, gathering and crafting hooks together: 0 warnings, 0 errors.
- Host checks (harness `GatheringWireChecks.Run`, scratch project root and save dir): **E27-GATHER CHECKS 25/25**.
- `e27_gathering_test_wire.py`: **E27-GATHER FRONT 29/29**.
- Guard check:
  - With the E27 modules removed, the hooked bridge_front still imports, and `r_gather_result` falls back to `r_unknown`.
  - With event_packets.py removed, bridge_front imports and e27g is None.
  - An unguarded `import e27_gathering_wire` raises ModuleNotFoundError.
- Name spot-check against the installed TC sheets (local_excel.py), all verbatim:
  - ClassJob 16 採掘師/MIN, 17 園藝師/BTN, 18 漁師/FSH
  - GatheringType 0 採掘, 1 碎石, 2 採伐, 3 割草
  - Item 5509 乳膠, 5380 楓木原木

  That is 9 entries here. The REVIEW checked 18, including the GatheringPoint and GatheringItem rows.
- NOT run: the OriginalFront `--self-test` (H4), run-suites.sh, the client, and any server.

All of these are engineering checks only.

## Conflicts with other lanes
- **sys-gathering:** a hard compile dependency (rules and points.json, `OF_GATHER`). It is not a conflict.
- **adapt-crafting-gathering** (FINAL ready, `OF_DOH`): a second gathering rules pack (DohStage1Rules: 379 points, node states, respawn). It names "B5: gathering wire" as a future hook. This wire compiles against sys-gathering's GatheringRules, not DohStage1Rules. The integrator must pick one rules owner for gathering. If DohStage1Rules wins, this host needs an adapter.
- **Program.cs anchors:** shared with wire-crafting (H1/H3/H4). Both were built together cleanly.
- **Ids and switches:** no other register.json defines `gather-op` or `OF_GATHER` (grep of work/e27/lanes/*/register.json, */*/register.json and */FINAL/register.json). doh-MIN/FINAL/register.json mentions point 32843 only in a note that none of the 3 sys-gathering samples yields a MIN quest item. That is a reference, not a definition. doh-LTW/FINAL/register.json lists the same 3 sys-gathering points under `gatheringSamplePoints` (30012 採伐, 30013 採伐, 32843 採掘). The type names agree with GatheringType, so this is a consistent reference, not a conflicting definition. No other patch adds `E27/GatheringWire*` or `e27_gathering_*`.
