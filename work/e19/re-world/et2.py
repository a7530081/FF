import sys,struct,re; sys.path.insert(0,'D:/Download/remake/work/lane-flight')
from _lf import *
from _lf import _seg
lo,seg=_seg()
# find imm32 0xe10 / 0xaf  occurrences then disassemble around
cands=[]
for imm in (0xaf,):
    pat=struct.pack('<I',imm); i=seg.find(pat)
    while i>=0:
        cands.append(lo+i); i=seg.find(pat,i+1)
print('cands',len(cands))
out=0
for h in cands:
    for back in range(1,4):
        ins=dis(h-back,12,1)
        if not ins: continue
        x=ins[0]
        if x.address-IB+x.size==h+4 and re.search(r'(, |^)0xaf$', x.op_str):
            # look nearby for 0xe10 or 0x90
            near=[dline(y) for y in dis(h-0x40,0x80)]
            if any('0xe10' in s or ', 0x90' in s or 'imul' in s and '0x90' in s for s in near):
                f=func_of(h); print('== ',hex(h),hex(f[0]) if f else None, x.mnemonic, x.op_str); out+=1
            break
print(out)
