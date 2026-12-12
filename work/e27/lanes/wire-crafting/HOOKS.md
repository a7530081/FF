# wire-crafting HOOKS (製作)

Apply `wire-crafting.patch` first (4 new files). Then add these lines verbatim. Each anchor occurs exactly once both in `git show HEAD:<file>` at HEAD 73e5d7ef and in the dirty working tree of 2026-12-12 21:0x (MEASURED `grep -cF`; P3/P4 deliberately avoid the uncommitted `r_quest_battle_enter`). The lines are what `harness/apply_hooks.py` inserts in its scratch-copy check.
Switch: `OF_CRAFT=1` on the host process and on the front process. It is the same name as the sys-crafting rules pack. Unset means off.
Second front switch: `OF_CRAFT_LOG_LINES=1` (default off) turns on the candidate chat rows. Leave both unset in work/e14/run-suites.sh, like the other `OF_*` switches.

## Part A: applies at HEAD (port unbound, so an enabled host only refuses)

| # | File | Anchor (existing line) | Where | Line to add |
|---|---|---|---|---|
| A1 | src/Reimagined.OriginalFront/Program.cs | `    private StoreHost? storeHost;` | after | `    private E27.CraftingWireHost? craftHost;   // E27 wire-crafting (E27/CraftingWire.cs), only with OF_CRAFT=1; port unbound = refusals, work/e27/lanes/wire-crafting/HOOKS.md` |
| A2 | src/Reimagined.OriginalFront/Program.cs | `        inventory = new InventoryHost(runs, Op, Say);` | after | `        if (Environment.GetEnvironmentVariable(E27.CraftingWireHost.Switch) == "1") craftHost = new E27.CraftingWireHost(true, null, Op, Say);   // E27 wire-crafting: rules port OPEN (HOOKS.md part B)` |
| A3 | src/Reimagined.OriginalFront/Program.cs | `            case "inv-sync":` | before | `            case "craft-sync" or "craft-op": Emit(craftHost?.Handle(m) ?? E27.CraftingWireHost.Disabled(m)); break;   // E27 wire-crafting` |
| A4 | src/Reimagined.OriginalFront/Program.cs | `        TrialMoveChecks.Run(a, dir, Check);` | after | `        E27.CraftingWireChecks.Run(Check);   // E27 wire-crafting (E27/CraftingWireChecks.cs): stub port, reads no switch` |
| P1 | work/original-client-run/bridge_front.py | `import weather_front as wf` | after | `import e27_crafting_flow as e27c   # noqa: E402  (E27 wire-crafting: every hook tests e27c.on() = OF_CRAFT=1 first)` |
| P2 | work/original-client-run/bridge_front.py | `    def command(self, cmd, why):` | after | `        if e27c.on_command(self, cmd): return   # E27 wire-crafting TEST AID (craft start <recipe>\|complete\|cancel\|sync; OF_CRAFT=1 only)` |
| P3 | work/original-client-run/bridge_front.py | `    def r_unknown(self, m):` | before | `    def r_craft_result(self, m): return e27c.on_result(self, m)     # E27 wire-crafting (off: r_unknown as before)` |
| P4 | work/original-client-run/bridge_front.py | `    def r_unknown(self, m):` | before (after P3) | `    def r_craft_state(self, m): return e27c.on_state(self, m)       # E27 wire-crafting (off: r_unknown as before)` |

In P2, the `\|` is Markdown table escaping only. The source line uses a plain `|`.

### Behaviour changes with the switch off
- **Host:** before A3 there is no `craft-*` case in `Bridge.Handle`, so such a message got no craft answer (INFERRED from the missing case; not run). After A3 it gets a `crafting-disabled` refusal (MEASURED in the scratch driver). The front never sends these messages while off.
- **Front:**
  - P2 returns False, so `command()` runs unchanged.
  - P3 and P4 forward to `r_unknown`, which is the same as before the hooks: `getattr(self, 'r_' + t, self.r_unknown)`.
  - P1 imports a module that reads no file at import.
- **Self-test:** A4 adds 21 checks to `--self-test` and reads no environment variable.

### Optional (integrator's choice; neither is needed for part A)
- **Suite glob:** rename `work/original-client-run/e27_crafting_replay.py` to `test_e27_crafting_replay.py` so the `ls test_*.py` glob in run-suites.sh picks it up. As delivered it stays out of the glob, following the lane naming rule.
- **No chat (674) hook:** none is offered. `docs/original-client-features.md:29` says 674 was never seen in a log. The control file (`play-control.txt` → `command()`) is the trigger.

## Part B: blocked, needs work outside this lane first (not one-line today)
1. Move `CraftingRules.cs` from sys-crafting (`tools/systems_pack/crafting`) into `src/Reimagined.Runs`.
2. Add one RunService partial with these methods:
   - `CraftBegin(Operation, recipeId)`: reads the job and level from Career, and the materials from the TC inventory.
   - `CraftSettle(Operation, recipeId, attemptKey)`: one `store.Mutate` that takes the materials, grants the result and records `attemptKey` as settled. It returns `SlotChange` lists.
   - `CraftCancel`.
3. Persist the attempt keys. No save field exists for them (OPEN).
4. Load a recipe table. Only 3 sample rows exist, in sys-crafting `recipes.sample.json`. The full Recipe and RecipeLevelTable are not in data/original-client.
5. Then write an adapter class `E27/CraftingRunsPort.cs : ICraftingWirePort` over those methods, and change A2's `null` to `new E27.CraftingRunsPort(runs)`. That edit is the only one-line hook of part B.

No RunService public method at HEAD can take several materials and grant a result in one mutation. `GrantItem` and the per-unit `InventoryOperate("consume")` are separate mutations (MEASURED, src/Reimagined.Runs/RunService.Items.cs:131,187). For that reason the port is not faked with them.
