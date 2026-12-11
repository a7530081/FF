import sys, re
sys.path.insert(0, r'D:\Download\remake\work\lane-flight')
from _lf import *
import _lf
lo, seg = _lf._seg()
# mov byte ptr [reg+0x447c], imm8 : C6 8x 7C 44 00 00 imm
for m in re.finditer(rb'\xc6[\x80-\x87]\x7c\x44\x00\x00.', seg, re.S):
    r = lo + m.start(); f = func_of(r)
    print('%x fn=%x imm=%d' % (r, f[0] if f else 0, seg[m.start()+6]))
for m in re.finditer(rb'[\x40-\x4f]?\x88[\x80-\xbf]\x7c\x44\x00\x00', seg):
    r = lo + m.start(); f = func_of(r)
    print('reg-store %x fn=%x' % (r, f[0] if f else 0))
