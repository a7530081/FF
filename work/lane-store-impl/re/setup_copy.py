# PlayerSetup copy routine 0x9ddf90 (docs/original-client-travel-packets.md section 4): find the packet offsets copied to PlayerState+0x5f0
# (orchestrion bits, setter 0x9e4be0) and +0x31e (glasses bits, setter 0x9e6bd0), and the copy sizes.
import sys, re
sys.path.insert(0, r'D:\Download\remake\work\lane-flight')
from _lf import *
sys.stdout.reconfigure(encoding='utf-8')
f = func_of(0x9ddf90); print('func', f and [hex(x) for x in f])
lines = dfunc(0x9ddf90, (f[1] - f[0]) if f else 0x2000).split('\n')
for i, l in enumerate(lines):
    if re.search(r'0x(5f0|31e|2ed|19ecb|60b|5e6)\b', l):
        print('\n'.join(lines[max(0, i - 6):i + 6])); print('--')
