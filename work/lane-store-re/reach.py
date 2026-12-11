# bounded static call-graph walk (direct calls/jmps only) from given roots; report if any known IPC sender is reachable
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'original-client-study'))
from e2_pe import *
SENDERS = {0x45c3e0: 'send(3e0)', 0x45c420: 'send(420)', 0xa6ed60: 'ClientTrigger', 0xa6c6f0: 'EventReturn', 0xa6cb30: 'EventYield',
           0xa6cef0: 'StrYield', 0xa6d030: 'StrYield64', 0xde700: 'OpenWebURL', 0x1bed860: 'bundle', 0x1c33900: 'bundle2'}
def body(f):
    # linear sweep to the int3 padding that MSVC puts between functions (body may span several pdata chunks)
    out = []
    for i in dis(f, 0x4000):
        if i.mnemonic == 'int3': break
        if i.mnemonic in ('call', 'jmp') and i.op_str.startswith('0x'):
            out.append(int(i.op_str, 16) - IB)

    return out
roots = [int(a, 16) for a in sys.argv[2:]]; depth = int(sys.argv[1])
seen = {}; frontier = [(r, (r,)) for r in roots]
for d in range(depth):
    nxt = []
    for f, path in frontier:
        if f in seen: continue
        seen[f] = path
        for t in body(f):
            if t in SENDERS: print('HIT', SENDERS[t], ' <- '.join(hex(x) for x in (t,) + path[::-1]))
            elif t not in seen and 0x1000 <= t < 0x1fcdba2: nxt.append((t, path + (t,)))
    frontier = nxt
print('visited', len(seen))
