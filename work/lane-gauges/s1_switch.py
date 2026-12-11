import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from _g import *
for a in sys.argv[1:]:
    print(dfn(int(a,16)))
