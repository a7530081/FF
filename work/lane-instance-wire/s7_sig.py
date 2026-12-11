# ClientStructs signature scan (REF signatures; the hit RVA in this TC build is MEASURED-STATIC).
import sys, os, re; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _w import *
from _lf import _seg
SIGS = {
 'ContentDirector.ProcessCommonDirectorUpdate': '48 89 6C 24 ?? 48 89 74 24 ?? 57 48 83 EC ?? 81 C2 ?? ?? ?? ?? 41 8B E9',
 'ContentDirector.ApplyMapEffect': '48 89 5C 24 ?? 48 89 6C 24 ?? 48 89 74 24 ?? 57 48 83 EC ?? 8B FA 41 0F B7 E8',
}
extra = sys.argv[1:]
for k in range(0, len(extra), 2):
    SIGS[extra[k]] = extra[k+1]
lo, seg = _seg()
for name, sig in SIGS.items():
    pat = b''.join(b'.' if t == '??' else re.escape(bytes([int(t, 16)])) for t in sig.split())
    hits = [lo + m.start() for m in re.finditer(pat, seg, re.S)]
    print(name, [hex(h) for h in hits[:6]], len(hits))
