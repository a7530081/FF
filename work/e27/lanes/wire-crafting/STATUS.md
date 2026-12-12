# wire-crafting lane STATUS (製作 system wiring)

**Result:** the host and front entry points exist as new files, with the hooks specified and a replay test. The rules port is unbound: with `OF_CRAFT=1` the host still refuses every craft op with `crafting-rules-not-attached` until HOOKS.md part B is done.

**Counts:** resolved 8 (entry points host+front, switch, 8 hooks, attempt ownership, 835 output path, candidate log rows by text, stub-data names, build+dispatch in scratch) / open 6 (the OPEN list at the end: start request, 109 window/progress packets, log-row origin, rule values, part B prerequisites, crafter id).

Every result below is an engineering check on a scratch copy. Nothing was run against the client. No crafting rules were exercised: the port in every check is a stub.

Labels:
- **MEASURED**: a command was run here, or a file:line or sheet row was read.
- **INFERRED**: deduced from code, docs or analogy.
- **OPEN**: unknown.

## Deliverables (lane folder work/e27/lanes/wire-crafting/)
- **`wire-crafting.patch`** adds 4 new files and edits nothing.
  - `git apply --check` from the repo root at HEAD 73e5d7ef (dirty working tree): **OK** (MEASURED). The scratch build base is a working-tree snapshot of src/ and work/original-client-run, not a clean HEAD checkout. All 8 hook anchors also occur exactly once in `git show HEAD:<file>` (MEASURED), and the hooked HEAD bridge_front.py compiles.
  - The files:
    - `src/Reimagined.OriginalFront/E27/CraftingWire.cs`: host entry point. It contains `ICraftingWirePort`, `CraftingWireBegin`, `CraftingWireSettle` and `CraftingWireHost` (`craft-sync` / `craft-op` start|complete|cancel). The host owns the attempt id; attempt keys carry a per-instance nonce.
    - `src/Reimagined.OriginalFront/E27/CraftingWireChecks.cs`: 21 host checks with the stub port (`StubPort`).
    - `work/original-client-run/e27_crafting_flow.py`: front entry points.
      - `on_command`: the labelled TEST AID control-file command `craft start <recipeId>|complete|cancel|sync`.
      - `on_result` / `on_state`: answer handling.
      - `packets_for_result`: one 835 per changed slot through `inventory_flow.reply_to_server_change`, plus the optional candidate log rows.
    - `work/original-client-run/e27_crafting_replay.py`: the offline replay, 30 checks.
- **`HOOKS.md`**:
  - Part A is 8 one-line hooks (4 in Program.cs, 4 in bridge_front.py), with anchors that are unique at HEAD and in the working tree.
  - Part B lists what is blocked.
- **`harness/`** (scratch tools, not part of the patch):
  - `make_patch.sh` builds the patch from `stage/`.
  - `apply_hooks.py` inserts part A into a copy.
  - `Runner*.txt` is the host check runner and fixture printer; `Driver*.txt` is the in-process Bridge driver.
  - `hookcheck.py` is the hooked bridge_front check.
  - `runner-out.txt` is the recorded runner output.
- **`stage/`**: the patch sources.

## Switches
| Switch | Where | Default | Effect |
|---|---|---|---|
| `OF_CRAFT=1` | host (read only in hook A2) and front (read per call) | unset = off | **Host:** builds `CraftingWireHost`; otherwise `Disabled()` answers. **Front:** handles the `craft` command and `craft-*` answers; otherwise it falls through to `r_unknown` as before. Same name as the sys-crafting rules gate. |
| `OF_CRAFT_LOG_LINES=1` | front | off | Adds the candidate SystemLogMessage rows. These rows are inert unless `OF_CRAFT=1` too. |

Inert until registered: none of the 4 files has a caller until the HOOKS.md part A lines are added.

## Result table
| Item | Result | Label |
|---|---|---|
| Patch applies to HEAD | `git apply --check` OK. Also applied with `git apply` in a scratch git copy. | MEASURED |
| OriginalFront build with the patch only | 0 warnings, 0 errors (TreatWarningsAsErrors) | MEASURED (scratch copy of src/, private artifacts path) |
| OriginalFront build with patch + part A hooks | 0 warnings, 0 errors; the rebuilt dll carries the hook strings | MEASURED |
| Host checks (`CraftingWireChecks.Run`) | 21/21 (includes: an attempt belongs to the character that started it) (harness/runner-out.txt) | MEASURED (runner linking the 2 E27 files + Reimagined.Runs) |
| Hooked Bridge dispatch (in-process, no socket, project data read-only from the repo, state in scratch) | **Off:** `craft-sync` gives `craft-state enabled:false`, and start/complete give `crafting-disabled`. **On:** `craft-state enabled:true attached:false`, and start/complete give `crafting-rules-not-attached` with a log line. | MEASURED |
| Front replay `e27_crafting_replay.py` | 30/30. **Off:** nothing sent, `r_unknown`. **On:** request shapes, then 4 x 835 decoded at the doc offsets, the mirror, cancel, sync, unknown ctx. **Log lines:** rows 1150/1156/1157/1161/1144/1134 decoded. Data: item names, LogMessage texts. | MEASURED (scratch copy with patch + hooks) |
| Hooked bridge_front (`hookcheck.py`) | Imports with the hooks. `BridgeConn.r_craft_result` / `r_craft_state` go to `r_unknown` when off. `BridgeConn.command('craft start 1')` sends the craft-op, and the complete answer sends 4 x 835. | MEASURED |
| Client accepts or displays any of this | not run | OPEN |

## Evidence
### Packets and docs
- **835 UpdateInventorySlot** (MEASURED doc): ItemInfo layout, applied at once (handler 0xa833f0). docs/original-client-inventory-packets.md:144 (table) and 4.5 (gain sequence).
- **SystemLogMessage 488** (MEASURED doc): the generic branch prints the LogMessage row (same doc, 4.5).
- **Builders reused:** inventory_packets.py:116,214 and inventory_flow.py:247.
- **CraftingLog 109:** the opcode name is "verified" in data/original-client/opcodes-tc-7.3.json (FFXIVOpcodes TW 7.3 + dispatcher). Its payload layout and direction of use are not in any doc (OPEN).
- **No crafting client request is decoded** in any docs/original-client-*-packets.md: Synthesis window, crafting actions, crafting log open (OPEN).
- **Chat 674** was never seen in a log (docs/original-client-features.md:29), so no chat hook is offered.
- **752/168** are EventResume-family members, not DesynthResult (docs/original-client-event-packets.md:46,410).

### Local TC data
- **LogMessage_0_tc.exd Column0** (MEASURED via tools/job_audit/local_excel.py):
  - 1150 `開始製作「」。`, 1151 `…×…`, 1156 `製作「」成功！`, 1157 `…×…成功！`
  - 1160 `製作失敗了……`, 1161 `中止了製作作業。`
  - 1134 `的背包已滿，無法進行製作作業。`, 1144 `素材不足，無法進行製作作業。`, 1145 `水晶不足…`, 1146 `素材與水晶不足…`
  - 1135-1142 wrong class for 木工師 / 鍛造師 / 甲冑師 / 金工師 / 皮革師 / 裁縫師 / 鍊金術師 / 烹調師, and 1143 level.
  - **INFERRED:** that the original server sends these rows for synthesis (the client might print some itself), and the param order (item = IntegerParameter(1), count = (2), by analogy with 750/751, doc 4.5).
- **CraftType sheet** rows 0-7 (MEASURED): 木工 鍛造 甲冑 金工 皮革 裁縫 鍊金 烹調.
- **Stub data:**
  - Recipe row 1 raw columns contain 1 (CraftType), 5056, 5106, 5107, 2 (MEASURED here).
  - The amounts (5106 x2, 5107 x1, 2 x1) come from sys-crafting recipes.sample.json / the Codex extract and were not re-mapped here (INFERRED).
  - Names verbatim from data/original-client/items/items.json (MEASURED in the replay): 2 火之碎晶, 5056 青銅錠, 5106 銅礦, 5107 錫礦.

### Repo code
- **No atomic multi-item mutation:** grep of all 15 RunService partials: the public item `store.Mutate` methods (RunService.Items.cs:131-211 InventoryOperate/GrantItem/ChangeGil/GrantEnemyLoot, RunService.Quests.cs:157 QuestHandOver, StationField.cs:158 StationTradeItem, RunService.Store.cs:68 StoreUseItem, shop buy) are each bound to their own data; none takes a recipe's materials and grants its result in one mutation (MEASURED). That is why the port is unbound and not faked.
- **Front dispatch:** `getattr(self, 'r_' + t, self.r_unknown)` (bridge_front.py on_rules) is why P3/P4 are plain methods (MEASURED).

## Overlaps with other lanes
- **sys-crafting** (`tools/systems_pack/crafting/CraftingRules.cs`, `OF_CRAFT`) holds the rules this host must reach (part B). This lane defines no recipe and no rule, so the two do not duplicate each other.
- **doh-CRP / doh-CUL / other doh-\*** define crafter class quests; deliveries of crafted items depend on a working craft loop. No quest or duty is defined here.
- **wire-teleport, wire-shops, wire-gold-saucer** also add files under `E27/`. The names differ (`CraftingWire*`), and none of the hook anchors here is one wire-teleport uses (MEASURED against its apply_hooks.py).

## What I ran
- `git apply --check` from the repo root (read-only).
- In scratch `C:/Users/a7530081/AppData/Local/Temp/claude/s/190163945200/scratchpad/wc`:
  1. A git copy of src/{Runs,Server,Combat,Geometry,OriginalFront} (no bin/obj), plus every top-level work/original-client-run/*.py, items.json and tools/job_audit/local_excel.py.
  2. `git apply` of the patch.
  3. `work/engine_route/dotnet/dotnet.exe build` of OriginalFront, with `DOTNET_CLI_HOME` / `NUGET_PACKAGES` / `MSBuildEnableWorkloadResolver=false` and a private `--artifacts-path`.
  4. `apply_hooks.py` on the copy, then a rebuild.
  5. The runner (host checks and fixture), then the driver (Bridge in-process `--port 0`, no listener, project root = repo read-only, state dir in scratch).
  6. venv python `-I -B -X utf8` on `e27_crafting_replay.py <TC exd>`, then `hookcheck.py`.
- Driver write check: after a driver run, `find data config -newer <marker>` found no file and the career state went to the scratch state dir (MEASURED).
- Not run: work/e14/run-suites.sh, the full `--self-test`, the game, any server or listener.

## OPEN, and the shortest live measurement for each
1. **Client request that starts a synthesis** (crafting log 製作筆記 → 開始製作) and each craft action.
   - Measurement: as 鍛造師 with recipe 1 materials, open the log and press start once. Record every client zone IPC (opcode + hex) from the click to the window; then press one action and cancel.
   - This tells whether start is a ClientTrigger, an EventStart (handler type) or its own opcode.
2. **What the server must send to open the Synthesis window and report progress, quality and durability.** CraftingLog 109's layout and use are unknown, and there is no server to record from.
   - Measurement: static read of the 109 handler (`main_dispatch_case 017c2e92`, forwarder `01fb3110`) in the exe copy, then a live injection test of one 109 after start.
3. **Whether the chat rows 1150/1156/1161 come from the server or are printed by the client.**
   - Measurement: in the same session, with `OF_CRAFT_LOG_LINES` off, see whether the lines appear by themselves.
4. **Rules values:**
   - progress, quality, durability, CP and EXP formulas;
   - failure and cancel material cost;
   - HQ rules;
   - when crystals are taken.
   - Measurement: the Codex live checklist (work/codex/systems/crafting/live-checklist.md).
5. **Part B prerequisites:** the full Recipe table extract, a RunService atomic settle method, persistence of attempt keys, and the CraftType / level source.
6. **The crafter content id** (ItemInfo +0x18) on crafted results is sent as 0. Whether the client shows a signature from it is OPEN.
