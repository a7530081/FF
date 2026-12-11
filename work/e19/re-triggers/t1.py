import sys, os
sys.path.insert(0, r'D:\Download\remake\work\lane-flight')
from _lf import *
for a in (0xa6ed60, 0xa6ee20):
    print('=== %x' % a); print(dfunc(a, 0xc0, stop_ret=True))
