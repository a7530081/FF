# Client resource checks by Action cost type: switch in 0x89ba60 (byte Action+0x2b, table 0x89d188, 0x6a cases) and the
# analogous one in 0x89d640. For every case that touches JobGaugeManager: ClassJob compares, gauge offsets, immediates,
# trait/status/action-unlock queries. -> costtypes.json, dumps/cost_<fn>.asm
import sys, os, json, re; LG=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, LG); from _g import *
def table(fn, n=0x200):
    for i in dis(fn, 0x400):
        pass
def find_switch(fn, length):
    ins = dis(fn, length); res = []
    for k, i in enumerate(ins):
        if i.mnemonic == 'mov' and re.search(r'\[r\w+ \+ rax\*4 \+ (0x[0-9a-f]+)\]', i.op_str):
            tb = int(re.search(r'\+ (0x[0-9a-f]+)\]', i.op_str).group(1),16)
            # find preceding 'cmp eax, N' and the byte read
            n = None; src = None; dec = 0
            for j in range(k-1, max(0,k-12), -1):
                o = ins[j]
                if o.mnemonic == 'cmp' and n is None: n = int(o.op_str.split(', ')[1],0)
                if o.mnemonic in ('dec',) : dec = 1
                if o.mnemonic == 'add' and 'eax, -' in o.op_str: dec = -int(o.op_str.split('-')[1],0)
                if o.mnemonic == 'movzx' and src is None: src = o.op_str
            res.append((i.address-IB, tb, n, dec, src))
    return res
out = {}
for fn, ln in ((0x89ba60, 0x89d188-0x89ba60), (0x89d640, 0x1c00)):
    sws = find_switch(fn, ln)
    print(hex(fn), [(hex(a), hex(t), n, d, s) for a, t, n, d, s in sws])
    out[hex(fn)] = [dict(at=hex(a), table=hex(t), n=n, bias=d, src=s) for a,t,n,d,s in sws]
json.dump(out, open(os.path.join(LG,'cost_switches.json'),'w'), indent=1)
