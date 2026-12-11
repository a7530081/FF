# E17: confirm the unlock-link test 0xa4c310(UIState=0x293fc10, link) offset for the read-only probe (static, read-only exe copy).
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'lane-flight'))
from _lf import *
print(dfunc(0xa4c310, 0x40, stop_ret=True))
print('---- chara SetMode 0x8bfc20 head')
print(dfunc(0x8bfc20, 0x60, stop_ret=False))
