# Per cost-type case of the client resource checks (primary 0x89ba60 switch on Action.PrimaryCostType byte +0x2b,
# secondary 0x89d640 switch on Action.SecondaryCostType byte +0x2c): gauge reads. -> costcases.json, dumps/costcase_*.asm
import sys, os, json, re; LG=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, LG); from _g import *
SW = [('primary', 0x89ba60, 0x89d188, 106, 1), ('secondary', 0x89d640, 0x89f2dc, 153, 0)]
out = {}
for kind, fn, tb, n, bias in SW:
    tg = [u32(tb + 4*k) for k in range(n)]
    starts = sorted(set(tg))
    fend = func_of(fn)[1] if func_of(fn) else fn + 0x2000
    f = open(os.path.join(LG,'dumps',f'costcase_{kind}.asm'),'w')
    res = {}
    for k, t in enumerate(tg):
        ct = k + bias
        nxt = [s for s in starts if s > t]; end = min(nxt[0] if nxt else t+0x200, t+0x300)
        ins = dis(t, end - t)
        txt = [dline(i) for i in ins]
        greg = set(); info = dict(classjobs=[], gauge_reads=[], imms=[], traits=[], calls=[])
        last_edx = None
        for i, s in zip(ins, txt):
            rt = rip_target(i)
            if rt == 0x290de00 and i.mnemonic == 'mov': greg.add(i.op_str.split(',')[0])
            if rt == 0x290de58 and i.mnemonic == 'cmp': info['classjobs'].append(int(i.op_str.split(', ')[1],0))
            m = re.search(r'(byte|word|dword) ptr \[(\w+) \+ (0x[0-9a-f]+|\d+)\]', i.op_str)
            if m and m.group(2) in greg: info['gauge_reads'].append(f'{m.group(1)}+{int(m.group(3),0):#x}: {i.mnemonic} {i.op_str}')
            if i.mnemonic == 'mov' and i.op_str.startswith('edx, 0x'): last_edx = int(i.op_str.split(', ')[1],16)
            if i.mnemonic == 'call' and i.op_str.startswith('0x'):
                c = int(i.op_str,16)-IB
                if c == 0x9e61d0: info['traits'].append(last_edx)
                info['calls'].append(f'{c:x}' + (f'(edx={last_edx})' if last_edx is not None else ''))
                last_edx = None
        if greg or info['classjobs']:
            res[ct] = dict(case=hex(t), **info)
            f.write(f';; ---- {kind} costtype {ct} case {t:x}\n' + '\n'.join(txt) + '\n')
    out[kind] = res
    print(kind, sorted(res))
json.dump(out, open(os.path.join(LG,'costcases.json'),'w'), indent=1)
