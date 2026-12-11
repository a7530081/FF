# Map the HUD addon ids opened by 0xef9bf0 (GLA 0x22a .. PCT 0x23f) to names: find "JobHud*" strings in the exe and
# the code that registers them (lea rdx/rcx, [rip+str]) in order, around 0x103438..0x1036b5. -> addon_ids.json
import sys, os, json, re; LG=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, LG); from _g import *
strs = {}
for m in re.finditer(rb'JobHud[A-Za-z0-9_]{0,24}\x00', data):
    off = m.start(); rva = off2rva(off) if 'off2rva' in globals() else None
    strs[off] = m.group(0)[:-1].decode()
from e2_pe import off2rva
S = {off2rva(o): s for o, s in strs.items() if off2rva(o)}
print(len(S), sorted(set(S.values()))[:80])
refs = ripscan([(min(S), max(S)+1)])
hits = [(st, S.get(t)) for st, fn, t, txt in refs if t in S]
hits.sort()
json.dump([[hex(a), s] for a, s in hits], open(os.path.join(LG,'addon_name_refs.json'),'w'), indent=0)
for a, s in hits[:200]: print(hex(a), s)
