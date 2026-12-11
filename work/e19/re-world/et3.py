import sys,struct,re; sys.path.insert(0,'D:/Download/remake/work/lane-flight')
from _lf import *
from _lf import _seg
lo,seg=_seg()
for imm in [int(a,0) for a in sys.argv[1:]]:
    pat=struct.pack('<I',imm); i=seg.find(pat); res=[]
    while i>=0:
        h=lo+i
        for back in range(1,5):
            ins=dis(h-back,12,1)
            if ins and ins[0].address-IB+ins[0].size==h+4 and hex(imm) in ins[0].op_str:
                f=func_of(h); res.append((hex(ins[0].address-IB), hex(f[0]) if f else None, ins[0].mnemonic+' '+ins[0].op_str)); break
        i=seg.find(pat,i+1)
    print(hex(imm), len(res))
    for r in res[:25]: print('  ',r)
