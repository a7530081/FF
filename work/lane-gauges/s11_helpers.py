# Summarise every gauge helper called by the JobHud fillers: trait ids queried (0x9e61d0), gauge fields read, Status ids
# (calls with edx imm), constants, sheet lookups. -> helpers.json and dumps/helpers.asm
import sys, os, json, re; LG=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, LG); from _g import *
F = json.load(open(os.path.join(LG,'fillers.json')))
hs = set()
for v in F.values():
    for w in v['writes']:
        for m in re.finditer(r'fn_([0-9a-f]+)', w['value']): hs.add(int(m.group(1),16))
    hs.update(int(x,16) for x in v['gauge_helpers'])
def body(a):
    out=[]; 
    for i in dis(a, 0x400):
        if i.mnemonic == 'int3' and out and out[-1].mnemonic in ('ret','jmp','int3'): break
        out.append(i)
    return out
KNOWN = {0x9e61d0: 'trait', 0x9e6310: 'status', 0x9e6360: 'action', 0x861320: 'hasStatus'}
res = {}; f = open(os.path.join(LG,'dumps','helpers.asm'),'w')
for a in sorted(hs):
    ins = body(a); f.write(f';; ---- helper {a:x}\n' + '\n'.join(dline(i) for i in ins) + '\n')
    traits, fields, consts, calls, imm_edx = [], set(), set(), [], None
    for k, i in enumerate(ins):
        ops = i.op_str
        if i.mnemonic == 'mov' and ops.startswith('edx, 0x'): imm_edx = int(ops.split(', ')[1],16)
        if i.mnemonic == 'mov' and re.match(r'ecx, (0x[0-9a-f]+|\d+)$', ops): imm_edx_c = int(ops.split(', ')[1],0)
        m = re.search(r'(byte|word|dword) ptr \[rcx \+ (0x[0-9a-f]+)\]', ops)
        if m: fields.add(f'{m.group(1)}+{m.group(2)}')
        if i.mnemonic == 'mov' and re.match(r'(eax|al), (0x[0-9a-f]+|\d+)$', ops): consts.add(int(ops.split(', ')[1],0))
        if i.mnemonic == 'lea' and re.match(r'eax, \[r?bx \+ (0x[0-9a-f]+|\d+)\]', ops): consts.add('rbx+'+ops.split('+ ')[1][:-1])
        if i.mnemonic in ('call', 'jmp') and ops.startswith('0x') and (i.mnemonic == 'call' or int(ops,16)-IB in KNOWN):
            t = int(ops,16)-IB
            if t == 0x9e61d0: traits.append(imm_edx)
            elif t in KNOWN: calls.append(f'{KNOWN[t]}({imm_edx})')
            else: calls.append(hex(t) + (f'(edx={imm_edx:#x})' if imm_edx is not None else ''))
            imm_edx = None
    res[hex(a)] = dict(traits=traits, gauge_fields=sorted(fields), consts=sorted(map(str,consts)), calls=calls, n=len(ins))
    print(hex(a), res[hex(a)])
json.dump(res, open(os.path.join(LG,'helpers.json'),'w'), indent=1)
