import sys, re
sys.path.insert(0, r'D:\Download\remake\work\lane-flight')
from _lf import *
for i in dis(0x74e2e0, 0x200):
    s = dline(i)
    if 'lea' in i.mnemonic and 'rip' in i.op_str: print(s)
    if i.mnemonic == 'ret': break
