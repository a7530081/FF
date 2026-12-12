"""Scratch-only: insert the HOOKS.md lines into a COPY of the tree. Args: <tree root>. Fails on a missing or duplicate anchor."""
import sys
from pathlib import Path

HOOKS = [  # (file, anchor substring, 'after'|'before', line)
    ('src/Reimagined.OriginalFront/Program.cs', 'private StoreHost? storeHost;', 'after',
     '    private E27.ChocoboCompanion? e27Chocobo;   // E27 c5-sys-chocobo-companion (OF_E27_CHOCOBO_COMPANION=1 only), work/e27/lanes/c5-sys-chocobo-companion/HOOKS.md'),
    ('src/Reimagined.OriginalFront/Program.cs', 'if (Environment.GetEnvironmentVariable("OF_CLASS_CHANGE") != "0") inventory.ClassChange = ChangeClassByWeapon;', 'after',
     '        e27Chocobo = E27.ChocoboCompanion.Attach(project, Console.WriteLine);   // E27 chocobo companion: null unless OF_E27_CHOCOBO_COMPANION=1'),
    ('src/Reimagined.OriginalFront/Program.cs', 'if (storeHost?.ItemUse(m) is { } storeUse)', 'before',
     '                if (e27Chocobo?.ItemUse(m, () => { try { return runs.GetQuestSnapshot(Op("e27-chocobo-unlock")).Completed; } catch (RuleException) { return System.Array.Empty<int>(); } }, InDuty, wantAllies, Now()) is { } e27Bird) { Emit(e27Bird); break; }   // E27 chocobo companion (summon item only; always a refusal while the spawn is OPEN; snapshot failure = not unlocked)'),
]
root = Path(sys.argv[1])
for rel, anchor, where, line in HOOKS:
    p = root / rel
    lines = p.read_text('utf-8').split('\n')
    hits = [i for i, l in enumerate(lines) if anchor in l]
    if len(hits) != 1:
        sys.exit('anchor %r in %s: %d hits' % (anchor, rel, len(hits)))
    lines.insert(hits[0] + (1 if where == 'after' else 0), line)
    p.write_text('\n'.join(lines), 'utf-8')
    print('hooked', rel, where, anchor[:50])
