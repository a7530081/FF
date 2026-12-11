# jin.py <lo> <hi>: find branches (jcc rel32/rel8, jmp, call) from outside [lo,hi) into it, by linear disassembly of the surrounding +-0x3000 area and whole-.text rel32 scan.
import sys, struct
from d import *
lo, hi = int(sys.argv[1],16), int(sys.argv[2],16)
tlo, thi = text_range(); o0 = rva2off(tlo); blob = data[o0:o0+(thi-tlo)]
hits = set()
# rel32: E8, E9, 0F 8x
for i in range(len(blob)-6):
    b = blob[i]
    if b in (0xe8, 0xe9):
        t = tlo + i + 5 + struct.unpack_from('<i', blob, i+1)[0]
        if lo <= t < hi and not (lo <= tlo+i < hi): hits.add((tlo+i, 'e8' if b==0xe8 else 'e9', t))
    elif b == 0x0f and 0x80 <= blob[i+1] <= 0x8f:
        t = tlo + i + 6 + struct.unpack_from('<i', blob, i+2)[0]
        if lo <= t < hi and not (lo <= tlo+i < hi): hits.add((tlo+i, 'jcc32', t))
for r, k, t in sorted(hits):
    f = func_of(r); ins = dis(r, 8, 1)
    print('%08x %-5s -> %08x  func %s  [%s %s]' % (r, k, t, tuple(hex(x) for x in (f or ())), ins[0].mnemonic if ins else '?', ins[0].op_str if ins else ''))
# rel8 from neighbours
for f in functions():
    if f[1] > lo-0x200 and f[0] < hi+0x200:
        for i in dis(f[0], f[1]-f[0]):
            if i.mnemonic.startswith('j') and i.op_str.startswith('0x'):
                t = int(i.op_str,16)-IB
                if lo <= t < hi and not (lo <= i.address-IB < hi): print('%08x near %s -> %08x' % (i.address-IB, i.mnemonic, t))
