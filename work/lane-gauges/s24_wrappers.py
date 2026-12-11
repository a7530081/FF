# JobGaugeManager thin wrappers (mgr->CurrentGauge->vf[n]) in 0x8b4900..0x8b4bd0 and their direct callers. -> wrappers.json
import sys, os, json, re; LG=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, LG); from _g import *
from _lf import callers_many
ws = {}
a = 0x8b4900
for i in dis(0x8b4900, 0x2d0):
    if i.mnemonic in ('jmp', 'call') and 'qword ptr [rax' in i.op_str:
        m = re.search(r'\[rax(?: \+ (0x[0-9a-f]+|\d+))?\]', i.op_str); off = int(m.group(1),0) if m.group(1) else 0
        f = func_of(i.address-IB); ws[f[0] if f else i.address-IB] = off // 8
cs = callers_many(list(ws))
out = {hex(k): dict(vf=v, callers=[(hex(s), hex(func_of(s)[0]) if func_of(s) else None) for s, _ in cs[k]]) for k, v in ws.items()}
json.dump(out, open(os.path.join(LG,'wrappers.json'),'w'), indent=1)
for k, v in out.items(): print(k, 'vf', v['vf'], len(v['callers']), v['callers'][:8])
