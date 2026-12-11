import sys; sys.path.insert(0,'D:/Download/remake/work/lane-flight')
from _lf import *
from _lf import _seg
lo,seg=_seg()
import struct
# find disp32 0x1770 in modrm memory operand: search bytes 68 07 00 00 and decode backwards
pat=struct.pack('<I',0x1770)
i=seg.find(pat); hits=[]
while i>=0:
    hits.append(lo+i); i=seg.find(pat,i+1)
res=set()
for h in hits:
    for back in range(2,6):
        ins=dis(h-back,16,1)
        if not ins: continue
        x=ins[0]
        if x.address-IB+x.size>=h+4 and '0x1770]' in x.op_str:
            res.add((x.address-IB, x.mnemonic, x.op_str)); break
for a,m,o in sorted(res):
    if (m.startswith('mov') and o.split(',')[0].find('0x1770')>=0) or m in ('and','or','xorps') :
        f=func_of(a)
        print(hex(a), hex(f[0]) if f else None, m, o)
