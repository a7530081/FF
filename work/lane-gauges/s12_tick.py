# vf[2] per gauge (per-frame tick): which u16 fields the client counts down itself. -> ticks.json + dumps/ticks.asm
import sys, os, json, re; LG=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, LG); from _g import *
T = json.load(open(os.path.join(LG,'gauge_table.json')))
res, seen = {}, set(); f = open(os.path.join(LG,'dumps','ticks.asm'),'w')
def body(a, n=0x300):
    out=[]
    for i in dis(a, n):
        if i.mnemonic == 'int3' and out and out[-1].mnemonic in ('ret','jmp'): break
        out.append(i)
    return out
for cj, d in T.items():
    if not d['vtable'] or d['vtable'] in seen: continue
    seen.add(d['vtable']); a = int(d['vf'][2],16); ins = body(a)
    f.write(f';; ---- cj {cj} vf[2] {a:x}\n' + '\n'.join(dline(i) for i in ins) + '\n')
    writes = sorted(set(re.search(r'\[r\w+ \+ (0x[0-9a-f]+|\d+)\]', i.op_str).group(1) for i in ins
                        if i.mnemonic in ('mov','sub','add','and','or','inc','dec') and re.match(r'(byte|word|dword) ptr \[r\w+ \+ ', i.op_str)))
    calls = [dline(i).split('; call ')[-1] if 'call 0x' in dline(i) else i.op_str for i in ins if i.mnemonic == 'call']
    res[cj] = dict(vf2=hex(a), n=len(ins), writes=[hex(int(w,0)) for w in writes], calls=calls)
    print(cj, res[cj])
json.dump(res, open(os.path.join(LG,'ticks.json'),'w'), indent=1)
