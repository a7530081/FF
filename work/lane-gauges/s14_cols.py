import sys, os; LG=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, LG); from _sheets import *
sys.stdout.reconfigure(encoding='utf-8')
name = sys.argv[1]; sch = len(sys.argv) < 3
S = sheet(name, sch)
for c in S.columns: print(c)
