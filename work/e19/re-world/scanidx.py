import sys,struct,re; sys.path.insert(0,'D:/Download/remake/work/lane-flight')
from _lf import *
from _lf import _seg
lo,seg=_seg()
for disp in [int(a,0) for a in sys.argv[1:]]:
    pat=struct.pack('<I',disp); i=seg.find(pat); res=set()
    while i>=0:
        h=lo+i
        for back in range(2,6):
            ins=dis(h-back,16,1)
            if ins and ins[0].address-IB+ins[0].size>=h+4 and re.search(r'\[r\w+ \+ r\w+(\*\d)? \+ %s\]'%hex(disp), ins[0].op_str):
                f=func_of(h-back); res.add((hex(h-back), hex(f[0]) if f else None, ins[0].mnemonic+' '+ins[0].op_str)); break
        i=seg.find(pat,i+1)
    print(hex(disp)); [print('  ',r) for r in sorted(res)]
