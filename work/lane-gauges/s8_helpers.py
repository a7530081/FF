import sys, os; LG=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, LG); from _g import *
for a in sys.argv[1:]:
    print(f';; ---- {a}'); print(dfunc(int(a,16), 0x200, stop_ret=True))
