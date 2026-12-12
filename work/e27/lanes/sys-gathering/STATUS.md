# sys-gathering (採集) - rules-side entry spec + default-off patch

NOT queued for integration. Library only; no caller exists in main.

## Deliverable
- gathering-default-off.patch: 6 NEW files, `git apply --check` from repo root = ok (HEAD at time of run).
  - src/Reimagined.Runs/GatheringRules.cs (Codex pack, unchanged: GatherPoint/GatherVisit/GatheringJournal/GatheringRules Open/Select/Resolve/Close)
  - src/Reimagined.Runs/GatheringGate.cs (new, mine): `GatheringGate.Open(...)` returns "gathering-disabled" and leaves the visit untouched unless env `OF_GATHER`=="1". Host-owned, never client data.
  - tests/Reimagined.Gathering.Checks/{Program.cs,.csproj}: Codex's 14 checks + 3 gate checks; runs without args against the in-repo data file.
  - data/original-client/systems/gathering/points.json (copy of work/codex/systems/gathering/out/points.json, 3 points) and register.json (enabled:false, integrator metadata; no shared list edited).
- Switch name: OF_GATHER (PROPOSED, mine; not from any Codex file). Inert until a host calls GatheringGate.

## Evidence
- MEASURED: in a scratch copy of HEAD (git archive of src/Reimagined.Runs + items data) with the patch applied, `dotnet build` of Gathering.Checks succeeded (0 errors) and the dll printed "GATHERING CHECKS 17/17" (17 PASS lines). Not run on the real main tree.
- MEASURED (Codex pack, work/codex/systems/gathering/spec.md + out/points.json): 30013 -> territory 148/base 11, slot0 gatherRow 137 = item 5509 乳膠, slot1 133 = 5380 楓木原木; 30012 same base with Bonus [5]; 32843 -> territory 134/base 654, row 10377 = item 28766. Names read from local TC sheets by Codex's extract.py (hashes in verification.json); I did not re-run extract.py.
- MEASURED: docs/original-client-event-packets.md:207-208 lists ObjectKind GatheringPoint = 6 (REFERENCE ClientStructs), EObj = 7; spawn opcode 786 is EObj-only (line 98, 222).
- INFERRED: gathering nodes would need an ObjectSpawn with kind 6 (or client-local placement as with ENpc/EObj, open question U1, event-packets.md:363).
- OPEN: all opcodes/packet layouts for the gather window, select, result, close; no packet doc covers gathering (grep of docs/original-client-*-packets.md for gather found only the ObjectKind row).
- OPEN: hit rate, yield, remaining uses, respawn, visibility, bonus (30012) and 32843 special nodes (Open returns "special-node-unverified"), node placement (only 3 points; GatheringPoint row is NOT a map placement).

## Must exist first (hooks)
1. Node placement table + instance spawn/binding (host) giving verified visible/reachable instance id, territory, tool type, remaining; front sends kind-6 actor or confirms client-local nodes (U1, live).
2. Job/tool equipped check source (GatheringType vs equipped MIN/BTN/FSH tool).
3. Authoritative resolver for quantity/remaining (rules refuse to invent them).
4. SaveStore slot: GatherVisit + GatheringJournal committed in the same transaction as ClientInventory; new visit id per reconnect/re-entry.
5. Front verbs/packets for open/select/result/close, plus ordering of close vs inventory update (live-checklist.md in Codex pack).
6. Host reads OF_GATHER (unset in work/e14/run-suites.sh like other OF_*) and routes through GatheringGate; add the csproj to the suite runner.

## Not run
Main-tree build/tests, run-suites.sh, anything live. Codex's 14/14 was on its own copy. Questions only a live session can answer: node visibility/actor kind, wire layout, yield/rate samples, respawn, bonus nodes.
