# Slot-ordered server opcode table: slot, opcode, recorded size (duty recorder), name (project json), main-case calls.
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _w import *
rows = []
for slot in sorted(BY_SLOT):
    e = BY_SLOT[slot]; op = e['opcode']
    sz = SZ.get(str(op)); sz = sz[0]['size'] if sz else e.get('recorded_payload_size')
    cc = case_calls(op)
    rows.append(f"{slot:4d} {op:4d} sz={str(sz):>5} {('OBF ' if e.get('obfuscated') else '')}{e.get('name','')!s:30.30} calls={' '.join(f'{c:x}' for c in (cc or []))}")
open(os.path.join(HERE, 's1_slot_table.txt'), 'w').write('\n'.join(rows) + '\n')
print(len(rows))
