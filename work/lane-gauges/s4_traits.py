# vf[9] of every gauge: id arrays registered with PlayerState: 0x9e5b00 traits (map +0x8b0, query 0x9e61d0), 0x9e5d60 statuses
# (map +0x890, query 0x9e6310), 0x9e5fd0 actions (map +0x8a0, query 0x9e6360). Branch (IsPvP 0x9c7580) is not separated.
import sys, os, json, re; LG=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, LG); from _g import *
T = json.load(open(os.path.join(LG,'gauge_table.json')))
def mem_off(s):
    m = re.search(r'\[rsp \+ (0x[0-9a-f]+|\d+)\]', s); return int(m.group(1),0) if m else (0 if '[rsp]' in s else None)
def track(fn):
    stack, xmm, regs, res = {}, {}, {}, []
    f = func_of(fn); n = (f[1]-f[0]) if f else 0x400
    for i in dis(fn, n):
        ops = i.op_str
        if i.mnemonic in ('movdqa','movdqu','movups','movaps') :
            d, s = [x.strip() for x in ops.split(',',1)]
            if d.startswith('xmm') and 'rip' in s:
                xmm[d] = rd(rip_target(i), 16)
            elif s.startswith('xmm') and mem_off(d) is not None and s in xmm:
                o = mem_off(d)
                for k in range(4): stack[o+4*k] = struct.unpack_from('<I', xmm[s], 4*k)[0]
        elif i.mnemonic == 'mov':
            d, s = [x.strip() for x in ops.split(',',1)]
            if d.startswith('dword ptr [rsp') and s.startswith('0x') or (d.startswith('dword ptr [rsp') and s.isdigit()):
                stack[mem_off(d)] = int(s,0)
            elif d.startswith('qword ptr [rsp') and s.startswith('0x'):
                v = int(s,0); o = mem_off(d); stack[o] = v & 0xffffffff; stack[o+4] = v >> 32
            elif d in ('r8d','r8') and (s.startswith('0x') or s.isdigit()):
                regs['r8'] = int(s,0)
        elif i.mnemonic == 'lea' and ops.startswith('rdx, [rsp'):
            regs['rdx'] = mem_off(ops)
        elif i.mnemonic == 'call' and ops.startswith('0x'):
            t = int(ops,16)-IB
            if t in (0x9e5b00, 0x9e5d60, 0x9e5fd0) and 'rdx' in regs and 'r8' in regs:
                res.append(({0x9e5b00: 'traits', 0x9e5d60: 'statuses', 0x9e5fd0: 'actions'}[t], [stack.get(regs['rdx']+4*k) for k in range(regs['r8'])]))
        if i.mnemonic == 'int3': break
    return res
out = {}
seen = {}
for cj, d in T.items():
    if not d['vtable']: continue
    r = int(d['vf'][9],16)
    out[cj] = dict(vf9=hex(r), lists=track(r))
    print(cj, hex(r), out[cj]['lists'])
json.dump(out, open(os.path.join(LG,'gauge_traits.json'),'w'), indent=1)
