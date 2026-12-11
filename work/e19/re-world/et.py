import sys,struct; sys.path.insert(0,'D:/Download/remake/work/lane-flight')
from _lf import *
from _lf import _seg
lo,seg=_seg()
mag=[struct.pack('<Q',0x2492492492492493), struct.pack('<I',0x24924925), struct.pack('<I',0x92492493)]
hits=[]
for m in mag:
    i=seg.find(m)
    while i>=0:
        hits.append(lo+i); i=seg.find(m,i+1)
print(len(hits))
for h in hits:
    ins=dis(h-0x40,0x60)
    txt=[dline(x) for x in ins]
    if any(('0x90' in t and 'imul' in t) or '0xe10' in t or '0xaf' in t for t in txt):
        f=func_of(h); print('== hit',hex(h),'func',hex(f[0]) if f else None)
        print('\n'.join(txt))
