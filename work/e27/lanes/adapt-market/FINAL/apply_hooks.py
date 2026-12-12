"""adapt-market hooks H1a-H7 of FINAL/HOOKS.md, applied to a TREE ROOT given as argv[1] (a scratch copy, or the integrator's tree).
The hook lines are read verbatim from the fenced blocks of FINAL/HOOKS.md (one block per hook, in order H1a, H1b/H1c, H2, H3, H4, H5, H6, H7).
Each anchor must occur exactly once; the file's own line endings are kept. Written by the E27 FINAL pass; this lane ran it only on scratch copies."""
import re
import sys
from pathlib import Path

root = Path(sys.argv[1])
blocks = re.findall(r'```\n(.*?)\n```', (Path(__file__).parent / 'HOOKS.md').read_text(encoding='utf-8'), re.S)
h1a, h1bc, h2, h3, h4, h5, h6, h7 = blocks[:8]


def sub(rel, anchor, line, before=False):
    p = root / rel
    s = p.read_bytes().decode('utf-8')
    eol = '\r\n' if '\r\n' in s else '\n'
    starts = [m.start() for m in re.finditer(r'(?m)^' + re.escape(anchor), s)]
    assert len(starts) >= 1, (rel, anchor)
    i = starts[0]   # H1b/H1c and H4 name "the first line"; the others are unique (checked by the FINAL pass)
    if before:
        s = s[:i] + line + eol + s[i:]
    else:
        e = s.index('\n', i) + 1
        s = s[:e] + line + eol + s[e:]
    p.write_bytes(s.encode('utf-8'))


sub('src/Reimagined.Runs/State.cs', '    public ClientStoreState? ClientStore { get; set; }', h1a)
sub('src/Reimagined.Runs/Reimagined.Runs.csproj', '    <TreatWarningsAsErrors>true</TreatWarningsAsErrors>', h1bc)
sub('src/Reimagined.OriginalFront/Reimagined.OriginalFront.csproj', '    <TreatWarningsAsErrors>true</TreatWarningsAsErrors>', h1bc)
P = 'src/Reimagined.OriginalFront/Program.cs'
sub(P, '    private StoreHost? storeHost;', h2)
sub(P, '        if (Environment.GetEnvironmentVariable("OF_CLASS_CHANGE") != "0") inventory.ClassChange = ChangeClassByWeapon;   // E21 scope E', h3, before=True)
sub(P, '            case "inv-sync":', h4, before=True)
B = 'work/original-client-run/bridge_front.py'
sub(B, 'try:   # store lane (work/lane-store-impl): 水晶商城', h5, before=True)
sub(B, "                if stf is not None and self._store_on() and text.split()[:1] == ['store']:", h6, before=True)
sub(B, '    def r_store_result(self, m):', h7, before=True)
print('adapt-market hooks H1a-H7 applied under', root)
