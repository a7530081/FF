# All rip-relative references to JobGaugeManager 0x290de00..0x290de60 grouped by function -> mgr_refs.json
import sys, os, json; LG=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, LG); from _g import *
MGR = 0x290de00
r = ripscan([(MGR, MGR+0x60)])
by = {}
for st, fn, t, txt in r:
    by.setdefault(hex(fn), []).append(dict(at=hex(st), mgr_off=hex(t-MGR), ins=txt))
json.dump(by, open(os.path.join(LG,'mgr_refs.json'),'w'), indent=1)
print(len(r), 'refs in', len(by), 'functions')
for fn, L in sorted(by.items()):
    print(fn, len(L), sorted(set(x['mgr_off'] for x in L)))
