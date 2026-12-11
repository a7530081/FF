# automove: reverse call tree (direct calls/jmps + vtable data pointers) up to depth N. usage: calltree.py rva depth
import sys, re, struct
sys.path.insert(0, r'D:\Download\remake\work\original-client-study')
from e2_pe import *
lo, hi = text_range(); t0 = rva2off(lo); seg = data[t0:t0 + TEXT.SizeOfRawData]
# index all rel32 call/jmp once
idx = {}
for m in re.finditer(rb'[\xe8\xe9]', seg):
    o = m.start()
    if o + 5 > len(seg): break
    t = lo + o + 5 + struct.unpack_from('<i', seg, o + 1)[0]
    if lo <= t < hi: idx.setdefault(t, []).append(lo + o)
fs = functions()
starts = {}
def root(a):
    # walk back chained pdata chunks: take the chunk start; if previous chunk ends exactly here, keep going (approximation)
    f = func_of(a)
    return f[0] if f else a
def ptrs(t):
    p = struct.pack('<Q', IB + t)
    return [off2rva(m.start()) for m in re.finditer(re.escape(p), data)]
AC = (0xa73d80, 0xa81200); DB = (0x17c1bfb, 0x17c4f60)
def tag(a):
    if AC[0] <= a < AC[1]: return ' [ActorControl dispatcher 0xa73d80]'
    if DB[0] <= a < DB[1]: return ' [zone packet dispatcher B]'
    return ''
def walk(t, d, seen, ind=''):
    for c in idx.get(t, []):
        r = root(c)
        print(f'{ind}{c:08x} in {r:08x}{tag(c)}')
        if d > 1 and r not in seen:
            seen.add(r); walk(r, d - 1, seen, ind + '  ')
    pp = ptrs(t)
    if pp: print(f'{ind}data ptrs to {t:x}: {[hex(x) for x in pp if x]}')
walk(int(sys.argv[1], 16), int(sys.argv[2]), set())
