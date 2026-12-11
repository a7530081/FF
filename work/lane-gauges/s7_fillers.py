# Dump each JobHud number-array filler (functions 0xe7e870..0xe80a70 that read JobGaugeManager) -> dumps/fill_<rva>.asm
import sys, os, json; LG=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, LG); from _g import *
R = json.load(open(os.path.join(LG,'mgr_refs.json')))
fills = sorted(int(k,16) for k in R if 0xe7e000 <= int(k,16) < 0xe81000)
fills.append(0xe80c00)  # end sentinel guess
for a, b in zip(fills, fills[1:]):
    end = b
    with open(os.path.join(LG,'dumps',f'fill_{a:x}.asm'),'w') as f:
        f.write(dfunc(a, end-a)+'\n')
print([hex(x) for x in fills[:-1]])
