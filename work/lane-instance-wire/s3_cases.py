# Dump the main-dispatch case (0x17c0bc0 jump table) for selected server opcodes: shows which payload offsets feed the handler args.
# MEASURED-STATIC. rdi = packet header base; payload = rdi+0x10.
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _w import *
OPS = [int(x) for x in sys.argv[1:]] or [834, 822, 380, 106, 295, 904, 356, 940, 240, 926, 338, 696, 143, 307, 970, 334, 583,
       447, 196, 260, 871, 241, 388, 539, 120, 178, 725, 730, 488, 744, 562, 148, 691, 138, 449, 425]
out = []
for op in OPS:
    b = DISP['B'].get(str(op)); e = SERVER[op]
    out.append(f'==== opcode {op} slot {e["vtable_slot"]} name={e.get("name","")}')
    if not b:
        out.append('  (no main-dispatch case)'); continue
    for i in dis(int(b['target'], 16), 0xa0):
        out.append('  ' + dline(i))
        if i.mnemonic == 'jmp':
            break
open(os.path.join(HERE, 's3_cases.txt'), 'w').write('\n'.join(out) + '\n')
print('\n'.join(out))
