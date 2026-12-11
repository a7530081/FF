import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _x import *
op = int(sys.argv[1]); b = DISP['B'].get(str(op)); print(b)
print(dfunc(int(b['target'], 16), 0x60))
