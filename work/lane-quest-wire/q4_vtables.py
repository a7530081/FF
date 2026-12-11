# Event-handler vtables: find .rdata qword arrays containing the scene-return function 0xb3f100 (or its thunks), then
# report each vtable's start (walk back while entries point into .text) and the entries at given byte offsets.
# MEASURED-STATIC. Usage: q4_vtables.py [hexoff ...]  default offsets 0x2c8 0x2d0 (CancelNpcTrade / NpcTrade).
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _q import *
OFFS = [int(x, 16) for x in sys.argv[1:]] or [0x2c8, 0x2d0]
lo, hi = text_range()
TARGETS = {0xb3f100, 0xc7f8d0, 0xb59b57, 0xccced7}
rdata = [s for s in pe.sections if s.Name.startswith(b'.rdata')][0]
base = rdata.VirtualAddress; raw = data[rdata.PointerToRawData: rdata.PointerToRawData + rdata.SizeOfRawData]
def is_code(v): return lo <= v - IB < hi
hits = []
for k in range(0, len(raw) - 8, 8):
    v = struct.unpack_from('<Q', raw, k)[0]
    if v - IB in TARGETS:
        hits.append(base + k)
out = []
seen = set()
for h in hits:
    st = h
    while is_code(struct.unpack('<Q', rd(st - 8, 8))[0]): st -= 8
    if st in seen: continue
    seen.add(st)
    n = 0
    while is_code(struct.unpack('<Q', rd(st + 8 * n, 8))[0]): n += 1
    ent = {o: (struct.unpack('<Q', rd(st + o, 8))[0] - IB) if o < 8 * n else None for o in OFFS}
    out.append(f'vtable {st:x} entries={n} hit_at=+{h-st:#x} ' + ' '.join(f'[{o:#x}]={ent[o]:x}' if ent[o] is not None else f'[{o:#x}]=-' for o in OFFS))
save('q4_vtables.txt', '\n'.join(out) + '\n'); print('\n'.join(out))
