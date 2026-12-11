import sys, os, struct, collections
sys.path.insert(0, 'D:/Download/remake/work/lane-flight')
from _lf import *
from _lf import _seg
lo, seg = _seg()
def find_bytes(pat):
    res=[]; i=seg.find(pat)
    while i>=0:
        res.append(lo+i); i=seg.find(pat,i+1)
    return res
v=int(sys.argv[1],0)
cnt=collections.Counter()
for a in find_bytes(b'\xba'+struct.pack('<I',v)):
    ins = dis(a, 40, 4)
    tgt=None
    for i in ins:
        if i.mnemonic in ('call','jmp'):
            tgt=dline(i); break
    f=func_of(a)
    cnt[tgt.split(';')[-1] if tgt else None]+=1
    if not tgt or ('92b40' not in tgt and '1fce978' not in tgt and '92af0' not in tgt):
        print(hex(a), hex(f[0]) if f else None, tgt)
print(cnt)
