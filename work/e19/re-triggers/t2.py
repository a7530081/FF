import sys, os, re, struct
sys.path.insert(0, r'D:\Download\remake\work\lane-flight')
from _lf import *; import _lf; _seg=_lf._seg
lo, seg = _seg()
# inlined senders of client opcode 0x77 (ClientTrigger): mov dword ptr [rsp+disp8], 0x77
hits = [m.start() for m in re.finditer(rb'\xc7\x44\x24.\x77\x00\x00\x00', seg, re.S)]
hits += [m.start() for m in re.finditer(rb'\xc7\x84\x24....\x77\x00\x00\x00', seg, re.S)]
for h in hits:
    r = lo + h; f = func_of(r)
    print('%x fn=%x' % (r, f[0] if f else 0))
print('--- non-immediate ed60 callers context')
for site in [0x5ed46d,0x863226,0x863360,0x87116e,0x8711d7,0x87150b,0x8a99e6,0x8e36eb,0x9c70b7,0x9c71a1,0x9ddae4,0xa3331f,0xa335be,0xa4db78,0xa4dfa8,0xa4e297,0xa4ecc1,0xa4ed22,0xa55394,0x162772d,0x1628a33,0x1993d4d,0x19a16ba,0x5f0dd2,0x5f4e90]:
    print('== %x' % site)
    for st in range(site-0x40, site-0x10):
        ins = dis(st, site-st+5)
        if ins and ins[-1].address - IB == site:
            for i in ins[-9:]: print('   ', dline(i))
            break
