# callers of the Mount row getter 0x7f5320 and which row offsets each reads from rax soon after (static, read-only)
import sys, os, struct, re
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'lane-attune'))
from _pe import *
lo, hi = text_range(); blob = rd(lo, hi - lo)
t = int(sys.argv[1], 16); want = sys.argv[2] if len(sys.argv) > 2 else None
i = blob.find(b'\xe8')
while i >= 0:
    if i + 5 <= len(blob) and lo + i + 5 + struct.unpack_from('<i', blob, i + 1)[0] == t:
        site = lo + i; offs = []
        for x in dis(site + 5, 0x60, 14):
            m = re.search(r'\[rax \+ (0x[0-9a-f]+|\d+)\]', x.op_str)
            if m: offs.append('%s@%s' % (x.mnemonic, m.group(1)))
            if x.mnemonic in ('call', 'ret'): break
        f = func_of(site)
        if not want or any(o.endswith('@' + want) for o in offs): print('%08x func %s reads %s' % (site, hex(f[0]) if f else None, offs))
    i = blob.find(b'\xe8', i + 1)
