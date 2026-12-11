# scratch: list call sites of the ClientTrigger senders with the preceding instructions (static, read-only)
import sys, re
sys.path.insert(0, sys.argv[1])
from e2_pe import *
lo, hi = text_range(); t0 = rva2off(lo); seg = data[t0:t0 + TEXT.SizeOfRawData]
for a in sys.argv[2:]:
    t = int(a, 16)
    for m in re.finditer(rb'[\xe8\xe9]', seg):
        o = m.start()
        if o + 5 > len(seg): break
        d = struct.unpack_from('<i', seg, o + 1)[0]
        if lo + o + 5 + d == t:
            site = lo + o
            ins = dis(site - 0x30, 0x35)
            ctx = [f'{i.mnemonic} {i.op_str}' for i in ins if i.address - IB < site][-8:]
            print(hex(site), hex((func_of(site) or (0,))[0]), ' | '.join(ctx))
