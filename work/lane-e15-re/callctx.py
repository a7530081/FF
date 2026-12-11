# print a few instructions before each call site listed in a b_callers output file (arg1), to recover edx/r8 args
import sys, os, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from _lp import *
N = int(sys.argv[2]) if len(sys.argv) > 2 else 5
for ln in open(sys.argv[1]):
    m = re.search(r'<- ([0-9a-f]+) .*in ([0-9a-f]+)', ln)
    if not m: continue
    site, f = int(m.group(1), 16), int(m.group(2), 16)
    ins = [i for i in dis(f, site - f + 5)]
    # keep last N before the call
    idx = [k for k, i in enumerate(ins) if i.address - IB == site]
    if not idx: print(f'?? {site:x}'); continue
    k = idx[0]
    ctx = '; '.join(f'{i.mnemonic} {i.op_str}' for i in ins[max(0, k-N):k])
    print(f'{site:x} f={f:x}: {ctx}')
