# wire-crafting HOOKS (製作), FINAL 2026-12-12, base HEAD 26eea7f6

Apply `FINAL/wire-crafting.patch` first. It adds 4 new files. Then add the lines below verbatim, by anchor text. Each anchor occurs exactly once in `git show HEAD:<file>` at 26eea7f6 (MEASURED `grep -cF`), and src/ plus bridge_front.py are clean against HEAD. `../harness/apply_hooks.py` inserts exactly these lines into a scratch copy.

Switch: `OF_CRAFT=1` on the host and on the front. Unset = off. It is the same name as the sys-crafting rules pack.
Second front switch: `OF_CRAFT_LOG_LINES=1` (default off) turns on the candidate chat rows.
Leave both unset in work/e14/run-suites.sh.

Changed from the lane's HOOKS.md: P1 is now a guarded import, and P2-P4 test `e27c is not None` first. This follows the bridge_front convention that optional modules may be missing, which is the same fix WAVE4 asked of wire-teleport F1/F3. A1-A4 are unchanged.

## Part A

| # | File | Anchor (existing line) | Where | Line(s) to add |
|---|---|---|---|---|
| A1 | src/Reimagined.OriginalFront/Program.cs | `    private StoreHost? storeHost;` | after | `    private E27.CraftingWireHost? craftHost;   // E27 wire-crafting (E27/CraftingWire.cs), only with OF_CRAFT=1; port unbound = refusals, work/e27/lanes/wire-crafting/HOOKS.md` |
| A2 | src/Reimagined.OriginalFront/Program.cs | `        inventory = new InventoryHost(runs, Op, Say);` | after | `        if (Environment.GetEnvironmentVariable(E27.CraftingWireHost.Switch) == "1") craftHost = new E27.CraftingWireHost(true, null, Op, Say);   // E27 wire-crafting: rules port OPEN (HOOKS.md part B)` |
| A3 | src/Reimagined.OriginalFront/Program.cs | `            case "inv-sync":` | before | `            case "craft-sync" or "craft-op": Emit(craftHost?.Handle(m) ?? E27.CraftingWireHost.Disabled(m)); break;   // E27 wire-crafting` |
| A4 | src/Reimagined.OriginalFront/Program.cs | `        TrialMoveChecks.Run(a, dir, Check);` | after | `        E27.CraftingWireChecks.Run(Check);   // E27 wire-crafting (E27/CraftingWireChecks.cs): stub port, reads no switch` |
| P1 | work/original-client-run/bridge_front.py | `import weather_front as wf` | after | the 4-line block below |
| P2 | work/original-client-run/bridge_front.py | `    def command(self, cmd, why):` | after | `        if e27c is not None and e27c.on_command(self, cmd): return   # E27 wire-crafting TEST AID (craft start <recipe>\|complete\|cancel\|sync; OF_CRAFT=1 only)` |
| P3 | work/original-client-run/bridge_front.py | `    def r_unknown(self, m):` | before | `    def r_craft_result(self, m): return e27c.on_result(self, m) if e27c is not None else self.r_unknown(m)   # E27 wire-crafting (off: r_unknown as before)` |
| P4 | work/original-client-run/bridge_front.py | `    def r_unknown(self, m):` | before (after P3) | `    def r_craft_state(self, m): return e27c.on_state(self, m) if e27c is not None else self.r_unknown(m)     # E27 wire-crafting (off: r_unknown as before)` |

In P2, `\|` is Markdown escaping only. The source line uses a plain `|`.

P1 block (module level):
```
try:   # E27 wire-crafting (work/e27/lanes/wire-crafting/HOOKS.md P1): every hook tests e27c is not None, then e27c.on() = OF_CRAFT=1
    import e27_crafting_flow as e27c
except ImportError:   # pragma: no cover
    e27c = None
```

## Shared anchors with other lanes
wire-gathering hooks the same three Program.cs anchors (`storeHost` after, `case "inv-sync":` before, `TrialMoveChecks.Run` after). Other wire-* lanes may hook them too.

Insert by anchor text, never by applying several diff-form hook patches: those collide on the same context lines. I applied the crafting and gathering hooks together in one scratch tree, and OriginalFront built with 0 errors (see READY.md).

## Behaviour with the switch off
- **Host:** after A3, a `craft-*` message gets a `crafting-disabled` refusal instead of no answer. The front never sends these while off.
- **Front:** P2 returns False. P3 and P4 forward to `r_unknown`, which is the same as before. P1 reads no file at import time.
- **Self-test:** A4 adds 21 checks to `--self-test`.

## Optional
- Rename `e27_crafting_replay.py` to `test_e27_crafting_replay.py` if it should be picked up by the run-suites `test_*.py` glob. Otherwise add it to the suite list explicitly.

## Part B: blocked (unchanged from ../HOOKS.md)
1. Move sys-crafting `CraftingRules.cs` into Runs.
2. Add a RunService partial with `CraftBegin`, an atomic `CraftSettle` (materials out and result in, in one `store.Mutate`) and `CraftCancel`.
3. Persist attempt keys.
4. Load a full Recipe / RecipeLevelTable.
5. Add an `E27/CraftingRunsPort.cs` adapter, then change A2's `null` to `new E27.CraftingRunsPort(runs)`.
