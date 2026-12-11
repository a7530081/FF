import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _x import *
for slot in range(341, 354):
    e = BY_SLOT.get(slot); op = e['opcode']
    sz = SZ.get(str(op)) if isinstance(SZ, dict) else None
    b = DISP['B'].get(str(op)); asm = b['asm'] if b else []
    calls = case_calls(op) or []
    print(slot, op, e.get('name'), 'size', sz, 'calls', [hex(c) for c in calls], '|', ' ; '.join(a.split(': ')[1] for a in asm[:6])[:170])
