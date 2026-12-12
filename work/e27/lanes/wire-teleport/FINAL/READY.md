# wire-teleport FINAL (2026-12-12, base HEAD 26eea7f6)

## Verdict
ready

This is engineering-only evidence: offline checks and replays in scratch. Nothing ran against the client, the live session or any server.

## Codex version
Codex's version is used for the hooks. work/codex/takeover2/wire-teleport/proposal.patch changes only HOOKS.md and harness/apply_hooks.py.
- F1/F3 now use `try: import e27_teleport_wire as e27tp / except ImportError: e27tp = None`, and F2/F4 test `e27tp is not None and e27tp.on()`.
- The helper keeps the target file's newline.

Decision per fix:
- **F1/F3 guarded import: taken from Codex.** It is exactly REVIEW.md's must-fix. The proposal applies cleanly to the current lane files. Its verify.py was static (AST only), so I tested the behaviour myself:
  - With travel_flow.py and travel_packets.py removed in scratch, `import e27_teleport_wire` raises ModuleNotFoundError (an ImportError).
  - The hooked event_flow imports with e27tp = None.
  - The hooked bridge_front import block gives tfl = None and e27tp = None.
- **F2/F4 null guard: taken from Codex** (needed with F1/F3).
- **Multi-line insert in apply_hooks (`line.replace('\n', nl)`): taken from Codex** (needed for the 4-line F1/F3 on CRLF files).
- **Patch content: ours, plus one fix of my own.** This is review nit 1. `aethernet_precheck` now tests wrong-source-territory first, because host hook H3 runs before the rules. With the switch on, the front note now predicts the same reason the host answers. I added one test for that: 34 used in 140 with 35 not attuned gives wrong-source-territory. Codex did not touch the patch.

Codex's proposal names base a071209f, while verified.json says c8be4ac6. I diffed it against the current lane files and it applied cleanly.

## Files the patch adds (3, all new, nothing modified)
- src/Reimagined.OriginalFront/E27/TeleportWire.cs
- work/original-client-run/e27_teleport_wire.py
- work/original-client-run/test_e27_teleport_wire.py

The test file matches the `test_*.py` glob, so run-suites.sh picks it up as soon as the patch is applied. The new tools/suite/run.py selects front `test_*.py` by a static import scan (py_dependents), so it runs whenever a changed front module is imported by the test.

FINAL/wire-teleport-0001.patch has sha256 78e7014a03e37d9717d860651a598a4415e70fbcb3f2acf44ded13798587ccd2. It replaces ../wire-teleport-0001.patch. ../stage/ and ../harness/apply_hooks.py were synced to the FINAL files, so ../harness/make_patch.py now reproduces this content. ../HOOKS.md is marked superseded.

## Hooks the integrator must add (FINAL/HOOKS.md; FINAL/apply_hooks.py does all 7 on a copy)
- **Program.cs:**
  - H1: field after `travelHost`.
  - H2: `TeleportWire.Attach(travelCatalog, ...)` after the `travelHost = new TravelHost(...)` statement.
  - H3: the guard after `if (travelHost is null) {...}` in the travel-op case.
- **bridge_front.py:**
  - F1: guarded import.
  - F2: the ACS 203 code clamp before the teleport-query reply.
- **event_flow.py:**
  - F3: guarded import.
  - F4: the aethernet note.
- **Suite runner:** add OF_E27_TELEPORT to run-suites.sh's unset list. tools/suite/run.py already strips every `OF_*` variable from the test environment (run.py:163), so it needs no change.

## Switch name
OF_E27_TELEPORT. It is off by default, and only the exact value "1" turns it on.

## What it makes playable
No new quests, duties or items. Aetheryte, aethernet and teleport were already served at HEAD. With the switch on, an aethernet jump whose source shard is not in the host's territory is refused with `wrong-source-territory` (code 4), and a refused teleport-query is never sent to the client as code 0.

These still need a live measurement (all OPEN; see ../STATUS.md):
1. What the client shows for a refused aethernet after the menu (ACS 203 {4,dest} + 792), and whether the character can still move.
2. Whether ctx.Territory is reliable at aethernet use (opening, duty, right after a zone line). A stale value would refuse a legal jump, so measure this before enabling the switch.
3. The Teleport (Action 5) unlock for the client's own cast.
4. The teleport fee: client GetTeleportCost against `teleport-fee-v1`.
5. When the 473 arrival happens relative to the cast bar.

## Checks run
The scratch tree is `git archive HEAD` of src, the top-level work/original-client-run/*.py and data/original-client, plus a stub docs/MASTER-SPEC-V3.1.md. The wire-teleport and wire-shops patches and all 14 hooks were applied together.
- `git apply --check FINAL/wire-teleport-0001.patch` from the repo root at 26eea7f6: OK.
- All 7 anchors were found exactly once at 26eea7f6, and the FINAL helper hooked all 7.
- `dotnet build` of hooked Reimagined.OriginalFront with TreatWarningsAsErrors: 0 warnings, 0 errors.
- Harness: `PASS TeleportWire.SelfCheck (68 rows)`. Attach returns null with the switch unset and non-null with it set.
- `test_e27_teleport_wire.py -W error`: **14 tests OK** (13 original + 1 new).
- ImportError fallback (described above): PASS.
- Existing front tests with the switch unset:
  - test_travel_flow: 17 OK.
  - test_travel_front: 28/28.
  - test_travel_packets: 18 OK (2 skipped).
  - test_event_flow: hooked and unhooked give the same PASS/FAIL list (65 PASS, plus 2 environment-only FAILs from missing work/e24 data).
- Not run: Travel.Checks, run-suites.sh, the front exe, the client, any server.

## Conflicts with other lanes
- **sys-teleport:** same refusal under a different switch (OF_AETHERNET_VALIDATE_SOURCE). sys-teleport/FINAL/READY.md already says `superseded-by wire-teleport`. Integrate only this lane.
- **Ids:** this lane defines none. No register.json defines aetheryte ids. open-aetheryte only reuses the 0x50000+id handler rule, with no data duplicated.
- **Files:** no other lane patch adds these 3 paths.
- **Hooks:** no other lane's HOOKS.md uses these 7 anchors.

**Remaining nits (no block; recorded with the conflicts).**
- ../STATUS.md cites HEAD 70e562f3. FINAL/HOOKS.md now cites 26eea7f6.
- Because H3 runs before the rules, a wrong-source jump during combat or a run is refused as wrong-source-territory rather than with the rules' gate reason. This is harmless.

**Final re-check (part of the checks run).**
At HEAD 1e7f4146 (HEAD moved during this pass: 26eea7f6 -> 54c880c4 -> 4dbd7f33 -> 1e7f4146), `git apply --check --whitespace=error` passes for this FINAL patch from the repo root. `git diff 26eea7f6 1e7f4146` shows no change under src/Reimagined.OriginalFront, src/Reimagined.Runs, the hooked or imported front files (event_flow, bridge_front, travel_flow, travel_packets, event_packets), or the data/tools inputs (data/original-client/{travel,items,quests,npcs,duties}, data/story, data/territories, tools/story). The scratch runs above therefore hold at that HEAD.
