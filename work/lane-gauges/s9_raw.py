import sys, os; LG=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, LG); from _g import *
a=int(sys.argv[1],16); n=int(sys.argv[2],16) if len(sys.argv)>2 else 0x300
print(dfunc(a, n))
