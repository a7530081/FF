# Static, read-only: ACS (ActorControlSelf/ActorControl) dispatcher 0xa73d80 jump table -> per-category case bodies.
# Finds the cases that reference unlock LogMessage rows or call the mount-unlock style setters.
import sys, re, json
sys.path.insert(0, r'D:\Download\remake\work\lane-flight')
from _lf import *
sys.stdout.reconfigure(encoding='utf-8')
TBL = 0xa811a4
DEFAULT = 0xa81153
# find bound of table: dispatcher compare
pro = dfunc(0xa73d80, 0x140)
print(pro)
cases = {}
for c in range(0, 0x73d):
    t = u32(TBL + 4 * c)
    if t == DEFAULT: continue
    cases.setdefault(t, []).append(c)
print('categories with a case', sum(len(v) for v in cases.values()), 'unique bodies', len(cases))
body = {}
for t, cs in sorted(cases.items()):
    ins = []
    for i in dis(t, 0x300):
        ins.append(i)
        if i.mnemonic == 'jmp' and 'a81153' in i.op_str: break
        if i.mnemonic in ('ret', 'int3'): break
    body[t] = ins
json.dump({hex(t): cs for t, cs in cases.items()}, open(r'D:\Download\remake\work\lane-store-impl\re\acs_table.json', 'w'), indent=0)
want = {int(x, 0) for x in sys.argv[1:]}
for t, ins in body.items():
    txt = '\n'.join(dline(i) for i in ins)
    hits = [w for w in want if re.search(r'\b%#x\b' % w, txt)]
    if hits:
        print('==== cats %s case %x hits %s' % (cases[t], t, [hex(h) for h in hits]))
        print(txt[:3000])
