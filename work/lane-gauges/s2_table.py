# Build the ClassJob -> gauge vtable table from the jump table at 0x8b4ff0 (MEASURED, static).
import sys, os, json; LG0=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, LG0); from _g import *
SW, N = 0x8b4ff0, 0x2a
cases = {}
for k in range(N):
    tgt = u32(SW + 4*k)
    cases[k+1] = tgt
out = {}
for cj, tgt in cases.items():
    vt = None; zero = []
    for i in dis(tgt, 0x80, 20):
        if i.mnemonic == 'lea' and 'rcx' in i.op_str.split(',')[0]:
            vt = rip_target(i)
        if i.mnemonic == 'mov' and i.op_str.startswith('qword ptr [rbx + 0x') and i.op_str.endswith('rbp'):
            zero.append(int(i.op_str.split('+ ')[1].split(']')[0], 16))
        if i.mnemonic == 'jmp':
            if int(i.op_str,16)-IB == 0x8b4fae: zero.append(0x10)
            break
    if tgt == 0x8b4fbc: vt = None
    out[cj] = dict(case=hex(tgt), vtable=hex(vt) if vt else None, zeroed=[hex(z) for z in sorted(zero)],
                   gauge_size=hex(max(zero)+8-8) if zero else None)
    if vt:
        out[cj]['vf'] = [hex(u64(vt+8*j)-IB) for j in range(14)]
json.dump(out, open(os.path.join(LG0, 'gauge_table.json'), 'w'), indent=1)
for cj, d in out.items(): print(cj, d['vtable'], d['zeroed'], (d.get('vf') or [])[:4], (d.get('vf') or [])[9:10])
