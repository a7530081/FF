# wire-repair-materia: hooks for the integrator

The patch `wire-repair-materia.patch` only adds new files. Nothing calls them until the hooks below are added. Every hook is guarded by `OF_REPAIR=1` (literal value). With the switch unset, `e27rm.on()` is false, `e27Repair` stays null and the new `case` never matches.

Anchors are quoted text, not line numbers, because the tree is dirty. Each anchor occurs exactly once, both at HEAD 70e562f3 and in the working tree (checked with `grep -cF`). Never set `OF_REPAIR` in work/e14/run-suites.sh.

## C#: src/Reimagined.OriginalFront/Program.cs (3 lines)

1. Field. Insert after the line `    private InventoryHost? inventory;`:
```
    private E27.RepairMateriaHost? e27Repair;   // E27 wire-repair-materia (OF_REPAIR=1, default off): work/e27/lanes/wire-repair-materia/HOOKS.md
```
2. Construction. Insert after the line `        inventory = new InventoryHost(runs, Op, Say);`:
```
        if (E27.RepairMateriaHost.SwitchOn) e27Repair = new E27.RepairMateriaHost(() => E27.RepairMateriaRunsAdapter.View(runs.GetInventorySnapshot(Op("e27-repair-view"))), Say);
```
3. Message case. Insert before the line `            case "inv-sync":`:
```
            case E27.RepairMateriaHost.NpcMessage or E27.RepairMateriaHost.RepairMessage or E27.RepairMateriaHost.MeldMessage when e27Repair is not null: if (e27Repair.Handle(m) is { } e27Answer) Emit(e27Answer); break;
```
Note: the view delegate calls `runs.GetInventorySnapshot`, a persisted `store.Mutate` operation (not a pure read); it is called once per repair request only.

These hooks attach no `NpcQuote` and no `Commit`, so every repair request is refused (`fee-open` / `commit-open`) and nothing is written. That is intended until blockers B1 and B2 in STATUS.md are settled.

Optional self-test line, wherever the other checks are called (for example next to `OpeningExitChecks`):
```
foreach (var f in E27.RepairMateriaChecks.Run()) Console.WriteLine("E27 repair-materia check FAILED: " + f);
```

## Python: work/original-client-run/bridge_front.py (4 + 1 + 1 lines)

1. Import. Insert after the line `    rwp = None` (the end of the room_warp import block):
```
try:   # E27 wire-repair-materia (OF_REPAIR=1, default off): every use below tests e27rm.on() first
    import e27_repair_materia_front as e27rm
except ImportError:   # pragma: no cover
    e27rm = None
```
2. Client tap, observe only. In `_events_client`, insert before the line `        if self.evflow is None and evf is not None and self.in_world and not self.zoning:`:
```
        if e27rm is not None and e27rm.on(): e27rm.on_client(self, op, p)   # E27 wire-repair-materia: Talk 766 at a repair NPC -> rules (observe only)
```
3. Rules answer. `on_rules` dispatches by `getattr(self, 'r_' + type)`. Insert before the line `    def r_inv_loot(self, m):`:
```
    def r_e27_repair_result(self, m): e27rm is not None and e27rm.on_rules(self, m)   # E27 wire-repair-materia: 835 per repaired slot
```

## Not a hook: needed before repair can do anything (STATUS.md B1)

There is no public `RunService` method that sets `ItemStack.Condition`. Supplying the writer needs a new `RunService` partial inside `store.Mutate`. It would re-read the stacks, check them, call `ChangeGil(-fee)` and set Condition, all in one mutation. The pattern to follow is RunService.Items.cs:169-185 `WearOnDeath`.

That partial goes outside this lane's folders, so it is not in the patch. After it exists, the hook is one more line after the construction line:
```
        if (e27Repair is not null) e27Repair.Commit = c => /* new RunService.RepairSlots(Op("e27-repair"), c) adapter */;
```
