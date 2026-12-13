"""Emit test-only hooks for the supplied geometry correction. No change to product code."""
import difflib
import hashlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
SOURCE = ROOT / 'work/e27/lanes/bug-geometry-a2f1/geometry-fast-wallplane.patch'
TARGET = 'tests/Reimagined.Geometry.Checks/Program.cs'
CHANGES = [
    ('var graph = PcbDerivedWalkGraph.Flood(mover, starts, out var startNodes, validateSteps: []);',
     'var graph = FastMode.Flood(mover, starts, out var startNodes, input);'),
    ('var before = Vector3.Dot(feet - centre, nrm) * side; var after = Vector3.Dot(end - centre, nrm) * side;',
     'var (before, after) = WallPlane.Sides(world, feet, end, nrm, side, centre);'),
    ('    Synthetic.Run((ok, name, detail) => { Print(ok, name, detail); if (!ok) bad++; });',
     '    Synthetic.Run((ok, name, detail) => { Print(ok, name, detail); if (!ok) bad++; });\n'
     '    FastModeChecks.Run((ok, name, detail) => { Print(ok, name, detail); if (!ok) bad++; });'),
    ('Synthetic.Run(Check);', 'Synthetic.Run(Check);\nFastModeChecks.Run(Check);'),
]


def main():
    if hashlib.sha256(SOURCE.read_bytes()).hexdigest() != '3060292cce3216c1f45c063d0e263081649ecc56b8b047b931c5aabe805d4106':
        raise ValueError('Unexpected source patch')
    old = (ROOT / TARGET).read_text('utf8')
    if 'FastModeChecks.Run(Check);' in old:
        if not all(repl in old for _, repl in CHANGES):
            raise ValueError('Partial hooks')
        print('Geometry hooks already present')
        return
    new = old
    for key, repl in CHANGES:
        if new.count(key) != 1:
            raise ValueError(key)
        new = new.replace(key, repl)
    diff = difflib.unified_diff(old.splitlines(True), new.splitlines(True), 'a/' + TARGET, 'b/' + TARGET)
    out = HERE / 'hooks.patch'
    body = ''.join('\n' if line == ' \n' else line for line in diff)
    if out.exists() and out.read_text('utf8') != body:
        raise ValueError('Hook patch changed')
    out.write_text(body, encoding='utf8', newline='\n')


if __name__ == '__main__':
    main()
