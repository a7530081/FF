# wire-teleport lane (patch lane; main tree untouched)

System: teleport 傳送 / aethernet 都市傳送網. Sources: work/e26/plan/systems-wiring.md section 4, work/e27/lanes/sys-teleport (spec lane), work/e27/lanes/open-aetheryte,
work/codex/systems/teleport (clues only, re-checked against data/original-client/travel/aetherytes.json and RunService.Travel.cs), docs/original-client-travel-packets.md,
docs/original-client-event-packets.md.

## Deliverables
| File | What |
|---|---|
| wire-teleport-0001.patch | 3 NEW files: `src/Reimagined.OriginalFront/E27/TeleportWire.cs` (host guard), `work/original-client-run/e27_teleport_wire.py` (front entry points + offline replay driver), `work/original-client-run/test_e27_teleport_wire.py` (13 replay checks). sha256 a4f2fad4...f62d5. `git apply --check` from repo root at HEAD 70e562f3: OK (writes nothing). |
| HOOKS.md | 7 one-line additions (3 Program.cs, 2 bridge_front.py, 2 event_flow.py) with anchors. |
| harness/ | scratch-only: make_patch.py (stage/ -> patch), apply_hooks.py (inserts the HOOKS lines into a COPY), Harness.csproj.txt + Main.cs.txt (C# self-check). |
| stage/ | the patch's files unpacked (source of the patch). Note: stage/*.cs and harness/*.txt are git-ignored by an existing rule; the patch carries the .cs. |

## Switch
`OF_E27_TELEPORT=1` (new; default unset = off). Host: `TeleportWire.Attach` returns null when unset, so H3 is a null-conditional no-op. Front: `e27tp.on()` per call. Inert until HOOKS.md is applied.
Alternative, not addition, to sys-teleport's `ref-default-off-teleport.patch` / `OF_AETHERNET_VALIDATE_SOURCE` (same refusal; integrate one).

## Result table
| Item | Result | Label |
|---|---|---|
| Host guard: aethernet `from` row territory != host territory -> travel-result refused `wrong-source-territory`, code 4, rules never called (position untouched) | done, SelfCheck PASS | engineering; source column MEASURED (aetherytes.json `territory` = Aetheryte +0x2c, docs travel-packets section 4) |
| Host territory 0 -> pass through (no fallback guess; Codex/sys-teleport fall back to TownLocation, not available to the host guard) | done | implementation_choice |
| Every grouped row (group != 0) passes in its own territory (no false refusal from data) | PASS (C# and Python) | MEASURED data check |
| Front ACS 203 code clamp for teleport-query replies: accepted -> 0; refused -> 2/4/5/6 kept, 0 or anything else -> 4 | done | client codes MEASURED 0xa1cb50; refused-0 risk INFERRED (no current rules path returns code 0 for teleport-query; RunService.Travel.cs:98-113 all set 2/4/5/6) |
| Front aethernet precheck note (rules order RunService.Travel.cs:216-220 + guard), diagnostic only | done | engineering |
| Replay: CT 202 {9,0,0} -> teleport-query 9 -> ACS 203 {0,9,0} (522, 32 B) | PASS | layouts MEASURED (docs travel section 2.1 / 3.1) |
| Replay: 473 {type 1, id 5, seq 7} -> teleport-commit; CT 204 -> teleport-cancel; 473 id 6 -> return | PASS | MEASURED layout; cast timing OPEN (#11) |
| Replay: 766 {0x1003f9ac0, 0x50022} + 710 [4,9] in 130 -> finish first, then aethernet 34->9 | PASS | values MEASURED e14-t3 (docs travel section 8) |
| Replay: same in territory 140 -> precheck wrong-source; refused result -> ACS 203 {4, 9} | PASS | stub rules; client effect OPEN |
| Replay: 34->35 attuned {34,9} -> not-attuned (matches e14-b2 rules refusal) | PASS | MEASURED e14-b2 |
| Replay: 710 [4,0] and [] -> finish, no travel op | PASS | MEASURED returns e14-t3 |
| C# switch/WrongSource/ClientReplyCodes equal the Python constants (test reads the .cs) | PASS | engineering |
| Counts | resolved 11 / open 5 | |

## Ran (exactly)
1. `python -I -B -X utf8 harness/make_patch.py`; `git apply --check work/e27/lanes/wire-teleport/wire-teleport-0001.patch` at repo root: OK.
2. Scratch (outside repo, `%TEMP%/claude/.../scratchpad/wt4`): `git archive HEAD` of travel_packets.py, travel_flow.py, event_packets.py, aetherytes.json; `git apply` the patch; `python -I -B -X utf8 -W error test_e27_teleport_wire.py`: 13 tests OK.
3. Scratch `wt`: harness (TeleportWire.cs + TravelHost.cs + Reimagined.Runs), work/engine_route/dotnet with DOTNET_CLI_HOME/NUGET_PACKAGES/MSBuildEnableWorkloadResolver=false, private --artifacts-path: `PASS TeleportWire.SelfCheck (68 rows)`, Attach null with switch unset, non-null with it set.
4. Scratch `wt2`: `git archive HEAD src` + bridge_front.py + event_flow.py, patch applied, `apply_hooks.py` (all 7 anchors found once), `dotnet build` Reimagined.OriginalFront: build succeeded (warnings as errors); py_compile of hooked bridge_front.py and event_flow.py OK.
5. Scratch `wt3`: copies of the working-tree Program.cs / bridge_front.py / event_flow.py: all 7 anchors found once, py_compile OK.
Not run: Travel.Checks, test_travel_flow.py, test_travel_front.py, the bridge, any server or the client.

## OPEN (with the shortest live measurement)
1. What the client shows/does for a refused aethernet after the menu (front sends ACS 203 {4, dest} + 792 release; code 4 prints LogMessage 1661, which is a teleport line). Measure: OF_E27_TELEPORT=1, stand in 130, send `travel-op aethernet` with a 131 shard as `from` (or click a shard after a stale territory), capture frame + whether the character can move within 5 s.
2. ctx.Territory reliability at aethernet use (opening, duty, right after a zone line); a stale value would refuse a legal jump. Measure: log `territory` in H3 for each aethernet click across those states (sys-teleport top item).
3. Teleport (Action 5) unlock for the client's own cast (e14-t2: 「該技能還沒有學會。」 then CT 204). Unlock source not traced (open-aetheryte: Action 5 UnlockLink 4). Measure: fresh session, CT 202 from the client's own Teleport window, see whether 473 type 1 id 5 follows.
4. Teleport fee: client GetTeleportCost 0xa1d390 vs project `teleport-fee-v1`. Measure: open the Teleport window, compare 2-3 displayed costs.
5. 473 teleport arrival time (cast start vs end, docs section 7 #11). Measure: log timestamp of 473 against the end of the client cast bar.

## Overlaps
- sys-teleport: same rule; this lane is the host-side, no-RunService-edit alternative. open-aetheryte: handler rule 0x50000+id reused (no data duplicated). No quest/duty defined here.
