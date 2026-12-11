import sys
sys.path.insert(0, r'D:\Download\remake\work\lane-flight')
from _lf import *
TBL = 0xa811a4
print(dfunc(0xa73d80, 0x78))
for c in [int(x) for x in sys.argv[1:]]:
    t = u32(TBL + 4*c)
    print('==== cat %d case %x' % (c, t))
    for i in dis(t, 0x200):
        print(dline(i))
        if i.mnemonic == 'jmp' and 'a81153' in i.op_str: break
