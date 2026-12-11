# scratch: dump ActorControl switch cases (read-only static analysis of the exe copy)
import sys, json
sys.path.insert(0, sys.argv[1])
from e2_pe import *
live = json.load(open(sys.argv[1] + '/e3_acs_live.json'))
for c in sys.argv[2].split(','):
    a = int(live[c], 16)
    print('==== case %s @%#x' % (c, a))
    n = 0
    for i in dis(a, 0x600):
        print(f'{i.address-IB:08x}: {i.mnemonic} {i.op_str}')
        n += 1
        if (i.mnemonic == 'jmp' and n > 2) or n > int(sys.argv[3]): break
