import sys, struct
sys.path.insert(0, r'D:\Download\remake\work\lane-flight')
from _lf import *
for k in (7,8,9):
    t = struct.unpack_from('<I', data, rva2off(0x752090 + 4*k))[0]
    print('==== kind %d case %x' % (k, t))
    n = 0
    for i in dis(t, 0x300):
        print(dline(i)); n += 1
        if i.mnemonic == 'jmp' and i.op_str.startswith('0x'): break
        if n > 90: break
