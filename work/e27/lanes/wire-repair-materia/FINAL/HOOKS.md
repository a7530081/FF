# wire-repair-materia FINAL hooks (integrator)

Generated from the table in `apply_final_hooks.py` (the same table that was applied to a scratch copy of HEAD and built/tested; see READY.md).
Apply `wire-repair-materia-FINAL.patch` first (new files only). Anchor on the quoted text: each occurs exactly once in HEAD (checked by the script, which asserts it).
Automatic form, on a COPY or at integration time: `python apply_final_hooks.py <tree-root> wire-repair-materia`.

1. `src/Reimagined.OriginalFront/Program.cs`: Insert AFTER the line containing

```
    private InventoryHost? inventory;
```

the line(s):

```
    private E27.RepairMateriaHost? e27Repair;   // E27 wire-repair-materia (OF_REPAIR=1, default off): work/e27/lanes/wire-repair-materia/FINAL/HOOKS.md
```

2. `src/Reimagined.OriginalFront/Program.cs`: Insert AFTER the line containing

```
        inventory = new InventoryHost(runs, Op, Say);
```

the line(s):

```
        if (E27.RepairMateriaHost.SwitchOn) e27Repair = new E27.RepairMateriaHost(() => E27.RepairMateriaRunsAdapter.View(runs.GetInventorySnapshot(Op("e27-repair-view"))), Say);
```

3. `src/Reimagined.OriginalFront/Program.cs`: Insert BEFORE the line containing

```
            case "inv-sync":
```

the line(s):

```
            case E27.RepairMateriaHost.NpcMessage or E27.RepairMateriaHost.RepairMessage or E27.RepairMateriaHost.MeldMessage when e27Repair is not null: if (e27Repair.Handle(m) is { } e27Answer) Emit(e27Answer); break;
```

4. `src/Reimagined.OriginalFront/Program.cs`: Insert AFTER the line containing

```
        TrialMoveChecks.Run(a, dir, Check);
```

the line(s):

```
        { var e27rf = E27.RepairMateriaChecks.Run(); Check(e27rf.Count == 0, "E27 repair-materia checks " + (e27rf.Count == 0 ? "OK" : string.Join("; ", e27rf))); }   // E27 wire-repair-materia (E27/RepairMateriaChecks.cs, in-memory writer only)
```

5. `work/original-client-run/bridge_front.py`: Insert AFTER the line containing

```
    rwp = None
```

the line(s):

```
try:   # E27 wire-repair-materia (OF_REPAIR=1, default off): every use below tests e27rm.on() first
    import e27_repair_materia_front as e27rm
except ImportError:   # pragma: no cover
    e27rm = None
```

6. `work/original-client-run/bridge_front.py`: Insert BEFORE the line containing

```
        if self.evflow is None and evf is not None and self.in_world and not self.zoning:
```

the line(s):

```
        if e27rm is not None and e27rm.on(): e27rm.on_client(self, op, p)   # E27 wire-repair-materia: Talk 766 at a repair NPC -> rules (observe only)
```

7. `work/original-client-run/bridge_front.py`: Insert BEFORE the line containing

```
    def r_inv_loot(self, m):
```

the line(s):

```
    def r_e27_repair_result(self, m): e27rm is not None and e27rm.on_rules(self, m)   # E27 wire-repair-materia: 835 per repaired slot
```

8. `work/e14/run-suites.sh`: add `OF_REPAIR` to an `unset OF_...` line (none of the four E27 wire switches is unset there today), so a suite never inherits it from the shell.

Change from the lane HOOKS.md: the optional self-test line is replaced by hook 4, which calls `Check` (so a failure counts in `SELFTEST n/m`) instead of only printing.
Still NOT a hook (outside the lane): blocker B1, a RunService partial that writes Condition + gil in one `store.Mutate`; until it exists every repair is refused (`fee-open` / `commit-open`).
