# callers of the trait/action-cache invalidators and their enclosing functions (who re-evaluates unlocks in-session)
import sys, os, json; LG=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, LG); from _g import *
from _lf import callers_many
T = [0x9e64d0, 0x9e6da0, 0x9e7810, 0x9e2890, 0x9e6db0, 0x9e7690]
r = callers_many(T); out = {}
for t in T:
    out[hex(t)] = [(hex(s), k, hex(func_of(s)[0]) if func_of(s) else None) for s, k in r[t]]
    print(hex(t), len(r[t]), out[hex(t)][:25])
json.dump(out, open(os.path.join(LG,'dirty_callers.json'),'w'), indent=1)
