# rr.py <rva> [span] ...: rip-relative refs into [rva, rva+span)
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _x import *
args = sys.argv[1:]
rs = []
i = 0
while i < len(args):
    lo_ = int(args[i], 16); sp = 1
    if i + 1 < len(args) and args[i+1].startswith('+'):
        sp = int(args[i+1][1:], 16); i += 1
    rs.append((lo_, lo_ + sp)); i += 1
res = ripscan(rs)
for x in res:
    print(x)
