import sys,struct,re; sys.path.insert(0,'D:/Download/remake/work/lane-flight')
from _lf import *
from _lf import _seg
lo,seg=_seg()
hits=[]
for m in re.finditer(rb'\xc1[\xe0-\xe7]\x0b', seg):
    a=lo+m.start()
    for back in (0,1):
        ins=dis(a-back,40,8)
        if not ins or ins[0].address-IB!=a-back: continue
        s=[f'{x.mnemonic} {x.op_str}' for x in ins]
        if s[0].startswith('shl') and s[0].endswith('0xb') and any(t.startswith('xor') for t in s[1:3]) and any(t.startswith('shr') and t.endswith(', 8') for t in s[1:6]):
            f=func_of(a-back); hits.append((a-back, f[0] if f else 0))
        break
for a,f in hits: print(hex(a), hex(f))
