# Mail list entry parser 0x925280 (0xe8-byte entries, lane-store-re findings Q6): walk callers up to a server opcode handler.
import sys, json
sys.path.insert(0, r'D:\Download\remake\work\lane-flight')
sys.path.insert(0, r'D:\Download\remake\work\lane-store-re')
from _lf import *
from calls import callers
sys.stdout.reconfigure(encoding='utf-8')
ops = json.load(open(r'D:\Download\remake\data\original-client\opcodes-tc-7.3.json', encoding='utf-8'))
srv = ops['server_zone']
fwd = {}
for e in srv:
    for k in ('forwarder_target', 'main_dispatch_case', 'handler', 'handler_rva'):
        if e.get(k): fwd.setdefault(int(str(e[k]), 16), []).append((e['opcode'], k))
print('keys of entry', list(srv[0].keys()))
seen = set(); frontier = [0x925280]
for depth in range(5):
    nxt = []
    for t in frontier:
        f = func_of(t); fs = f[0] if f else t
        if fs in seen: continue
        seen.add(fs)
        if fs in fwd: print('FOUND', hex(fs), fwd[fs])
        cs = callers(fs)
        print('depth', depth, 'fn', hex(fs), 'callers', [(hex(s), k) for s, k in cs][:8])
        nxt += [s for s, k in cs]
    frontier = nxt
