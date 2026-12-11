# Flow-following (BFS over jumps, both branches, max 220 instructions, never through another case start) version of the
# cost-type case analysis for the wave-1/2 jobs' cost types. -> costflow.json, dumps/costflow.asm
import sys, os, json, re; LG=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, LG); from _g import *
SW = {'primary': (0x89ba60, 0x89d188, 106, 1, 0x89d188), 'secondary': (0x89d640, 0x89f2dc, 153, 0, 0x89f2dc)}
WANT = {'primary': [22, 23, 41, 56, 57, 98], 'secondary': [11, 48, 49, 59, 63]}
out = {}; f = open(os.path.join(LG,'dumps','costflow.asm'),'w')
for kind, (fn, tb, n, bias, fend) in SW.items():
    tg = [u32(tb + 4*k) for k in range(n)]; starts = set(tg)
    for ct in WANT[kind]:
        st = tg[ct - bias]; seen, q, ins_all = set(), [st], []
        while q and len(ins_all) < 220:
            a = q.pop(0)
            if a in seen or not (fn <= a < fend): continue
            if a != st and a in starts: continue
            seen.add(a)
            for i in dis(a, 0x200):
                ins_all.append(i)
                if i.mnemonic.startswith('j'):
                    if i.op_str.startswith('0x'):
                        q.append(int(i.op_str,16)-IB)
                    if i.mnemonic == 'jmp': break
                    q.append(i.address-IB+i.size); break
                if i.mnemonic == 'ret': break
        ins_all.sort(key=lambda i: i.address)
        greg = set(); reads = []; cjs = []; imms = []; calls = []
        for i in ins_all:
            rt = rip_target(i)
            if rt == 0x290de00 and i.mnemonic == 'mov': greg.add(i.op_str.split(',')[0])
            if rt == 0x290de58: cjs.append(f'{i.mnemonic} {i.op_str.split(",")[-1].strip()}')
            m = re.search(r'(byte|word|dword) ptr \[(\w+) \+ (0x[0-9a-f]+|\d+)\]', i.op_str)
            if m and m.group(2) in greg: reads.append(f'{i.address-IB:x}: {i.mnemonic} {i.op_str}')
            if i.mnemonic == 'call' and i.op_str.startswith('0x'): calls.append(hex(int(i.op_str,16)-IB))
        out[f'{kind}:{ct}'] = dict(case=hex(st), n=len(ins_all), classjob_cmp=cjs, gauge_reads=reads, calls=sorted(set(calls)))
        f.write(f';; ---- {kind} costtype {ct} case {st:x} (flow-followed)\n' + '\n'.join(dline(i) for i in ins_all) + '\n')
        print(kind, ct, out[f'{kind}:{ct}'])
json.dump(out, open(os.path.join(LG,'costflow.json'),'w'), indent=1)
