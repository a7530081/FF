import sys, json, re
sys.path.insert(0, r'D:\Download\remake\work\lane-flight')
from _lf import *
j = json.load(open(r'D:\Download\remake\data\original-client\opcodes-tc-7.3.json', encoding='utf-8'))
for e in j['server_zone']:
    c = e.get('main_dispatch_case')
    if not c: continue
    ins = dis(int(c,16), 0x20)
    k = None
    for i in ins:
        m = re.search(r'ecx, (?:\[r8 \+ )?(0x[0-9a-f]+|\d+)', i.op_str)
        if m and i.mnemonic in ('lea','mov'): k = int(m.group(1),0)
        if i.mnemonic == 'call':
            if i.op_str == hex(IB+0x17c6510): print('op %d slot %d kind %s %s' % (e['opcode'], e['vtable_slot'], k, e.get('name','')))
            break
# AC cases calling vfunc 0x3d0
for a in (0xa7462a, 0xa7ddb2):
    print('=== %x' % a)
    for i in dis(a-0x30, 0x36): print(dline(i))
