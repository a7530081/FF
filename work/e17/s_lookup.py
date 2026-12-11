# E17: dump the entity-id lookup 0x998b40 (called with rcx = 0x2723860 by the pillion functions) for the read-only probe (static, read-only exe copy).
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'lane-flight'))
from _lf import *
print(dfunc(0x998b40, 0x120, stop_ret=False))
