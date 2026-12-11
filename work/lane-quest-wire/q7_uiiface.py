# Lua bindings that forward to the object at EventFramework(0x295b1a0)+0x1e8 (via getter b60ef0) -> vtable byte offset.
# Then locate the .rdata vtable(s) of that object: vtable starts (previous qword not code) whose entries at all those
# offsets are code. Report NpcTrade (0x2d0) / CancelNpcTrade (0x2c8) and others' implementations. MEASURED-STATIC.
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _q import *
rows = json.load(open(os.path.join(OUT, 'q3_luabind.json')))
fwd = {}
for r in rows:
    if not r['fn']: continue
    a = int(r['fn'], 16)
    ins = dis(a, 0x40)
    seen_get = seen_1e8 = False
    for i in ins:
        if i.mnemonic == 'call' and i.op_str.startswith('0x') and int(i.op_str, 16) - IB == 0xb60ef0: seen_get = True
        if seen_get and '+ 0x1e8]' in i.op_str: seen_1e8 = True
        m = re.match(r'qword ptr \[r\w+ \+ (0x[0-9a-f]+)\]', i.op_str)
        if seen_1e8 and i.mnemonic in ('jmp', 'call') and m:
            fwd[r['name']] = int(m.group(1), 16); break
        if i.mnemonic == 'ret': break
lo, hi = text_range()
def code(v): return lo <= v - IB < hi
rdata = [s for s in pe.sections if s.Name.startswith(b'.rdata')][0]
base = rdata.VirtualAddress; raw = data[rdata.PointerToRawData: rdata.PointerToRawData + rdata.SizeOfRawData]
offs = sorted(set(fwd.values())); mx = max(offs)
cands = []
for k in range(8, len(raw) - mx - 8, 8):
    if code(struct.unpack_from('<Q', raw, k - 8)[0]): continue
    if not code(struct.unpack_from('<Q', raw, k)[0]): continue
    if all(code(struct.unpack_from('<Q', raw, k + o)[0]) for o in offs):
        # all entries in between must be code too (one contiguous vtable)
        if all(code(struct.unpack_from('<Q', raw, k + o)[0]) for o in range(0, mx + 8, 8)):
            cands.append(base + k)
out = [f'{len(fwd)} bindings forward to [EF+0x1e8]; offsets {len(offs)}, max {mx:#x}']
for n, o in sorted(fwd.items(), key=lambda x: x[1]): out.append(f'  {o:#05x} {n}')
out.append('candidate vtables: ' + ' '.join(f'{c:x}' for c in cands))
for c in cands:
    out.append(f'vtable {c:x}: NpcTrade[0x2d0]={struct.unpack("<Q", rd(c+0x2d0, 8))[0]-IB:x} CancelNpcTrade[0x2c8]={struct.unpack("<Q", rd(c+0x2c8, 8))[0]-IB:x}')
json.dump({'forwarders': fwd, 'vtables': [f'{c:x}' for c in cands]}, open(os.path.join(OUT, 'q7_uiiface.json'), 'w'), indent=0)
save('q7_uiiface.txt', '\n'.join(out) + '\n'); print('\n'.join(out[-6:])); print(len(cands))
