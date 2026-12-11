# Dump vf[1] (create copy), vf[2] (tick), vf[3] (update copy) of every unique gauge vtable -> dumps/vf_<cj>.asm
import sys, os, json; LG=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, LG); from _g import *
T = json.load(open(os.path.join(LG,'gauge_table.json')))
os.makedirs(os.path.join(LG,'dumps'), exist_ok=True)
seen = set()
for cj, d in T.items():
    if not d['vtable'] or d['vtable'] in seen: continue
    seen.add(d['vtable'])
    with open(os.path.join(LG,'dumps',f'vf_{int(cj):02d}.asm'),'w') as f:
        for j in range(14):
            r = int(d['vf'][j],16)
            f.write(f';; ---- cj {cj} vtable {d["vtable"]} vf[{j}] {r:x}\n')
            f.write(dfn(r, 0x1200) + '\n')
print(sorted(seen))
