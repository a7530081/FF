# For each 'lea rcx,[Conditions]' site in rip_conditions.txt, find the next call within 8 instrs and the edx/dl/r8 set-up; histogram call targets.
import sys, os, re, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from _lp import *
H = collections.defaultdict(list)
for ln in open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'rip_conditions.txt')):
    a, f, t, *rest = ln.split()
    if 'lea' not in ln or t != 'tgt=295b890': continue
    a = int(a, 16)
    args = {}
    for i in dis(a, 64, 10)[1:]:
        if i.mnemonic == 'call':
            H[i.op_str].append((a, dict(args))); break
        if i.mnemonic in ('mov', 'xor', 'lea') and i.op_str.split(',')[0] in ('edx', 'dl', 'rdx', 'r8d', 'r8b', 'r8'):
            args[i.op_str.split(',')[0]] = i.op_str.split(',', 1)[1].strip()
for k, v in sorted(H.items(), key=lambda kv: -len(kv[1])):
    print(k, len(v))
    for a, ar in v[:400]: print(f'   {a:x} {ar}')
