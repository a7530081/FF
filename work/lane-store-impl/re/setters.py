import sys
sys.path.insert(0, r'D:\Download\remake\work\lane-flight')
from _lf import *
sys.stdout.reconfigure(encoding='utf-8')
for a in sys.argv[1:]:
    print('=====', a); print(dfunc(int(a, 16), 0x120, stop_ret=True))
