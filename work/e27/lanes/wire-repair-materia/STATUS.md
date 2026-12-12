# wire-repair-materia: lane STATUS (2026-12-12)

Patch: `wire-repair-materia.patch`. It adds 5 new files against HEAD 70e562f3 and edits nothing in the main tree. `git apply --check` from the repo root: rc 0. Integration hooks: HOOKS.md (3 C# lines, 6 Python lines).

**Counts: resolved 7 / open 7** (rows of the result table below; "resolved" means code or data, never client behaviour).

| File (new) | Role |
|---|---|
| src/Reimagined.OriginalFront/E27/RepairMateriaHost.cs | Rules-side entry. Messages in: `e27-repair-npc` (observe), `e27-repair` (npc / self), `e27-meld` (always refused). Answer: `e27-repair-result`. It re-checks the request's identity against the view and needs a verified quote (`NpcQuote`) and an atomic writer (`Commit`). The ledger records accepted keys only, and a repeat is refused with `already-applied`. A request with no key and no ctx is refused. A throwing view or writer gives `view-failed` / `commit-failed`. No Runs dependency. |
| src/Reimagined.OriginalFront/E27/RepairMateriaRunsAdapter.cs | Read-only conversion of `InventorySnapshot` to `RepairView`. Deliberately no writer. |
| src/Reimagined.OriginalFront/E27/RepairMateriaChecks.cs | Offline checks with an in-memory writer. Ids, fees and gil are FAKE. Holds `Golden`. |
| work/original-client-run/e27_repair_materia_front.py | Front side. A Talk 766 with handler 720915 is reported to the rules as `e27-repair-npc` and never answered. `e27-repair-result` becomes 835 via `inventory_flow.reply_to_server_change`, plus the mirror update. `REQUEST_DECODERS` is empty; `register_decoder` is provided. |
| work/original-client-run/e27_repair_materia_test.py | Offline replay test, 10 cases. It is named `e27_*` so the `test_*.py` glob in work/e14/run-suites.sh:87/150 does not pick it up before registration. It parses `Golden` out of RepairMateriaChecks.cs when that file is present. |

## Result table

| # | Item | State | Evidence |
|---|---|---|---|
| 1 | Repair NPC identification | resolved | MEASURED: every repair NPC placement in data/original-client/npcs/*.json (64 handler entries) carries CustomTalk 720915 `CmnDefNpcRepair_00019` (client-sheet). 720915 = (0x0B<<16)\|19, the CustomTalk type in event_packets.HANDLER_TYPE. Examples: 修修扎諾 @130 (32.88, 7.0, -81.30), 阿維里特 @131, 梅洛克 @133. Checked by `test_handlers_match_npc_data`. |
| 2 | Materia NPC handlers (identification only) | resolved | MEASURED, same files: 721253 `CmnDefMateriaMeld_00357` ×3, 721070 `CmnDefMateriaSlot_00174`, 721071 `CmnDefMateriaSlotTalk_00175`, 720980 `RegWilMaterialize_00084`, 720981 `RegWilMateriaCatalysts_00085`, 721172 `RegWilReduce_00276`. Agrees with the open-materia lane. |
| 3 | Talk 766 inbound, observe only | resolved | MEASURED layout: docs/original-client-event-packets.md §0.4, 16 B {u64 target, u32 handler, u32 0}. Never answered here, because CustomTalk is in event_flow.SCENE_UNSAFE_KINDS (event_flow.py:73). |
| 4 | Result outbound: condition | resolved (engineering) | MEASURED layout: 835, +0x22 condition u16, 30000 = 100 % (docs/original-client-inventory-packets.md §2.1; inventory_packets.py:116). The test checks the bytes. Client acceptance is untested. |
| 5 | Host rules: identity, full condition, container, fee, gil, resend, exceptions | resolved (code) | RepairMateriaChecks: 26 Check assertions plus a no-write assertion on every refusal case. All OK. |
| 6 | Stats after a repair | resolved (code reading) | MEASURED: Program.cs:2966-2968 drops condition-0 pieces from stats and says "the 15-tick re-apply picks up KO wear and repairs". No extra hook is needed. `ApplyPlayerStats(tick)` after an accepted repair would only make it immediate. |
| 7 | Split switches (front on, host off) | resolved (code reading) | MEASURED: the message switch of Program.Handle (Program.cs:691-878) has no `default` branch, so an unknown `e27-repair-npc` is silently ignored. Front off, host on: the host receives nothing. |
| 8 | B1: atomic writer of Condition + gil | OPEN (blocker) | MEASURED absence: the public RunService.Items.cs API (`GetInventorySnapshot`:118, `WearOnDeath`:169, `ChangeGil`:197, …) has no method that sets Condition on request. A new RunService partial is needed, outside the lane folders (HOOKS.md, last section). |
| 9 | B2: NPC fee | OPEN | MEASURED: ItemRepairPrice has 101 rows of one u16, in steps of 10 rows: 10, 30, 60, 120, 200, 300, 500, 600, 700, 800 (TC named_tables/exd via tools/job_audit/local_excel.py). INFERRED only: indexed by some level. Index and formula are unmeasured, so `NpcQuote` stays null and the host answers `fee-open`. |
| 10 | B3: client repair / meld request packet | OPEN | Not in docs/original-client-*-packets.md. docs/original-client-features.md:146 has only community names, which are not used. INFERRED clue, not used: 836 type-7 results 38/39 print LogMessage 1400 for kinds 0x170..0x177 (inventory doc §2.2), and the TC text of 1400 is 「您正處於防沉迷狀態，無法進行修理。」. |
| 11 | CustomTalk 720915 scene (what opens the repair window) | OPEN | No decoded CustomTalk Lua under data/story (quests only). The nj4h96 index was not rescanned. |
| 12 | Self repair | OPEN | Level gate, gain and dark-matter rule unmeasured, so the host answers `self-repair-open`. ItemRepairResource rows 1..8 = items 5594..5598, 10386, 17837, 33916 (MEASURED sheet; names not resolved here). |
| 13 | Materia meld / extract | OPEN | `ItemStack` has no materia field (ClientInventory.cs:35-43), so the host answers `materia-open`. Sheet data lives in the open-materia lane and is not duplicated. |
| 14 | Gil via 835 on container 2000 | OPEN (INFERRED) | Same path as the existing `gil` test aid (inventory_flow.loot_packets_from). Whether the client applies 835 to 2000/0 is not established; login uses 298. |

LogMessage rows identified but not sent (MEASURED TC text): 1385 修理好了「」。, 1387 沒有足夠的Gil來請求修理。, 1388 修理好了件道具。, 1392 沒有修理所必需的黑暗物質。, 1394 「」現在沒有修理的必要。, 1396 修理費：Gil。, 1399 這裡無法進行修理。. Their parameter encoding is unmeasured, so the front sends no 488.

Lane rules (INFERRED, mine, not measured behaviour):
- A repair is refused until the client has talked to a repair NPC (`no-repair-npc`).
- `NpcTarget` and the ledger live as long as the host object. A zone change, character switch or reconnect does not reset them.
- Ledger keys are the client ctx ids. Those restart when the client relaunches against the same rules process, so a key reused after a relaunch would be refused `already-applied`. A live decoder should therefore send a key that includes a session nonce.

Pre-existing finding (not fixed, outside the lane): inventory_flow.py:92 `_wire` drops `cond` when it is 0, so item_info:116 sends the default 30000. Gear worn to 0 % by KO (RunService.Items.cs:180 floors at 0) is then shown to the client as 100 %. The owner of inventory_flow needs a one-line fix there (`not in (None,)`), then a re-run of test_inventory_flow.

## Switches

`OF_REPAIR=1` (literal) enables both sides; the name is shared with sys-repair's proposal. Unset means inert: `on()` is false, the host is never constructed and the case never matches. Even when on, every repair is refused until B1 and B2 are supplied. The front never answers a client packet. It only reports to the rules and writes 835 from accepted results. Each host view call is `RunService.GetInventorySnapshot`, which is a persisted `store.Mutate` operation, not a pure read.

## Overlaps

- sys-repair (tools/repair_rules): Python rules, no caller. This lane is the wiring and does not import it. The C# host re-implements only the NPC-path checks.
- open-materia (data/original-client/e27-open-materia): quest and sheet data, not duplicated here.
- No quest or duty is defined here.

## What was run (session scratchpad only, outside the repo)

1. `git archive HEAD` (src/ plus 3 front modules) into scratch, with the new files added. `dotnet build src/Reimagined.OriginalFront` with a private --artifacts-path, using DOTNET_CLI_HOME / NUGET_PACKAGES / MSBuildEnableWorkloadResolver=false: 0 warnings, 0 errors (TreatWarningsAsErrors).
2. A fresh scratch dir with HEAD src, `git apply` of the final patch and the 3 HOOKS.md C# lines inserted into Program.cs. Build succeeded, 0 warnings, 0 errors. The code compiled but was not executed in the exe.
3. A scratch console project that compiles RepairMateriaHost.cs and RepairMateriaChecks.cs: `RepairMateriaChecks.Run()` printed "E27 repair-materia checks OK", rc 0. The runner is not in the patch. In-tree, the checks run only through the optional self-test line in HOOKS.md, which was never run.
4. `python -I -B -X utf8 e27_repair_materia_test.py` in the patched fresh dir, with a copy of data/original-client/npcs: 10 tests OK.
5. HEAD bridge_front.py with the 3 Python hooks inserted in scratch: `py_compile` OK. Not run.
6. `git apply --check work/e27/lanes/wire-repair-materia/wire-repair-materia.patch` from the repo root: rc 0.

Not run: OriginalFront self-test, any suite, the game, any server or listener, bridge_front at runtime.

## Shortest live measurements

1. **B3 + scene (top item).** Set `OF_SCENE_PROBE=1 OF_REPAIR=1`. Talk to 修修扎諾 (territory 130, about 32.9, 7.0, -81.3) with one equipped item below 100 %. Record:
   - whether the repair window opens without a server scene for 720915;
   - the client packet for repair, repair all and cancel (opcode, 355 kind, ClientTrigger cmd, payload).
   One `register_decoder(opcode, fn)` then completes the front.
2. **B2.** Read the fee the window shows for 3 items with different item and equip levels. Compare it with ItemRepairPrice rows 0..100.
3. **Gil 835.** After an accepted repair, check whether the gil display follows 835 on 2000/0. If it does not, switch to 298.
