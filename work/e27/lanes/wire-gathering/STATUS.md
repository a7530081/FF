# wire-gathering (採集 wiring) - host + front entry points, default off

Lane folder: work/e27/lanes/wire-gathering/. Nothing was played; no game, server or listener was started. Engineering checks only;
nothing here shows client behaviour. Depends on work/e27/lanes/sys-gathering (rules + points.json), which must be applied first.

## Deliverables
| file | what |
|---|---|
| wire-gathering.patch | 4 NEW files: `src/Reimagined.OriginalFront/E27/GatheringWireHost.cs` (rules-side entry point), `src/Reimagined.OriginalFront/E27/GatheringWireChecks.cs` (offline replay of the host, 25 checks), `work/original-client-run/e27_gathering_wire.py` (front entry point + live-bridge adapter), `work/original-client-run/e27_gathering_test_wire.py` (offline packet replay, 29 checks) |
| HOOKS.md | the 7 one-line hooks (4 in Program.cs, 3 in bridge_front.py) by anchor text, plus apply order |
| hooks-reference.patch | the same 7 lines as a diff against HEAD f353b0fe (reference only; HOOKS.md is the authority) |

## Result table
| item | result | label |
|---|---|---|
| `git apply --check wire-gathering.patch` from repo root (main working tree, HEAD f353b0fe) | rc 0, writes nothing | MEASURED |
| same together with sys-gathering patch | rc 0 | MEASURED |
| `git apply --check hooks-reference.patch` on the dirty main tree | rc 1 (Program.cs differs near line 97); `-C1` rc 0; applies cleanly to a HEAD archive | MEASURED |
| scratch HEAD f353b0fe + sys-gathering + wire-gathering + hooks: OriginalFront build (TreatWarningsAsErrors) | 0 warnings, 0 errors | MEASURED |
| same without sys-gathering | CS0246 GatherPoint/GatherMember/GatherVisit/GatheringJournal (hard dependency) | MEASURED |
| GatheringWireChecks via a scratch harness exe (outside the repo) | E27-GATHER CHECKS 25/25 (twice, same dir) | MEASURED |
| e27_gathering_test_wire.py | E27-GATHER FRONT 29/29 | MEASURED |
| bridge_front.py with P1-P3 applied: import in scratch | ok, `BridgeConn.r_gather_result` present | MEASURED |
| OriginalFront `--self-test` with H4 | NOT RUN (full self-test not run in this lane) | OPEN |
| anything live | not run | OPEN |

Resolved (local evidence): 12 items (wire layouts used, ids, names, job/type names, dependency, hook anchors, see Evidence). Open: 9 (O1-O9).

## Switches (all default off / inert until registered)
- `OF_GATHER=1` (sys-gathering GatheringGate.EnvName): host attaches (TryAttach) and the front may consume packets. Unset: host null,
  every `gather-op` answered `gathering-disabled`; the front never consumes a packet.
- `OF_GATHER_HANDLER_TYPE` (OPEN value): handler type (handler >> 16) of a gathering node's 766. Unset/invalid, or equal to a type
  another flow owns (event_packets.HANDLER_TYPE) = nothing consumed.
- `OF_GATHER_SCENE` (OPEN value): window scene. Unset = an accepted open is finished at once (`window-unverified`).
- `OF_GATHER_SELECT_MAP` "slot=i,row=j" (OPEN value): EventReturn param indices. Unset = a return closes the event.
- Host `RemainingSource` / `YieldSource` (code properties, null): every open refused `remaining-unverified`, every select `yield-unverified`.
So even with every switch set, live content stays closed until O2/O3 are supplied.

## Flow (code)
766 (gathering handler type) -> front sends 721 EventStart echo and `gather-op open {ctx,target,handler,point=handler&0xFFFF,objectType}` ->
host: job (MIN/BTN) -> GatheringGate.Open context checks (point, territory, tool type, special node) -> uses -> `gather-result` with the
TC members -> front: refused = 177 finish + Conditions release; accepted = EventPlay(scene) or finish. 710 of that handler -> select
`{instance,slot,gatherRow}` -> host: yield -> GatheringRules.Select -> RunService.GrantItem (persisted) -> Resolve (visit + journal) ->
`gather-result` with an `inv-loot` (source "gather") -> front: existing r_inv_loot (835 + 488 rows 750/751), then 177 + close.
Never-stuck guards: second click while open = start+finish at once; no rules link = start+finish; zone change = host visit closed.

## Evidence
- MEASURED docs/original-client-event-packets.md: 766 layout {u64 target, u32 handler, u32 0} (line 154); EventReturn 710 family
  (line 161); EventStart 721 (line 94), EventPlay 502 family (line 95), EventFinish 177 (line 96); finish must echo the start (line 37);
  handler = (type << 16) | row (line 187); ObjectKind GatheringPoint 6 (line 207, REFERENCE name).
- MEASURED data/original-client/opcodes-tc-7.3.json: opcode 936 named GatheringLog (label verified, recorded_payload_size null): no
  layout, not used.
- MEASURED local TC sheets (tools/job_audit/local_excel read_sheet, named_tables/exd): ClassJob 16 採掘師 MIN, 17 園藝師 BTN, 18 漁師 FSH;
  GatheringType 0 採掘, 1 碎石, 2 採伐, 3 割草.
- MEASURED (via sys-gathering points.json, Codex extract, cross-checked 0 mismatches by doh-BTN lane): 30013 territory 148 type 2,
  slot 0 row 137 = 5509 乳膠, slot 1 row 133 = 5380 楓木原木; 30012 bonus 5; 32843 territory 134.
- MEASURED code: Program.cs `territory` field set in EnterTerritory (current main lines 84, 613); InventoryHost inv-loot shape;
  inventory_flow.loot_packets_from (line 268) is reused unchanged; RunService.GrantItem persists through store.Mutate.
- INFERRED: MIN = {採掘, 碎石}, BTN = {採伐, 割草} (from names; no sheet links GatheringType to ClassJob, also doh-BTN lane);
  GatheringPoint row = handler low 16 bits (handler rule applied to an unmeasured type); instance = the 766 target u64 as sent.
- IMPLEMENTATION CHOICE: one attempt per window (v1); item update before EventFinish; depleted instance stays depleted for the host's
  life; journal in memory; a late result's loot is still shown (835 is absolute).

## OPEN (shortest live measurement)
- O1 handler type / whether a node click sends 766 at all, and its target id form: as BTN in 148 near 30013's place, with
  `OF_SCENE_PROBE=1` (existing log-only tap), click a node; read the bridge log 766 line (handler >> 16, target). Blocked by O4.
- O2 uses per node, O3 success/yield per attempt: repeated real-session samples (Codex live-checklist); no local source.
- O4 no MIN/BTN career can be selected (ClientQuests.ClassJobIds has no BTN, ClientQuests.cs:89), and node visibility per class is unknown.
- O5 the window scene and its EventPlay params (OF_GATHER_SCENE), O6 the return param layout (OF_GATHER_SELECT_MAP): after O1, log the
  client's packets while the window is open (OF_SCENE_PROBE=1).
- O7 whether nodes are client-placed or need ObjectSpawn 786 kind 6 (event-packets U1). Clue only: local sheets ExportedGatheringPoint
  and GatheringPointTransient exist (not read here).
- O8 GatheringLog 936 layout/use (gather journal display) and journal persistence (SaveStore slot, sys-gathering hook 4).
- O9 respawn timing; special nodes (30012 bonus, 32843 subcategory) stay closed by the rules.

## Overlaps
- sys-gathering: rules/data owner; this lane only calls it. doh-BTN / doh-MIN: quest-side consumers of gathered items (their G4 gate);
  no quest or duty defined here. No other lane defines gather-op / E27 gathering front files (checked work/e27/lanes/*).

## Exactly what I ran (scratch C:/Users/a7530081/AppData/Local/Temp/claude/s/190163945200/scratchpad/wg, outside the repo)
1. `git archive HEAD src data/jobs data/original-client/items data/original-client/charamake-tc.json work/original-client-run | tar -x`
   into scratch (twice: a3d6bda8 for authoring, f353b0fe for the final run); `git init` there; `git apply` sys-gathering, wire-gathering,
   hooks-reference.
2. Harness project in scratch referencing the scratch OriginalFront csproj, calling `GatheringWireChecks.Run(root, dir, check)`;
   `work/engine_route/dotnet/dotnet build --artifacts-path <scratch>` with DOTNET_CLI_HOME / NUGET_PACKAGES / MSBuildEnableWorkloadResolver=false;
   ran the dll -> 25/25.
3. `work/original-client-study/venv/Scripts/python.exe -I -B -X utf8 e27_gathering_test_wire.py` in the scratch tree -> 29/29;
   `import bridge_front` with hooks -> ok.
4. From the repo root: `git apply --check` of the patches (results above). Read-only git otherwise; no main-tree file changed outside
   this folder.
