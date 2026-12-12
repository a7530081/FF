"""Scratch-only: inserts the HOOKS.md part A lines into a COPY of the tree (argv[1] = tree root) to prove they compile and dispatch.
Never run on the main tree. Each hook = (file, anchor that must occur exactly once, 'after' | 'before', lines). Lines are exactly HOOKS.md A1-A4, P1-P4.
2026-12-12 FINAL: P1 is a guarded import (bridge_front keeps running without optional modules); P2-P4 test `e27c is not None` first."""
import sys

HOOKS = [
    ('src/Reimagined.OriginalFront/Program.cs', '    private StoreHost? storeHost;', 'after',
     ['    private E27.CraftingWireHost? craftHost;   // E27 wire-crafting (E27/CraftingWire.cs), only with OF_CRAFT=1; port unbound = refusals, work/e27/lanes/wire-crafting/HOOKS.md']),
    ('src/Reimagined.OriginalFront/Program.cs', '        inventory = new InventoryHost(runs, Op, Say);', 'after',
     ['        if (Environment.GetEnvironmentVariable(E27.CraftingWireHost.Switch) == "1") craftHost = new E27.CraftingWireHost(true, null, Op, Say);   // E27 wire-crafting: rules port OPEN (HOOKS.md part B)']),
    ('src/Reimagined.OriginalFront/Program.cs', '            case "inv-sync":', 'before',
     ['            case "craft-sync" or "craft-op": Emit(craftHost?.Handle(m) ?? E27.CraftingWireHost.Disabled(m)); break;   // E27 wire-crafting']),
    ('src/Reimagined.OriginalFront/Program.cs', '        TrialMoveChecks.Run(a, dir, Check);', 'after',
     ['        E27.CraftingWireChecks.Run(Check);   // E27 wire-crafting (E27/CraftingWireChecks.cs): stub port, reads no switch']),
    ('work/original-client-run/bridge_front.py', 'import weather_front as wf', 'after',
     ['try:   # E27 wire-crafting (work/e27/lanes/wire-crafting/HOOKS.md P1): every hook tests e27c is not None, then e27c.on() = OF_CRAFT=1',
      '    import e27_crafting_flow as e27c',
      'except ImportError:   # pragma: no cover',
      '    e27c = None']),
    ('work/original-client-run/bridge_front.py', '    def command(self, cmd, why):', 'after',
     ['        if e27c is not None and e27c.on_command(self, cmd): return   # E27 wire-crafting TEST AID (craft start <recipe>|complete|cancel|sync; OF_CRAFT=1 only)']),
    ('work/original-client-run/bridge_front.py', '    def r_unknown(self, m):', 'before',
     ['    def r_craft_result(self, m): return e27c.on_result(self, m) if e27c is not None else self.r_unknown(m)   # E27 wire-crafting (off: r_unknown as before)']),
    ('work/original-client-run/bridge_front.py', '    def r_unknown(self, m):', 'before',
     ['    def r_craft_state(self, m): return e27c.on_state(self, m) if e27c is not None else self.r_unknown(m)     # E27 wire-crafting (off: r_unknown as before)']),
]


def main(root):
    import os
    for rel, anchor, where, lines in HOOKS:
        p = os.path.join(root, rel)
        with open(p, encoding='utf-8', newline='') as f:
            text = f.read()
        nl = '\r\n' if '\r\n' in text else '\n'
        n = text.count(anchor)
        if n != 1:
            raise SystemExit('anchor count %d in %s: %r' % (n, rel, anchor))
        i = text.index(anchor)
        if where == 'after':
            j = text.index(nl, i + len(anchor)) + len(nl)
        else:
            j = text.rfind(nl, 0, i) + len(nl)
        text = text[:j] + nl.join(lines) + nl + text[j:]
        with open(p, 'w', encoding='utf-8', newline='') as f:
            f.write(text)
        print('hooked', rel, where, anchor.strip()[:50])


if __name__ == '__main__':
    main(sys.argv[1])
